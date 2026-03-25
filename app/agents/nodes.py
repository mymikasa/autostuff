"""Node implementations for the PR review LangGraph workflow.

Each node accepts PRReviewState and returns a partial dict with the fields
it is responsible for. Nodes for fetch_pr_metadata and post_review call real
services; remaining nodes are stubs pending Phase 3/4 implementation.
"""

import logging

from app.schemas.state import PRReviewState
from app.services.github_service import GitHubService
from app.services.git_service import GitService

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
    return {
        "review_rules": "",
        "codebase_knowledge": [],
    }


async def smart_filter(state: PRReviewState) -> dict:
    """Classify files by risk and select which to review."""
    return {
        "file_priority": [],
        "files_to_review": [],
        "files_skipped": [],
    }


async def check_incremental(state: PRReviewState) -> dict:
    """Query OpenViking for previous reviews; skip unchanged files."""
    return {
        "previously_reviewed": {},
        "files_needing_review": [],
    }


async def run_security_scan(state: PRReviewState) -> dict:
    """Run Bandit and Semgrep on changed files."""
    return {
        "security_findings": [],
    }


async def review_files(state: PRReviewState) -> dict:
    """LLM reviews each file needing review."""
    return {
        "file_reviews": [],
    }


async def synthesize(state: PRReviewState) -> dict:
    """Merge per-file comments, deduplicate, and produce summary."""
    return {
        "inline_comments": [],
        "summary": "[stub] No issues found.",
        "review_event": "COMMENT",
    }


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

        review_id = gh.post_review(
            repo_full_name=state["repo_full_name"],
            pr_number=state["pr_number"],
            summary=state.get("summary", ""),
            event=state.get("review_event", "COMMENT"),
            comments=comments,
        )
        return {"github_review_id": review_id}

    except Exception as exc:
        logger.error("Failed to post review: %s", exc)
        return {"github_review_id": None, "error": str(exc)}


async def persist_results(state: PRReviewState) -> dict:
    """Store review results and knowledge in OpenViking."""
    return {}
