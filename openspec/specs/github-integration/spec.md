## ADDED Requirements

### Requirement: Fetch PR metadata from GitHub
The system SHALL retrieve PR title, body, changed file list, and unified diff text from GitHub using PyGithub, given a repo full name and PR number.

#### Scenario: Successful PR metadata fetch
- **WHEN** `get_pr_details(repo_full_name, pr_number)` is called with valid credentials
- **THEN** the service returns a dict containing `pr_title`, `pr_body`, `changed_files` (list of file dicts with `filename`, `status`, `additions`, `deletions`, `patch`), and `diff_text` (full unified diff)

#### Scenario: PR not found
- **WHEN** `get_pr_details` is called with a non-existent PR number
- **THEN** the service raises a `ValueError` with a message containing the PR number

#### Scenario: Invalid authentication
- **WHEN** the GitHub token is empty or invalid
- **THEN** the service raises an exception at initialization time

### Requirement: Post atomic review to GitHub
The system SHALL post a complete review (summary body + inline comments + review event) to a GitHub PR as a single atomic operation using `PullRequest.create_review()`.

#### Scenario: Successful review post with inline comments
- **WHEN** `post_review(repo_full_name, pr_number, summary, event, comments)` is called with valid data
- **THEN** the service creates a single GitHub Review containing all inline comments and the summary, and returns the review ID

#### Scenario: Post review with no inline comments
- **WHEN** `post_review` is called with an empty comments list
- **THEN** the service creates a review with only the summary body and the specified event

#### Scenario: Invalid diff position in comment
- **WHEN** a comment references a position that does not exist in the diff
- **THEN** the service SHALL skip that comment and log a warning, posting the remaining valid comments
