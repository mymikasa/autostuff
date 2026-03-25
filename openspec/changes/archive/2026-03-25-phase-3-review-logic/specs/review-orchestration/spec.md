## ADDED Requirements

### Requirement: Concurrent file review with semaphore
The `review_files` node SHALL review files concurrently using `asyncio.gather` with a semaphore limit of 5. Each file review SHALL call the LLM with the prompt from `review.py` and parse the structured JSON response into a list of `InlineComment` objects.

#### Scenario: Review 8 files concurrently
- **WHEN** 8 files need review
- **THEN** at most 5 LLM calls SHALL be in-flight simultaneously, and all 8 files SHALL be reviewed

#### Scenario: LLM returns malformed JSON
- **WHEN** the LLM response for a file cannot be parsed as valid JSON
- **THEN** the system SHALL attempt to extract JSON from the response text, and if that fails, log a warning and skip that file's comments

### Requirement: Comment deduplication
The `synthesize` node SHALL deduplicate inline comments by (path, line, category) tuple. When duplicates exist, the comment with higher severity SHALL be kept.

#### Scenario: Duplicate comments on same line
- **WHEN** two comments exist for `app/main.py` line 42 with category "style", one warning and one suggestion
- **THEN** only the warning-severity comment SHALL be retained

### Requirement: Review event decision
The `synthesize` node SHALL determine the review event based on comment severities:
- Any `critical` → `REQUEST_CHANGES`
- Any `warning` (no critical) → `COMMENT`
- Only `suggestion` or no comments → `APPROVE`

#### Scenario: Mixed severities
- **WHEN** comments include 1 critical and 3 suggestions
- **THEN** the review event SHALL be `REQUEST_CHANGES`

#### Scenario: No comments
- **WHEN** no inline comments are produced after review
- **THEN** the review event SHALL be `APPROVE` with a positive summary

### Requirement: Summary generation
The `synthesize` node SHALL call the LLM with the summary prompt to generate a human-readable overall assessment of the PR, referencing key findings across all reviewed files.

#### Scenario: PR with multiple issues across files
- **WHEN** 3 files have warnings and 1 has a critical issue
- **THEN** the summary SHALL mention the critical issue prominently and provide an overview of other findings
