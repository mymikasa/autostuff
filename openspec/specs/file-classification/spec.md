## ADDED Requirements

### Requirement: File risk scoring
The system SHALL assign a numeric risk score to each changed file based on deterministic rules:
- +3 for code files (.py, .js, .ts, .go, .java, .rs, .rb, .c, .cpp, .h)
- +2 for files with >50 changed lines
- +2 for security-sensitive paths (containing: auth, crypto, password, token, payment, middleware, secret, key)
- +1 for API routes, database models, or serialization-related files
- -3 for auto-generated files (lock files, .min.js, vendor/, node_modules/, __pycache__/)
- -3 for pure documentation files (.md, .txt, .rst)
- -2 for test-only files when no source code in the same directory is also changed

#### Scenario: Python source file with auth in path
- **WHEN** a changed file is `app/services/auth_handler.py` with 60 lines changed
- **THEN** the score SHALL be at least 7 (+3 code + +2 lines + +2 security-sensitive)

#### Scenario: Lock file
- **WHEN** a changed file is `package-lock.json`
- **THEN** the score SHALL be negative due to auto-generated penalty

#### Scenario: Markdown documentation
- **WHEN** a changed file is `docs/README.md` with 10 lines changed
- **THEN** the score SHALL be negative due to documentation penalty

### Requirement: File priority classification
The system SHALL classify files into priority tiers based on their risk score:
- score >= 4 → `high` (MUST be reviewed)
- score >= 1 → `medium` (reviewed if within budget)
- score < 1 → `skip` (excluded from review)

#### Scenario: High priority file
- **WHEN** a file has risk score 5
- **THEN** it SHALL be classified as `high` priority

#### Scenario: Skipped file
- **WHEN** a file has risk score 0
- **THEN** it SHALL be classified as `skip` and excluded from review

### Requirement: Review budget enforcement
The system SHALL respect `MAX_FILES_TO_REVIEW` config limit. All `high` priority files MUST be included. Remaining budget SHALL be filled with `medium` priority files sorted by descending score.

#### Scenario: Budget exceeded
- **WHEN** there are 3 high-priority and 10 medium-priority files, and MAX_FILES_TO_REVIEW is 8
- **THEN** all 3 high-priority files and top 5 medium-priority files (by score) SHALL be selected
