## ADDED Requirements

### Requirement: LangGraph StateGraph with 9 sequential nodes
The system SHALL define a LangGraph `StateGraph` using `PRReviewState` as state type, containing exactly 9 nodes in sequence: `fetch_pr_metadata` → `load_context` → `smart_filter` → `check_incremental` → `run_security_scan` → `review_files` → `synthesize` → `post_review` → `persist_results`. The graph MUST compile without errors.

#### Scenario: Graph compiles successfully
- **WHEN** `build_graph()` is called
- **THEN** it MUST return a compiled LangGraph graph object without raising exceptions

#### Scenario: Graph executes end-to-end with stub nodes
- **WHEN** the compiled graph is invoked with a valid initial `PRReviewState`
- **THEN** all 9 nodes MUST execute in sequence and the final state MUST contain all fields populated (even if with empty/default values)

### Requirement: Each stub node returns its responsible state fields
Each node function SHALL accept `PRReviewState` and return a `dict` containing only the fields that node is responsible for. The `fetch_pr_metadata` and `post_review` nodes SHALL call real services instead of returning stub data. All other nodes SHALL remain as stubs returning type-correct default values.

#### Scenario: fetch_pr_metadata returns real GitHub PR data
- **WHEN** `fetch_pr_metadata` is called with a state containing valid `repo_full_name` and `pr_number`
- **THEN** it MUST call `github_service` to fetch real PR data and return a dict with `pr_title` (actual PR title), `pr_body` (actual PR body), `changed_files` (list of real changed file dicts), and `diff_text` (actual unified diff)

#### Scenario: fetch_pr_metadata handles missing repository
- **WHEN** `fetch_pr_metadata` is called and the local repo path does not exist
- **THEN** it MUST return a dict with `error` set to a descriptive message and other fields as empty defaults

#### Scenario: post_review posts real review to GitHub
- **WHEN** `post_review` is called with a state containing `inline_comments`, `summary`, and `review_event`
- **THEN** it MUST call `github_service.post_review()` to create an atomic GitHub Review and return a dict with `github_review_id` set to the actual review ID returned by GitHub

#### Scenario: post_review handles empty review gracefully
- **WHEN** `post_review` is called with empty `inline_comments` and a summary
- **THEN** it MUST still post the review with the summary body and return the review ID

### Requirement: Graph is importable as module-level singleton
The system SHALL expose a `review_graph` object at module level in `app/agents/graph.py` that is the compiled graph, ready to be invoked by API handlers.

#### Scenario: Import graph from agents module
- **WHEN** `from app.agents.graph import review_graph` is executed
- **THEN** `review_graph` MUST be a callable compiled LangGraph object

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
