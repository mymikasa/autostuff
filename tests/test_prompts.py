"""Tests for prompt builders."""

from app.prompts.review import build_file_review_prompt
from app.prompts.summary import build_summary_prompt


def test_file_review_prompt_contains_file():
    prompt = build_file_review_prompt(
        file_path="app/main.py",
        file_content="print('hello')",
        diff="+ print('hello')",
    )
    assert "app/main.py" in prompt
    assert "print('hello')" in prompt
    assert "JSON" in prompt


def test_file_review_prompt_includes_rules():
    prompt = build_file_review_prompt(
        file_path="x.py",
        file_content="",
        diff="",
        review_rules="Always use type hints",
    )
    assert "Always use type hints" in prompt


def test_file_review_prompt_includes_security_findings():
    findings = [{"tool": "bandit", "message": "eval() used", "line": 5, "severity": "high"}]
    prompt = build_file_review_prompt(
        file_path="x.py",
        file_content="",
        diff="",
        security_findings=findings,
    )
    assert "eval() used" in prompt


def test_file_review_prompt_truncates_long_content():
    long_content = "x" * 20_000
    prompt = build_file_review_prompt(
        file_path="big.py",
        file_content=long_content,
        diff="",
    )
    assert "[truncated]" in prompt


def test_summary_prompt_contains_comments():
    comments = [{"path": "a.py", "line": 1, "body": "fix this", "severity": "critical"}]
    prompt = build_summary_prompt(comments, pr_title="My PR", pr_body="desc")
    assert "fix this" in prompt
    assert "My PR" in prompt
