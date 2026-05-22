# Filepath: still-motion/tests/test_title_unit.py
# Condensed Description: Direct unit tests for title.py — all animation modes and position helpers.
# Architecture Layer: tests
# Environment: test
# Script Hierarchy: test
# Dependencies: pytest, still_motion
# Exposes: test_escape_*, test_position_*, test_drawtext_*
# Configuration: pytest.ini / pyproject.toml [tool.pytest.ini_options]
from __future__ import annotations

import pytest

from still_motion.title import _escape_drawtext_text, _position_to_xy, build_drawtext_filter

# ---------------------------------------------------------------------------
# _escape_drawtext_text
# ---------------------------------------------------------------------------


def test_escape_colon() -> None:
    assert "\\:" in _escape_drawtext_text("time:10")


def test_escape_single_quote() -> None:
    assert "\\'" in _escape_drawtext_text("it's fine")


def test_escape_backslash() -> None:
    result = _escape_drawtext_text("C:\\path")
    assert "\\\\" in result


def test_escape_plain_text_unchanged() -> None:
    assert _escape_drawtext_text("hello world") == "hello world"


# ---------------------------------------------------------------------------
# _position_to_xy
# ---------------------------------------------------------------------------


def test_position_tuple() -> None:
    x, y = _position_to_xy((100, 200), 1920, 1080)
    assert x == "100" and y == "200"


@pytest.mark.parametrize(
    "name,expected_x_fragment,expected_y_fragment",
    [
        ("bottom", "(w-tw)/2", "h-th-40"),
        ("top", "(w-tw)/2", "40"),
        ("center", "(w-tw)/2", "(h-th)/2"),
        ("top-left", "10", "10"),
        ("top-right", "w-tw-10", "10"),
        ("bottom-left", "10", "h-th-40"),
        ("bottom-right", "w-tw-10", "h-th-40"),
    ],
)
def test_position_named(name: str, expected_x_fragment: str, expected_y_fragment: str) -> None:
    x, y = _position_to_xy(name, 1920, 1080)
    assert expected_x_fragment in x
    assert expected_y_fragment in y


def test_position_unknown_falls_back_to_center() -> None:
    x, y = _position_to_xy("not-a-real-position", 1920, 1080)
    assert x == "(w-tw)/2"
    assert "(h-th)/2" in y


# ---------------------------------------------------------------------------
# build_drawtext_filter — animation modes
# ---------------------------------------------------------------------------


def test_drawtext_fade_contains_alpha() -> None:
    result = build_drawtext_filter("Hello", animate="fade", duration=5.0)
    assert "alpha" in result
    assert "drawtext=" in result


def test_drawtext_slide_up_contains_alpha() -> None:
    result = build_drawtext_filter("Hello", animate="slide-up", duration=5.0)
    assert "alpha" in result
    assert "drawtext=" in result


def test_drawtext_slide_down_contains_alpha() -> None:
    result = build_drawtext_filter("Hello", animate="slide-down", duration=5.0)
    assert "alpha" in result
    assert "drawtext=" in result


def test_drawtext_scale_in_returns_valid_filter() -> None:
    result = build_drawtext_filter("Hello", animate="scale-in", duration=5.0)
    assert "drawtext=" in result
    assert "text=" in result


def test_drawtext_none_has_no_alpha() -> None:
    result = build_drawtext_filter("Hello", animate="none")
    assert "alpha" not in result


def test_drawtext_unknown_animate_has_no_alpha() -> None:
    result = build_drawtext_filter("Hello", animate="completely-unknown")
    assert "alpha" not in result


# ---------------------------------------------------------------------------
# build_drawtext_filter — options
# ---------------------------------------------------------------------------


def test_drawtext_with_font_path() -> None:
    result = build_drawtext_filter("Hello", font="/fonts/arial.ttf")
    assert "fontfile=" in result


def test_drawtext_no_stroke_omits_border() -> None:
    result = build_drawtext_filter("Hello", stroke_color=None)
    assert "bordercolor" not in result


def test_drawtext_with_stroke_includes_border() -> None:
    result = build_drawtext_filter("Hello", stroke_color="black", stroke_width=3)
    assert "bordercolor=black" in result
    assert "borderw=3" in result


def test_drawtext_tuple_position_in_filter() -> None:
    result = build_drawtext_filter("Hello", position=(100, 200))
    assert "x=100" in result
    assert "y=200" in result


def test_drawtext_custom_color_and_size() -> None:
    result = build_drawtext_filter("Hi", color="yellow", size=64)
    assert "fontcolor=yellow" in result
    assert "fontsize=64" in result


def test_drawtext_text_shaping_present() -> None:
    result = build_drawtext_filter("Test")
    assert "text_shaping=1" in result
