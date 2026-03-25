"""Tests for content_hasher tool."""

from app.tools.content_hasher import hash_content, hash_file_dict


def test_hash_content_deterministic():
    assert hash_content("hello") == hash_content("hello")


def test_hash_content_different_inputs():
    assert hash_content("a") != hash_content("b")


def test_hash_content_empty():
    h = hash_content("")
    assert isinstance(h, str) and len(h) == 64


def test_hash_file_dict():
    result = hash_file_dict("foo.py", "print(1)")
    assert result["path"] == "foo.py"
    assert isinstance(result["hash"], str) and len(result["hash"]) == 64
