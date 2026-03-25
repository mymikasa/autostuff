"""SHA-256 content hashing for incremental review cache keys."""

import hashlib


def hash_content(content: str) -> str:
    """Return the SHA-256 hex digest of the given string content."""
    return hashlib.sha256(content.encode()).hexdigest()


def hash_file_dict(file_path: str, content: str) -> dict:
    """Return a dict with path and its content hash."""
    return {"path": file_path, "hash": hash_content(content)}
