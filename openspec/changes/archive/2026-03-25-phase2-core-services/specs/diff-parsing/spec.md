## ADDED Requirements

### Requirement: Parse unified diff into structured file diffs
The system SHALL parse a unified diff string into a list of per-file diff structures, each containing the filename and hunk information.

#### Scenario: Parse multi-file diff
- **WHEN** `parse_diff(diff_text)` is called with a unified diff containing changes to multiple files
- **THEN** the parser returns a list of file diff objects, each with `path`, and a list of `hunks` (each hunk with `old_start`, `old_count`, `new_start`, `new_count`, and `lines`)

#### Scenario: Empty diff
- **WHEN** `parse_diff` is called with an empty string
- **THEN** the parser returns an empty list

### Requirement: Map source line number to GitHub diff position
The system SHALL map a (file_path, line_number) pair to the corresponding GitHub diff position integer, suitable for use in the GitHub Review API `position` field.

#### Scenario: Line within a hunk
- **WHEN** `get_diff_position(parsed_diff, file_path, line_number)` is called for a line that appears in the diff
- **THEN** the function returns the 1-based position counting from the start of the file's diff (including hunk headers)

#### Scenario: Line not in diff
- **WHEN** `get_diff_position` is called for a line that is not part of any hunk in the diff
- **THEN** the function returns `None`

#### Scenario: File not in diff
- **WHEN** `get_diff_position` is called for a file that does not appear in the diff
- **THEN** the function returns `None`
