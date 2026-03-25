"""Tests for diff_parser tool."""

from app.tools.diff_parser import parse_diff, get_diff_position

SAMPLE_DIFF = """\
diff --git a/foo.py b/foo.py
--- a/foo.py
+++ b/foo.py
@@ -1,3 +1,4 @@
 line1
+added_line
 line2
 line3
"""


def test_parse_diff_basic():
    files = parse_diff(SAMPLE_DIFF)
    assert len(files) == 1
    assert files[0].path == "foo.py"
    assert len(files[0].hunks) == 1


def test_parse_diff_empty():
    assert parse_diff("") == []
    assert parse_diff("   ") == []


def test_get_diff_position_found():
    files = parse_diff(SAMPLE_DIFF)
    # added_line is on new line 2, should be position 2 (hunk header=1, first ctx=2, add=3)
    pos = get_diff_position(files, "foo.py", 2)
    assert pos is not None
    assert pos > 0


def test_get_diff_position_not_found():
    files = parse_diff(SAMPLE_DIFF)
    assert get_diff_position(files, "foo.py", 999) is None
    assert get_diff_position(files, "nonexistent.py", 1) is None
