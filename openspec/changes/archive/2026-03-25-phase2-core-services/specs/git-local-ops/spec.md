## ADDED Requirements

### Requirement: Fetch and checkout PR branch locally
The system SHALL fetch the latest remote refs and checkout the PR head commit in a local repository clone.

#### Scenario: Successful fetch and checkout
- **WHEN** `checkout_pr(repo_path, head_sha)` is called with a valid local repo path and commit SHA
- **THEN** the local repository is updated via `git fetch --all` and the working tree is checked out to the specified SHA

#### Scenario: Repository path does not exist
- **WHEN** `checkout_pr` is called with a non-existent path
- **THEN** the service raises a `FileNotFoundError`

### Requirement: Read file content at specific commit
The system SHALL read the content of a file at a specific git commit SHA without changing the working tree.

#### Scenario: Read existing file at commit
- **WHEN** `read_file_at_commit(repo_path, commit_sha, file_path)` is called for a file that exists at that commit
- **THEN** the service returns the file content as a string

#### Scenario: File does not exist at commit
- **WHEN** `read_file_at_commit` is called for a file that does not exist at the given commit
- **THEN** the service returns `None`
