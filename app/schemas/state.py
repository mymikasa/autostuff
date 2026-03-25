from __future__ import annotations

from typing import Optional, TypedDict


class InlineComment(TypedDict):
    path: str
    line: int  # diff position
    side: str  # "RIGHT" for new code
    body: str
    category: str  # "bug" | "security" | "style" | "performance"
    severity: str  # "critical" | "warning" | "suggestion"


class FileReviewResult(TypedDict):
    path: str
    comments: list[InlineComment]
    risk_level: str  # "high" | "medium" | "low"
    skipped: bool
    skip_reason: Optional[str]


class SecurityFinding(TypedDict):
    tool: str  # "bandit" | "semgrep"
    path: str
    line: int
    rule_id: str
    message: str
    severity: str


class PRReviewState(TypedDict):
    # --- Input (set by trigger) ---
    repo_full_name: str
    pr_number: int
    base_sha: str
    head_sha: str
    repo_local_path: str

    # --- PR Metadata (set by fetch_pr_metadata) ---
    pr_title: str
    pr_body: str
    changed_files: list[dict]
    diff_text: str

    # --- Context (set by load_context) ---
    review_rules: str
    codebase_knowledge: list[str]

    # --- Filtering (set by smart_filter) ---
    file_priority: list[dict]
    files_to_review: list[str]
    files_skipped: list[str]

    # --- Incremental (set by check_incremental) ---
    previously_reviewed: dict
    files_needing_review: list[str]

    # --- Security (set by run_security_scan) ---
    security_findings: list[SecurityFinding]

    # --- Review (set by review_files) ---
    file_reviews: list[FileReviewResult]

    # --- Synthesis (set by synthesize) ---
    inline_comments: list[InlineComment]
    summary: str
    review_event: str  # "APPROVE" | "REQUEST_CHANGES" | "COMMENT"

    # --- Output (set by post_review) ---
    github_review_id: Optional[int]
    error: Optional[str]
