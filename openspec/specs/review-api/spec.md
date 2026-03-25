## ADDED Requirements

### Requirement: GitHub Webhook endpoint receives PR events
The system SHALL expose `POST /webhook/github` that accepts GitHub `pull_request` webhook events. The endpoint MUST validate the `X-Hub-Signature-256` header against the configured `GITHUB_WEBHOOK_SECRET`. On valid `opened` or `synchronize` action, it SHALL trigger a review in the background and return HTTP 202.

#### Scenario: Valid webhook triggers background review
- **WHEN** a valid `pull_request` webhook with action `opened` is received
- **THEN** the endpoint MUST return HTTP 202 with a `review_id` and start the review graph execution in the background

#### Scenario: Invalid signature is rejected
- **WHEN** a webhook request with an invalid or missing `X-Hub-Signature-256` is received
- **THEN** the endpoint MUST return HTTP 403

#### Scenario: Non-PR events are ignored
- **WHEN** a webhook with an action other than `opened` or `synchronize` is received
- **THEN** the endpoint MUST return HTTP 200 with a message indicating the event was ignored

### Requirement: Manual review trigger endpoint
The system SHALL expose `POST /review` that accepts a JSON body with `repo_full_name` (str) and `pr_number` (int). It SHALL trigger the review graph in the background and return HTTP 202 with a `review_id`.

#### Scenario: Manual trigger starts review
- **WHEN** a valid `POST /review` request is received with `repo_full_name` and `pr_number`
- **THEN** the endpoint MUST return HTTP 202 with a JSON body containing `review_id`

### Requirement: Review status query endpoint
The system SHALL expose `GET /review/{review_id}` that returns the current status of a review. Status SHALL include `status` (one of "pending", "running", "completed", "failed"), `summary` (str, empty if not completed), and `comment_count` (int).

#### Scenario: Query pending review
- **WHEN** `GET /review/{review_id}` is called for a review that was just triggered
- **THEN** it MUST return HTTP 200 with `status` as "pending" or "running"

#### Scenario: Query non-existent review
- **WHEN** `GET /review/{review_id}` is called with an unknown ID
- **THEN** it MUST return HTTP 404

### Requirement: Config extended with new settings
The system SHALL extend the existing `Settings` class with: `ANTHROPIC_API_KEY` (str, default ""), `LLM_PROVIDER` (str, default "openai"), `LLM_MODEL` (str, default "gpt-4-turbo"), `OPENVIKING_DATA_PATH` (str, default "./data/openviking"), `REPOS_BASE_PATH` (str, default "/data/repos"), `MAX_FILES_TO_REVIEW` (int, default 30).

#### Scenario: Config loads from environment
- **WHEN** the application starts with environment variables set
- **THEN** `Settings()` MUST load all new fields from environment or use defaults

### Requirement: API routes mounted on main app
The system SHALL mount webhook and review routers on the FastAPI app in `main.py`. All routes MUST be accessible without prefix.

#### Scenario: Health check still works
- **WHEN** `GET /health` is called
- **THEN** the existing health check MUST still return HTTP 200

#### Scenario: New routes are accessible
- **WHEN** the FastAPI app starts
- **THEN** `/webhook/github`, `/review`, and `/review/{review_id}` endpoints MUST be registered and accessible
