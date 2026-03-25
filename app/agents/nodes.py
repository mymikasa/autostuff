"""Node implementations for the PR review LangGraph workflow.

Each node accepts PRReviewState and returns a partial dict with the fields
it is responsible for.
"""

import asyncio
import json
import logging
import os
import re

from app.core.config import settings
from app.schemas.state import PRReviewState
from app.services.github_service import GitHubService
from app.services.git_service import GitService
from app.services.llm_service import get_llm
from app.services.security_service import SecurityService
from app.services.openviking_service import get_openviking_service
from app.tools.file_classifier import classify_files
from app.tools.content_hasher import hash_content
from app.prompts.review import build_file_review_prompt
from app.prompts.summary import build_summary_prompt

logger = logging.getLogger(__name__)


async def fetch_pr_metadata(state: PRReviewState) -> dict:
    """Fetch PR details, file list, and diff from GitHub."""
    try:
        gh = GitHubService()
        details = gh.get_pr_details(state["repo_full_name"], state["pr_number"])

        result = {
            "pr_title": details["pr_title"],
            "pr_body": details["pr_body"],
            "changed_files": details["changed_files"],
            "diff_text": details["diff_text"],
            "base_sha": details["base_sha"],
            "head_sha": details["head_sha"],
        }

        # Checkout PR head if local repo path is configured
        repo_path = state.get("repo_local_path")
        if repo_path:
            try:
                git_svc = GitService()
                git_svc.checkout_pr(repo_path, details["head_sha"])
            except FileNotFoundError:
                logger.warning("Local repo not found at %s, skipping checkout", repo_path)

        return result

    except Exception as exc:
        logger.error("Failed to fetch PR metadata: %s", exc)
        return {
            "pr_title": "",
            "pr_body": "",
            "changed_files": [],
            "diff_text": "",
            "error": str(exc),
        }


async def load_context(state: PRReviewState) -> dict:
    """Read .review.md rules and query OpenViking for codebase knowledge."""
    if state.get("error"):
        return {"review_rules": "", "codebase_knowledge": []}

    review_rules = ""
    codebase_knowledge: list[str] = []

    # 1. Read .review.md from the repo root
    repo_path = state.get("repo_local_path", "")
    if repo_path:
        review_md = os.path.join(repo_path, ".review.md")
        if os.path.isfile(review_md):
            try:
                with open(review_md) as f:
                    review_rules = f.read()
                logger.info("Loaded review rules from %s", review_md)
            except OSError as exc:
                logger.warning("Failed to read .review.md: %s", exc)

    # 2. Query OpenViking for codebase knowledge relevant to this PR
    try:
        ov = get_openviking_service()

        # Build a query from PR title + changed file paths
        pr_title = state.get("pr_title", "")
        changed_paths = " ".join(
            f.get("filename", "") for f in state.get("changed_files", [])[:10]
        )
        query = f"{pr_title} {changed_paths}".strip()

        if query:
            codebase_knowledge = ov.query_codebase_knowledge(query, limit=5)
            logger.info(
                "Loaded %d codebase knowledge snippets from OpenViking",
                len(codebase_knowledge),
            )
    except Exception as exc:
        logger.warning("OpenViking context loading failed: %s", exc)

    return {
        "review_rules": review_rules,
        "codebase_knowledge": codebase_knowledge,
    }


async def smart_filter(state: PRReviewState) -> dict:
    """Classify files by risk and select which to review."""
    if state.get("error"):
        return {"file_priority": [], "files_to_review": [], "files_skipped": []}

    changed_files = state.get("changed_files", [])
    if not changed_files:
        return {"file_priority": [], "files_to_review": [], "files_skipped": []}

    file_priority, files_to_review, files_skipped = classify_files(
        changed_files, max_files=settings.MAX_FILES_TO_REVIEW
    )
    logger.info(
        "smart_filter: %d to review, %d skipped",
        len(files_to_review), len(files_skipped),
    )
    return {
        "file_priority": file_priority,
        "files_to_review": files_to_review,
        "files_skipped": files_skipped,
    }


async def check_incremental(state: PRReviewState) -> dict:
    """Query OpenViking for previous reviews; skip unchanged files.

    Compares content hashes of files in the current PR against the last
    stored review.  Files whose hash hasn't changed are skipped.
    """
    if state.get("error"):
        return {"previously_reviewed": {}, "files_needing_review": []}

    files_to_review = state.get("files_to_review", [])
    repo_path = state.get("repo_local_path", "")
    head_sha = state.get("head_sha", "")
    repo_full_name = state.get("repo_full_name", "")
    pr_number = state.get("pr_number", 0)

    previously_reviewed: dict[str, str] = {}  # path -> hash
    files_needing_review: list[str] = []

    # Try to load previous review from OpenViking
    prev_record = None
    try:
        ov = get_openviking_service()
        prev_record = ov.get_previous_review(repo_full_name, pr_number)
    except Exception as exc:
        logger.warning("Failed to query previous review: %s", exc)

    old_hashes: dict[str, str] = {}
    if prev_record:
        old_hashes = prev_record.get("file_hashes", {})
        logger.info(
            "Found previous review for PR #%d with %d file hashes",
            pr_number, len(old_hashes),
        )

    # Compute current content hashes and compare
    git_svc = GitService()
    for file_path in files_to_review:
        content = ""
        if repo_path and head_sha:
            content = git_svc.read_file_at_commit(repo_path, head_sha, file_path) or ""

        current_hash = hash_content(content)

        if file_path in old_hashes and old_hashes[file_path] == current_hash:
            # File unchanged since last review — skip
            previously_reviewed[file_path] = current_hash
            logger.debug("Skipping unchanged file: %s", file_path)
        else:
            files_needing_review.append(file_path)

    logger.info(
        "Incremental check: %d files need review, %d unchanged (skipped)",
        len(files_needing_review), len(previously_reviewed),
    )
    return {
        "previously_reviewed": previously_reviewed,
        "files_needing_review": files_needing_review,
    }


async def run_security_scan(state: PRReviewState) -> dict:
    """Run Bandit and Semgrep on changed files."""
    if state.get("error"):
        return {"security_findings": []}

    repo_path = state.get("repo_local_path")
    if not repo_path:
        logger.warning("No repo_local_path set, skipping security scan")
        return {"security_findings": []}

    changed_filenames = [f.get("filename", "") for f in state.get("changed_files", [])]
    if not changed_filenames:
        return {"security_findings": []}

    svc = SecurityService()
    findings = await svc.scan_files(changed_filenames, repo_path)
    logger.info("Security scan found %d findings", len(findings))
    return {"security_findings": findings}


async def review_files(state: PRReviewState) -> dict:
    """LLM reviews each file concurrently (max 5 in-flight)."""
    if state.get("error"):
        return {"file_reviews": []}

    # Prefer files_needing_review (from incremental check) over files_to_review
    files = state.get("files_needing_review") or state.get("files_to_review", [])
    if not files:
        return {"file_reviews": []}

    llm = get_llm()
    diff_text = state.get("diff_text", "")
    review_rules = state.get("review_rules", "")
    security_findings = state.get("security_findings", [])
    git_svc = GitService()
    repo_path = state.get("repo_local_path", "")
    head_sha = state.get("head_sha", "")

    sem = asyncio.Semaphore(5)

    async def _review_one(file_path: str) -> dict:
        async with sem:
            # Read file content
            content = ""
            if repo_path and head_sha:
                content = git_svc.read_file_at_commit(repo_path, head_sha, file_path) or ""

            # Extract per-file diff
            file_diff = _extract_file_diff(diff_text, file_path)

            # Filter security findings for this file
            file_findings = [f for f in security_findings if f.get("path") == file_path]

            prompt = build_file_review_prompt(
                file_path=file_path,
                file_content=content,
                diff=file_diff,
                review_rules=review_rules,
                security_findings=file_findings or None,
            )

            try:
                response = await llm.ainvoke(prompt)
                text = response.content if hasattr(response, "content") else str(response)
                comments = _parse_json_comments(text, file_path)
            except Exception as exc:
                logger.warning("LLM review failed for %s: %s", file_path, exc)
                comments = []

            return {
                "path": file_path,
                "comments": comments,
                "risk_level": "medium",
                "skipped": False,
                "skip_reason": None,
            }

    file_reviews = await asyncio.gather(*[_review_one(f) for f in files])
    logger.info("Reviewed %d files", len(file_reviews))
    return {"file_reviews": list(file_reviews)}


async def synthesize(state: PRReviewState) -> dict:
    """Merge per-file comments, deduplicate, and produce summary."""
    if state.get("error"):
        return {"inline_comments": [], "summary": "", "review_event": "COMMENT"}

    file_reviews = state.get("file_reviews", [])

    # Collect all comments from per-file reviews
    all_comments: list[dict] = []
    for fr in file_reviews:
        all_comments.extend(fr.get("comments", []))

    # Deduplicate by (path, line, category), keep higher severity
    severity_rank = {"critical": 3, "warning": 2, "suggestion": 1}
    seen: dict[tuple, dict] = {}
    for c in all_comments:
        key = (c.get("path"), c.get("line"), c.get("category"))
        existing = seen.get(key)
        if existing is None or severity_rank.get(c.get("severity"), 0) > severity_rank.get(existing.get("severity"), 0):
            seen[key] = c
    deduped = list(seen.values())

    # Add side field for GitHub API compatibility
    inline_comments = []
    for c in deduped:
        inline_comments.append({
            "path": c.get("path", ""),
            "line": c.get("line", 0),
            "side": "RIGHT",
            "body": c.get("body", ""),
            "category": c.get("category", ""),
            "severity": c.get("severity", ""),
        })

    # Determine review event based on severities
    severities = {c.get("severity") for c in inline_comments}
    if "critical" in severities:
        review_event = "REQUEST_CHANGES"
    elif "warning" in severities:
        review_event = "COMMENT"
    else:
        review_event = "APPROVE"

    # Generate summary via LLM
    summary = ""
    if inline_comments:
        try:
            llm = get_llm()
            prompt = build_summary_prompt(
                all_comments=deduped,
                pr_title=state.get("pr_title", ""),
                pr_body=state.get("pr_body", ""),
            )
            response = await llm.ainvoke(prompt)
            text = response.content if hasattr(response, "content") else str(response)
            parsed = _parse_json_object(text)
            summary = parsed.get("summary", text)
            # LLM may also suggest event; use rule-based decision as authoritative
        except Exception as exc:
            logger.warning("Summary generation failed: %s", exc)
            summary = f"Review complete. Found {len(inline_comments)} issue(s)."
    else:
        summary = "No issues found. The code looks good."

    logger.info(
        "Synthesize: %d comments, event=%s", len(inline_comments), review_event
    )
    return {
        "inline_comments": inline_comments,
        "summary": summary,
        "review_event": review_event,
    }


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _extract_file_diff(full_diff: str, file_path: str) -> str:
    """Extract the diff section for a specific file from a unified diff."""
    pattern = rf"(diff --git a/{re.escape(file_path)} .*?)(?=diff --git |\Z)"
    match = re.search(pattern, full_diff, re.DOTALL)
    return match.group(1).strip() if match else ""


def _parse_json_comments(text: str, file_path: str) -> list[dict]:
    """Parse LLM response into a list of comment dicts.

    Tries direct JSON parse first, then falls back to extracting JSON from text.
    """
    text = text.strip()

    # Try direct parse
    try:
        data = json.loads(text)
        if isinstance(data, list):
            return data
    except json.JSONDecodeError:
        pass

    # Fallback: extract JSON array from markdown code block or text
    match = re.search(r"\[.*\]", text, re.DOTALL)
    if match:
        try:
            data = json.loads(match.group())
            if isinstance(data, list):
                return data
        except json.JSONDecodeError:
            pass

    logger.warning("Could not parse JSON comments for %s", file_path)
    return []


def _parse_json_object(text: str) -> dict:
    """Parse a JSON object from LLM response text."""
    text = text.strip()
    try:
        data = json.loads(text)
        if isinstance(data, dict):
            return data
    except json.JSONDecodeError:
        pass

    match = re.search(r"\{.*\}", text, re.DOTALL)
    if match:
        try:
            data = json.loads(match.group())
            if isinstance(data, dict):
                return data
        except json.JSONDecodeError:
            pass
    return {}


async def post_review(state: PRReviewState) -> dict:
    """Post review to GitHub via Pull Request Review API."""
    if state.get("error"):
        logger.warning("Skipping post_review due to prior error: %s", state["error"])
        return {"github_review_id": None}

    try:
        gh = GitHubService()

        # Convert InlineComment dicts to GitHub review comment format
        comments = []
        from app.tools.diff_parser import parse_diff, get_diff_position

        parsed_diff = parse_diff(state.get("diff_text", ""))
        for ic in state.get("inline_comments", []):
            position = get_diff_position(parsed_diff, ic["path"], ic["line"])
            if position is not None:
                comments.append({
                    "path": ic["path"],
                    "position": position,
                    "body": ic["body"],
                })

        event = state.get("review_event", "COMMENT")

        try:
            review_id = gh.post_review(
                repo_full_name=state["repo_full_name"],
                pr_number=state["pr_number"],
                summary=state.get("summary", ""),
                event=event,
                comments=comments,
            )
        except Exception as post_exc:
            # GitHub returns 422 when trying to APPROVE/REQUEST_CHANGES on own PR.
            # Retry as COMMENT.
            if event != "COMMENT" and "422" in str(post_exc):
                logger.info(
                    "Retrying as COMMENT (cannot %s own PR): %s", event, post_exc
                )
                review_id = gh.post_review(
                    repo_full_name=state["repo_full_name"],
                    pr_number=state["pr_number"],
                    summary=state.get("summary", ""),
                    event="COMMENT",
                    comments=comments,
                )
            else:
                raise

        return {"github_review_id": review_id}

    except Exception as exc:
        logger.error("Failed to post review: %s", exc)
        return {"github_review_id": None, "error": str(exc)}


async def persist_results(state: PRReviewState) -> dict:
    """Store review results and knowledge in OpenViking.

    1. Compute content hashes for all reviewed files.
    2. Save the review record (hashes + summary) for incremental review.
    3. Index the repo in OpenViking for codebase knowledge (non-blocking).
    """
    if state.get("error"):
        logger.warning("Skipping persist_results due to prior error: %s", state["error"])
        return {}

    repo_full_name = state.get("repo_full_name", "")
    pr_number = state.get("pr_number", 0)
    head_sha = state.get("head_sha", "")
    repo_path = state.get("repo_local_path", "")

    # Compute content hashes for all files that were reviewed
    files_reviewed = state.get("files_needing_review") or state.get("files_to_review", [])
    git_svc = GitService()
    file_hashes: dict[str, str] = {}

    for file_path in files_reviewed:
        content = ""
        if repo_path and head_sha:
            content = git_svc.read_file_at_commit(repo_path, head_sha, file_path) or ""
        file_hashes[file_path] = hash_content(content)

    # Also include previously reviewed (unchanged) file hashes
    file_hashes.update(state.get("previously_reviewed", {}))

    try:
        ov = get_openviking_service()

        # Store review record
        ov.store_review(
            repo_full_name=repo_full_name,
            pr_number=pr_number,
            head_sha=head_sha,
            file_hashes=file_hashes,
            review_data={
                "summary": state.get("summary", ""),
                "review_event": state.get("review_event", ""),
                "inline_comments": state.get("inline_comments", []),
            },
        )
        logger.info("Persisted review for %s PR #%d", repo_full_name, pr_number)

        # Index repo for codebase knowledge (fire and forget)
        if repo_path:
            ov.index_repo(repo_path, repo_full_name)

    except Exception as exc:
        logger.error("Failed to persist results to OpenViking: %s", exc)

    return {}
