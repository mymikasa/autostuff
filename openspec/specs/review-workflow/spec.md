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
Each node function SHALL accept `PRReviewState` and return a `dict` containing only the fields that node is responsible for. Stub implementations SHALL return type-correct default values (empty lists, empty strings, empty dicts as appropriate).

#### Scenario: fetch_pr_metadata stub returns metadata fields
- **WHEN** `fetch_pr_metadata` is called with initial state
- **THEN** it MUST return a dict with keys `pr_title`, `pr_body`, `changed_files`, `diff_text`

#### Scenario: synthesize stub returns review conclusion fields
- **WHEN** `synthesize` is called
- **THEN** it MUST return a dict with keys `inline_comments`, `summary`, `review_event` where `review_event` is one of "APPROVE", "REQUEST_CHANGES", "COMMENT"

#### Scenario: post_review stub returns output fields
- **WHEN** `post_review` is called
- **THEN** it MUST return a dict with key `github_review_id` set to a stub integer value

### Requirement: Graph is importable as module-level singleton
The system SHALL expose a `review_graph` object at module level in `app/agents/graph.py` that is the compiled graph, ready to be invoked by API handlers.

#### Scenario: Import graph from agents module
- **WHEN** `from app.agents.graph import review_graph` is executed
- **THEN** `review_graph` MUST be a callable compiled LangGraph object
