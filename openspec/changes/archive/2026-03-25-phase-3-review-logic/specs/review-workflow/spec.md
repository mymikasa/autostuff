## MODIFIED Requirements

### Requirement: smart_filter node processes changed files
The `smart_filter` node SHALL call `file_classifier` to score and classify all files from `state["changed_files"]`, populate `file_priority` with scored file entries, `files_to_review` with selected file paths, and `files_skipped` with excluded file paths.

#### Scenario: PR with mixed file types
- **WHEN** a PR contains 5 Python files, 2 markdown files, and 1 lock file
- **THEN** `files_to_review` SHALL contain the Python files and `files_skipped` SHALL contain the markdown and lock files

### Requirement: review_files node performs LLM review
The `review_files` node SHALL use `files_to_review` (or `files_needing_review` if available from incremental check) to determine which files to review, build prompts via `review.py`, call the LLM concurrently, and populate `file_reviews` with per-file results.

#### Scenario: No files to review
- **WHEN** `files_to_review` is empty
- **THEN** `file_reviews` SHALL be an empty list

#### Scenario: Files available for review
- **WHEN** 3 files are in `files_to_review`
- **THEN** the node SHALL produce 3 entries in `file_reviews`

### Requirement: synthesize node produces final review
The `synthesize` node SHALL aggregate all `file_reviews` into `inline_comments`, deduplicate them, generate a `summary` via LLM, and set `review_event` based on severity rules.

#### Scenario: End-to-end synthesis
- **WHEN** `file_reviews` contains results from 3 files with a total of 10 comments
- **THEN** `inline_comments` SHALL contain deduplicated comments, `summary` SHALL be a non-empty string, and `review_event` SHALL be one of APPROVE/REQUEST_CHANGES/COMMENT

### Requirement: run_security_scan node invokes security tools
The `run_security_scan` node SHALL call `security_service` with the list of changed file paths and the local repo path, and populate `security_findings` with the results.

#### Scenario: Security scan with findings
- **WHEN** changed files contain Python files with known security issues
- **THEN** `security_findings` SHALL contain SecurityFinding entries from Bandit and/or Semgrep

#### Scenario: No local repo path
- **WHEN** `repo_local_path` is not set in state
- **THEN** the node SHALL return empty `security_findings` and log a warning
