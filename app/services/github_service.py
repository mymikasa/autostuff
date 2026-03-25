"""GitHub API service using PyGithub for PR operations."""

import logging

from github import Github, GithubException

from app.core.config import settings

logger = logging.getLogger(__name__)


class GitHubService:
    def __init__(self, token: str | None = None):
        token = token or settings.GITHUB_TOKEN
        if not token:
            raise ValueError("GitHub token is required. Set GITHUB_TOKEN env var.")
        self._gh = Github(token)

    def get_pr_details(self, repo_full_name: str, pr_number: int) -> dict:
        """Fetch PR title, body, changed files, and diff text from GitHub.

        Returns dict with keys: pr_title, pr_body, changed_files, diff_text,
        base_sha, head_sha.
        """
        try:
            repo = self._gh.get_repo(repo_full_name)
        except GithubException as exc:
            raise ValueError(f"Repository '{repo_full_name}' not found: {exc}") from exc

        try:
            pr = repo.get_pull(pr_number)
        except GithubException as exc:
            raise ValueError(f"PR #{pr_number} not found in {repo_full_name}: {exc}") from exc

        changed_files = []
        for f in pr.get_files():
            changed_files.append({
                "filename": f.filename,
                "status": f.status,
                "additions": f.additions,
                "deletions": f.deletions,
                "patch": getattr(f, "patch", None) or "",
            })

        # Build unified diff from per-file patches
        diff_parts = []
        for cf in changed_files:
            if cf["patch"]:
                diff_parts.append(f"diff --git a/{cf['filename']} b/{cf['filename']}")
                diff_parts.append(f"--- a/{cf['filename']}")
                diff_parts.append(f"+++ b/{cf['filename']}")
                diff_parts.append(cf["patch"])

        return {
            "pr_title": pr.title,
            "pr_body": pr.body or "",
            "changed_files": changed_files,
            "diff_text": "\n".join(diff_parts),
            "base_sha": pr.base.sha,
            "head_sha": pr.head.sha,
        }

    def post_review(
        self,
        repo_full_name: str,
        pr_number: int,
        summary: str,
        event: str,
        comments: list[dict],
    ) -> int:
        """Post an atomic review to a GitHub PR.

        Args:
            repo_full_name: e.g. "owner/repo"
            pr_number: PR number
            summary: Review body text
            event: "APPROVE", "REQUEST_CHANGES", or "COMMENT"
            comments: List of dicts with keys: path, position, body

        Returns:
            The GitHub review ID.
        """
        repo = self._gh.get_repo(repo_full_name)
        pr = repo.get_pull(pr_number)

        # Filter out comments with invalid positions
        valid_comments = []
        for c in comments:
            if c.get("position") is not None and c["position"] > 0:
                valid_comments.append(c)
            else:
                logger.warning(
                    "Skipping comment with invalid position: path=%s, position=%s",
                    c.get("path"),
                    c.get("position"),
                )

        try:
            review = pr.create_review(
                body=summary,
                event=event,
                comments=valid_comments,
            )
        except GithubException:
            # Fallback: post without inline comments if positions are wrong
            logger.warning(
                "Failed to post review with inline comments, posting summary only",
                exc_info=True,
            )
            review = pr.create_review(body=summary, event=event)

        return review.id
