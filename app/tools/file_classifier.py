"""Rule-based file risk scoring and classification for smart filtering."""

import os
from pathlib import PurePosixPath

_CODE_EXTENSIONS = {
    ".py", ".js", ".ts", ".tsx", ".jsx", ".go", ".java", ".rs",
    ".rb", ".c", ".cpp", ".h", ".hpp", ".cs", ".swift", ".kt",
}

_AUTOGEN_PATTERNS = {
    "package-lock.json", "yarn.lock", "pnpm-lock.yaml", "poetry.lock",
    "Pipfile.lock", "Cargo.lock", "go.sum", "composer.lock",
}

_AUTOGEN_DIRS = {"vendor", "node_modules", "__pycache__", ".next", "dist", "build"}

_DOC_EXTENSIONS = {".md", ".txt", ".rst", ".adoc"}

_SECURITY_KEYWORDS = {
    "auth", "crypto", "password", "token", "payment", "middleware",
    "secret", "key", "session", "oauth", "jwt", "credential",
}

_API_KEYWORDS = {"route", "endpoint", "api", "view", "controller", "handler"}
_DB_KEYWORDS = {"model", "schema", "migration", "serializer", "orm"}


def score_file(file_info: dict, all_changed_files: list[dict]) -> int:
    """Score a single file based on deterministic rules.

    Args:
        file_info: Dict with at least "filename" and "changes" (line count) keys.
        all_changed_files: All changed files in the PR (for test-file heuristic).

    Returns:
        Integer risk score.
    """
    filename = file_info.get("filename", "")
    changes = file_info.get("changes", 0) or (
        file_info.get("additions", 0) + file_info.get("deletions", 0)
    )
    path = PurePosixPath(filename)
    ext = path.suffix.lower()
    parts_lower = filename.lower()

    score = 0

    # +3 for code files
    if ext in _CODE_EXTENSIONS:
        score += 3

    # +2 for >50 changed lines
    if changes > 50:
        score += 2

    # +2 for security-sensitive paths
    if any(kw in parts_lower for kw in _SECURITY_KEYWORDS):
        score += 2

    # +1 for API / DB / serialization related
    if any(kw in parts_lower for kw in _API_KEYWORDS | _DB_KEYWORDS):
        score += 1

    # -3 for auto-generated files
    if path.name in _AUTOGEN_PATTERNS or ".min." in path.name:
        score -= 3
    if any(part in _AUTOGEN_DIRS for part in path.parts):
        score -= 3

    # -3 for pure documentation
    if ext in _DOC_EXTENSIONS:
        score -= 3

    # -2 for test-only files when no source in same dir changed
    if _is_test_file(filename):
        dir_name = str(path.parent)
        has_source_sibling = any(
            str(PurePosixPath(f.get("filename", "")).parent) == dir_name
            and not _is_test_file(f.get("filename", ""))
            and PurePosixPath(f.get("filename", "")).suffix.lower() in _CODE_EXTENSIONS
            for f in all_changed_files
            if f.get("filename") != filename
        )
        if not has_source_sibling:
            score -= 2

    return score


def _is_test_file(filename: str) -> bool:
    name = os.path.basename(filename).lower()
    return (
        name.startswith("test_")
        or name.endswith("_test.py")
        or name.endswith(".test.js")
        or name.endswith(".test.ts")
        or name.endswith(".test.tsx")
        or name.endswith(".spec.js")
        or name.endswith(".spec.ts")
        or "/tests/" in filename.lower()
        or "/test/" in filename.lower()
    )


def classify_files(
    changed_files: list[dict],
    max_files: int = 30,
) -> tuple[list[dict], list[str], list[str]]:
    """Classify and select files for review.

    Returns:
        (file_priority, files_to_review, files_skipped) where
        file_priority is a list of {filename, score, priority} dicts.
    """
    scored: list[dict] = []
    for f in changed_files:
        s = score_file(f, changed_files)
        priority = "high" if s >= 4 else ("medium" if s >= 1 else "skip")
        scored.append({
            "filename": f.get("filename", ""),
            "score": s,
            "priority": priority,
        })

    # Sort by score descending
    scored.sort(key=lambda x: x["score"], reverse=True)

    high = [f for f in scored if f["priority"] == "high"]
    medium = [f for f in scored if f["priority"] == "medium"]
    skipped = [f for f in scored if f["priority"] == "skip"]

    # All high must be included, fill remaining budget with medium
    budget = max(0, max_files - len(high))
    selected_medium = medium[:budget]
    skipped_medium = medium[budget:]

    files_to_review = [f["filename"] for f in high + selected_medium]
    files_skipped = [f["filename"] for f in skipped + skipped_medium]

    return scored, files_to_review, files_skipped
