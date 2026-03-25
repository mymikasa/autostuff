"""Local git operations service using GitPython."""

import logging
from pathlib import Path

from git import Repo, GitCommandError

logger = logging.getLogger(__name__)


class GitService:
    def checkout_pr(self, repo_path: str, head_sha: str) -> None:
        """Fetch all remotes and checkout the specified commit.

        Raises:
            FileNotFoundError: If repo_path does not exist.
        """
        path = Path(repo_path)
        if not path.exists():
            raise FileNotFoundError(f"Repository path does not exist: {repo_path}")

        repo = Repo(repo_path)
        repo.git.fetch("--all")
        repo.git.checkout(head_sha)
        logger.info("Checked out %s in %s", head_sha, repo_path)

    def read_file_at_commit(
        self, repo_path: str, commit_sha: str, file_path: str
    ) -> str | None:
        """Read file content at a specific commit without changing the worktree.

        Returns:
            File content as string, or None if the file does not exist at that commit.
        """
        repo = Repo(repo_path)
        try:
            return repo.git.show(f"{commit_sha}:{file_path}")
        except GitCommandError:
            return None
