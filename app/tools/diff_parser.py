"""Parse unified diffs and map line numbers to GitHub diff positions."""

from __future__ import annotations

import re
from dataclasses import dataclass, field

_DIFF_FILE_RE = re.compile(r"^diff --git a/.+ b/(.+)$")
_HUNK_HEADER_RE = re.compile(r"^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@")


@dataclass
class HunkLine:
    content: str
    kind: str  # "add", "del", "ctx"
    new_line: int | None = None  # line number in new file (None for deletions)


@dataclass
class Hunk:
    old_start: int
    old_count: int
    new_start: int
    new_count: int
    lines: list[HunkLine] = field(default_factory=list)


@dataclass
class FileDiff:
    path: str
    hunks: list[Hunk] = field(default_factory=list)


def parse_diff(diff_text: str) -> list[FileDiff]:
    """Parse a unified diff string into structured per-file diffs."""
    if not diff_text.strip():
        return []

    files: list[FileDiff] = []
    current_file: FileDiff | None = None
    current_hunk: Hunk | None = None
    new_line = 0

    for line in diff_text.split("\n"):
        # New file header
        file_match = _DIFF_FILE_RE.match(line)
        if file_match:
            current_file = FileDiff(path=file_match.group(1))
            files.append(current_file)
            current_hunk = None
            continue

        # Hunk header
        hunk_match = _HUNK_HEADER_RE.match(line)
        if hunk_match and current_file is not None:
            current_hunk = Hunk(
                old_start=int(hunk_match.group(1)),
                old_count=int(hunk_match.group(2) or "1"),
                new_start=int(hunk_match.group(3)),
                new_count=int(hunk_match.group(4) or "1"),
            )
            current_file.hunks.append(current_hunk)
            new_line = current_hunk.new_start
            continue

        if current_hunk is None:
            continue

        # Diff lines
        if line.startswith("+"):
            current_hunk.lines.append(HunkLine(content=line[1:], kind="add", new_line=new_line))
            new_line += 1
        elif line.startswith("-"):
            current_hunk.lines.append(HunkLine(content=line[1:], kind="del", new_line=None))
        else:
            # Context line (starts with space or is plain text)
            content = line[1:] if line.startswith(" ") else line
            current_hunk.lines.append(HunkLine(content=content, kind="ctx", new_line=new_line))
            new_line += 1

    return files


def get_diff_position(
    parsed_diff: list[FileDiff], file_path: str, line_number: int
) -> int | None:
    """Map a (file_path, line_number) to a GitHub diff position.

    The position is 1-based, counting from the first line of the file's diff
    (the first hunk header is position 1).

    Returns None if the file or line is not in the diff.
    """
    target_file = None
    for fd in parsed_diff:
        if fd.path == file_path:
            target_file = fd
            break

    if target_file is None:
        return None

    position = 0
    for hunk in target_file.hunks:
        position += 1  # hunk header counts as a position
        for hl in hunk.lines:
            position += 1
            if hl.new_line == line_number:
                return position

    return None
