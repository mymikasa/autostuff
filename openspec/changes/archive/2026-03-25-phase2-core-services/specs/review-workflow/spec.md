## MODIFIED Requirements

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

#### Scenario: synthesize stub returns review conclusion fields
- **WHEN** `synthesize` is called
- **THEN** it MUST return a dict with keys `inline_comments`, `summary`, `review_event` where `review_event` is one of "APPROVE", "REQUEST_CHANGES", "COMMENT"
