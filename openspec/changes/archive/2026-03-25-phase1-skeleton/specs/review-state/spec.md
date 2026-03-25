## ADDED Requirements

### Requirement: PRReviewState defines the complete state contract
The system SHALL define a `PRReviewState` TypedDict that contains all fields needed by the 9-node LangGraph workflow. Each field SHALL be annotated with which node is responsible for writing it. The state MUST include sections for: input, PR metadata, context, filtering, incremental, security, review results, and output.

#### Scenario: State contains all required input fields
- **WHEN** a review is triggered (via webhook or manual API)
- **THEN** the initial state MUST contain `repo_full_name`, `pr_number`, `base_sha`, `head_sha`, and `repo_local_path`

#### Scenario: State contains all intermediate fields
- **WHEN** the LangGraph workflow executes through all nodes
- **THEN** each node MUST be able to read its input fields and write its output fields without key errors

### Requirement: InlineComment type defines per-line review comments
The system SHALL define an `InlineComment` TypedDict with fields: `path` (str), `line` (int), `side` (str), `body` (str), `category` (str), and `severity` (str). Category values SHALL be one of: "bug", "security", "style", "performance". Severity values SHALL be one of: "critical", "warning", "suggestion".

#### Scenario: InlineComment is usable in state
- **WHEN** the `review_files` node produces comments
- **THEN** each comment MUST conform to the `InlineComment` type and be storable in `PRReviewState.inline_comments`

### Requirement: FileReviewResult type defines per-file review output
The system SHALL define a `FileReviewResult` TypedDict with fields: `path` (str), `comments` (list of InlineComment), `risk_level` (str), `skipped` (bool), `skip_reason` (optional str).

#### Scenario: FileReviewResult captures skipped files
- **WHEN** a file is skipped during smart filtering
- **THEN** a `FileReviewResult` with `skipped=True` and a non-empty `skip_reason` MUST be created

### Requirement: SecurityFinding type defines external tool output
The system SHALL define a `SecurityFinding` TypedDict with fields: `tool` (str), `path` (str), `line` (int), `rule_id` (str), `message` (str), `severity` (str).

#### Scenario: SecurityFinding captures Bandit output
- **WHEN** the security scan node processes Bandit results
- **THEN** each finding MUST be representable as a `SecurityFinding` with `tool="bandit"`

### Requirement: API models for request/response
The system SHALL define Pydantic models: `ManualReviewRequest` (with `repo_full_name` and `pr_number` fields), `ReviewResponse` (with `review_id`, `summary`, `comment_count`, `status` fields), and `WebhookPayload` (matching GitHub pull_request event structure).

#### Scenario: ManualReviewRequest validates input
- **WHEN** a POST request is sent to `/review` with `repo_full_name` and `pr_number`
- **THEN** the request body MUST be validated as `ManualReviewRequest`

#### Scenario: ReviewResponse serializes output
- **WHEN** a review completes
- **THEN** the result MUST be serializable as `ReviewResponse` JSON
