"""OpenViking client wrapper for review history and codebase knowledge.

Manages two resource spaces inside OpenViking:
- reviews/   — stores past review results (JSON) for incremental review
- codebase/  — stores repository code for context-enhanced reviews
"""

import json
import logging
import os
import tempfile
from pathlib import Path
from typing import Optional

from app.core.config import settings

logger = logging.getLogger(__name__)

# Lazy singleton — initialised on first call to get_openviking_service()
_instance: Optional["OpenVikingService"] = None


class OpenVikingService:
    """High-level wrapper around OpenViking for PR review workflows."""

    REVIEWS_DIR = "reviews"
    CODEBASE_DIR = "codebase"

    def __init__(self, data_path: str | None = None):
        import openviking as ov

        self._data_path = data_path or settings.OPENVIKING_DATA_PATH
        os.makedirs(self._data_path, exist_ok=True)

        self._client = ov.OpenViking(path=self._data_path)
        self._client.initialize()
        self._ensure_dirs()

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _ensure_dirs(self) -> None:
        """Ensure top-level Viking directories exist."""
        for d in (self.REVIEWS_DIR, self.CODEBASE_DIR):
            try:
                self._client.mkdir(f"viking://{d}")
            except Exception:
                pass  # already exists

    def _review_uri(self, repo: str, pr: int) -> str:
        safe_repo = repo.replace("/", "_")
        return f"viking://{self.REVIEWS_DIR}/{safe_repo}_pr{pr}.json"

    # ------------------------------------------------------------------
    # Review history (incremental review support)
    # ------------------------------------------------------------------

    def store_review(
        self,
        repo_full_name: str,
        pr_number: int,
        head_sha: str,
        file_hashes: dict[str, str],
        review_data: dict,
    ) -> None:
        """Persist a review result so future runs can skip unchanged files.

        Writes a JSON file to the data directory and indexes it in OpenViking.
        """
        record = {
            "repo": repo_full_name,
            "pr": pr_number,
            "head_sha": head_sha,
            "file_hashes": file_hashes,
            "summary": review_data.get("summary", ""),
            "review_event": review_data.get("review_event", ""),
            "comment_count": len(review_data.get("inline_comments", [])),
        }

        # Write to a temp file and add as resource
        reviews_dir = Path(self._data_path) / self.REVIEWS_DIR
        reviews_dir.mkdir(parents=True, exist_ok=True)

        safe_repo = repo_full_name.replace("/", "_")
        file_path = reviews_dir / f"{safe_repo}_pr{pr_number}.json"
        file_path.write_text(json.dumps(record, indent=2))

        try:
            self._client.add_resource(
                path=str(file_path),
                to=f"viking://{self.REVIEWS_DIR}",
                wait=True,
                timeout=30,
            )
        except Exception as exc:
            logger.warning("Failed to index review in OpenViking: %s", exc)

    def get_previous_review(
        self, repo_full_name: str, pr_number: int
    ) -> Optional[dict]:
        """Retrieve the most recent review record for a PR."""
        safe_repo = repo_full_name.replace("/", "_")
        file_path = (
            Path(self._data_path)
            / self.REVIEWS_DIR
            / f"{safe_repo}_pr{pr_number}.json"
        )
        if file_path.exists():
            try:
                return json.loads(file_path.read_text())
            except (json.JSONDecodeError, OSError) as exc:
                logger.warning("Failed to read previous review: %s", exc)
        return None

    # ------------------------------------------------------------------
    # Codebase knowledge (context enhancement)
    # ------------------------------------------------------------------

    def index_repo(self, repo_local_path: str, repo_full_name: str) -> None:
        """Add (or re-index) a local repository in the codebase space."""
        if not os.path.isdir(repo_local_path):
            logger.warning("Repo path does not exist: %s", repo_local_path)
            return
        try:
            self._client.add_resource(
                path=repo_local_path,
                to=f"viking://{self.CODEBASE_DIR}",
                wait=False,
                build_index=True,
                summarize=True,
            )
        except Exception as exc:
            logger.warning("Failed to index repo in OpenViking: %s", exc)

    def query_codebase_knowledge(
        self, query: str, limit: int = 5
    ) -> list[str]:
        """Semantic search over indexed codebase for relevant context."""
        try:
            results = self._client.find(
                query=query,
                target_uri=f"viking://{self.CODEBASE_DIR}",
                limit=limit,
            )
            # find() returns a list of result objects; extract content
            if isinstance(results, list):
                snippets = []
                for r in results:
                    if isinstance(r, dict):
                        text = r.get("content") or r.get("text") or str(r)
                    else:
                        text = str(r)
                    if text:
                        snippets.append(text)
                return snippets
            return []
        except Exception as exc:
            logger.warning("OpenViking codebase query failed: %s", exc)
            return []

    def query_review_history(
        self, query: str, limit: int = 5
    ) -> list[str]:
        """Semantic search over past reviews for relevant context."""
        try:
            results = self._client.find(
                query=query,
                target_uri=f"viking://{self.REVIEWS_DIR}",
                limit=limit,
            )
            if isinstance(results, list):
                snippets = []
                for r in results:
                    if isinstance(r, dict):
                        text = r.get("content") or r.get("text") or str(r)
                    else:
                        text = str(r)
                    if text:
                        snippets.append(text)
                return snippets
            return []
        except Exception as exc:
            logger.warning("OpenViking review history query failed: %s", exc)
            return []

    def get_repo_overview(self, repo_full_name: str) -> str:
        """Get high-level overview of the codebase via OpenViking L1 abstraction."""
        try:
            return self._client.overview(f"viking://{self.CODEBASE_DIR}")
        except Exception as exc:
            logger.debug("No codebase overview available: %s", exc)
            return ""


def get_openviking_service() -> OpenVikingService:
    """Return a lazily-initialised singleton OpenVikingService."""
    global _instance
    if _instance is None:
        _instance = OpenVikingService()
    return _instance
