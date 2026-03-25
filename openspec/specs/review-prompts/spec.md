## ADDED Requirements

### Requirement: Single-file review prompt construction
The system SHALL construct a review prompt for each file that includes:
- The file's full content (truncated if exceeding token budget)
- The unified diff for that file
- Review rules (if available from state)
- Security scan findings relevant to that file (if any)
- Instruction to review across four dimensions: bug/quality, security, style, performance

#### Scenario: File with security findings
- **WHEN** building a prompt for `app/auth.py` that has 2 Bandit findings
- **THEN** the prompt SHALL include those security findings as additional context for the LLM

#### Scenario: Large file truncation
- **WHEN** a file's content exceeds the token budget
- **THEN** the system SHALL truncate to diff-relevant lines (changed lines ± surrounding context) rather than omitting the file entirely

### Requirement: Structured review output format
The review prompt SHALL instruct the LLM to output a JSON array of comments, each with fields: `path` (str), `line` (int, line number in the new file), `category` (one of: bug, security, style, performance), `severity` (one of: critical, warning, suggestion), and `body` (str, the review comment text).

#### Scenario: LLM produces valid output
- **WHEN** the LLM reviews a file with issues
- **THEN** each comment SHALL contain all required fields with valid enum values

#### Scenario: No issues found
- **WHEN** the LLM reviews a clean file
- **THEN** it SHALL return an empty JSON array

### Requirement: Summary prompt construction
The system SHALL construct a summary prompt that takes all per-file review comments and produces:
- A concise overall summary of the PR's quality
- The recommended review event (APPROVE / REQUEST_CHANGES / COMMENT)

#### Scenario: PR with critical issues
- **WHEN** aggregated comments contain at least one `critical` severity item
- **THEN** the summary SHALL recommend `REQUEST_CHANGES`

#### Scenario: Clean PR
- **WHEN** aggregated comments contain only `suggestion` severity items or no comments
- **THEN** the summary SHALL recommend `APPROVE`
