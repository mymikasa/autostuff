"""Stub node implementations for the PR review LangGraph workflow.

Each node accepts PRReviewState and returns a partial dict with the fields
it is responsible for. These stubs return type-correct default values.
"""

from app.schemas.state import PRReviewState


async def fetch_pr_metadata(state: PRReviewState) -> dict:
    """Fetch PR details, file list, and diff from GitHub."""
    return {
        "pr_title": f"[stub] PR #{state['pr_number']}",
        "pr_body": "",
        "changed_files": [],
        "diff_text": "",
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
    return {
        "github_review_id": 0,
    }


async def persist_results(state: PRReviewState) -> dict:
    """Store review results and knowledge in OpenViking."""
    return {}
