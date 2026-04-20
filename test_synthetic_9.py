"""Test that TemplateSyntaxError string representation uses the expected
format for the location line (no 'at' prefix before the location)."""

from jinja2 import TemplateSyntaxError


def test_syntax_error_str_location_format():
    """The string representation of a non-translated TemplateSyntaxError
    should show the location on a line indented with two spaces, directly
    followed by the location text (e.g. ``'  line 42'``), without any
    extra prefix word."""
    exc = TemplateSyntaxError("unexpected tag", 42)
    text = str(exc)
    lines = text.splitlines()
    # The second line must be the location, indented with exactly two
    # spaces and starting immediately with the location info.
    assert len(lines) >= 2
    assert lines[1] == "  line 42"


def test_syntax_error_str_with_filename_location_format():
    """When a filename is present the location line should read
    ``'  File "name", line N'`` with a two-space indent and no extra
    prefix word."""
    exc = TemplateSyntaxError("bad tag", 7, filename="index.html")
    text = str(exc)
    lines = text.splitlines()
    assert len(lines) >= 2
    assert lines[1] == '  File "index.html", line 7'
