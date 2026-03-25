"""Tests for file_classifier tool."""

from app.tools.file_classifier import score_file, classify_files


def _file(name, additions=10, deletions=5):
    return {"filename": name, "additions": additions, "deletions": deletions}


def test_code_file_gets_base_score():
    f = _file("src/main.py")
    assert score_file(f, [f]) >= 3


def test_security_sensitive_path_boost():
    f = _file("app/auth/login.py")
    assert score_file(f, [f]) >= 5


def test_lock_file_penalized():
    f = _file("package-lock.json")
    assert score_file(f, [f]) < 1


def test_doc_file_penalized():
    f = _file("README.md")
    assert score_file(f, [f]) < 1


def test_large_change_boost():
    f = _file("app/service.py", additions=80, deletions=30)
    s1 = score_file(f, [f])
    f2 = _file("app/service.py", additions=5, deletions=2)
    s2 = score_file(f2, [f2])
    assert s1 > s2


def test_classify_files_respects_max_for_medium():
    """max_files caps medium-priority files; high-priority always included."""
    # Medium-priority files: code files with small changes (score=3, priority=medium)
    files = [_file(f"src/f{i}.py", additions=5, deletions=2) for i in range(10)]
    _, to_review, skipped = classify_files(files, max_files=3)
    assert len(to_review) <= 3
    assert len(skipped) >= 7


def test_classify_files_empty():
    scored, to_review, skipped = classify_files([])
    assert scored == [] and to_review == [] and skipped == []
