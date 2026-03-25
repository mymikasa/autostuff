## ADDED Requirements

### Requirement: Bandit integration
The system SHALL run Bandit on changed Python files via subprocess with `--format json` flag and parse the JSON output into a list of `SecurityFinding` objects containing: file path, line number, severity, confidence, issue text, and tool name.

#### Scenario: Bandit finds issues
- **WHEN** Bandit reports 2 findings in `app/crypto.py`
- **THEN** the system SHALL produce 2 SecurityFinding objects with tool="bandit"

#### Scenario: No Python files changed
- **WHEN** the PR contains no .py files
- **THEN** Bandit SHALL be skipped and return an empty list

#### Scenario: Bandit not installed
- **WHEN** the `bandit` executable is not found on the system
- **THEN** the system SHALL log a warning and return an empty list without raising an error

### Requirement: Semgrep integration
The system SHALL run Semgrep on changed files via subprocess with `--json` flag and parse the output into SecurityFinding objects.

#### Scenario: Semgrep finds issues
- **WHEN** Semgrep reports findings across multiple files
- **THEN** each finding SHALL be converted to a SecurityFinding with tool="semgrep"

#### Scenario: Semgrep not installed
- **WHEN** the `semgrep` executable is not found on the system
- **THEN** the system SHALL log a warning and return an empty list without raising an error

#### Scenario: Semgrep timeout
- **WHEN** Semgrep execution exceeds 60 seconds
- **THEN** the process SHALL be terminated and an empty list returned with a warning log

### Requirement: Concurrent scan execution
The system SHALL run Bandit and Semgrep concurrently using asyncio and merge their results into a single list of SecurityFinding objects.

#### Scenario: Both tools produce findings
- **WHEN** Bandit finds 2 issues and Semgrep finds 3 issues
- **THEN** the merged result SHALL contain 5 SecurityFinding objects
