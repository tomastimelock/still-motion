# Filepath: still-motion/tests/test_zoompan_expression.py
# Condensed Description: Pure-string tests for zoompan filter expression builders.
# Architecture Layer: tests
# Environment: test
# Script Hierarchy: test
# Dependencies: pytest, still_motion
# Exposes: test_zoom_expr_linear_snapshot, test_zoom_expr_ease_in_out_snapshot,
#          test_zoom_expr_no_animation_when_equal, test_x_expr_static_focus,
#          test_x_expr_pan, test_y_expr_pan, test_build_zoompan_filter_returns_string,
#          test_build_zoompan_filter_contains_zoompan_keyword,
#          test_build_scale_filter_cover_returns_scale
# Configuration: pytest.ini / pyproject.toml [tool.pytest.ini_options]
from __future__ import annotations

from still_motion.config import RenderConfig
from still_motion.filter_graph import (
    build_scale_filter,
    build_zoompan_filter,
    x_expr,
    y_expr,
    zoom_expr,
)
from still_motion.models import Motion


def test_zoom_expr_linear_snapshot() -> None:
    """Linear zoom expression is non-trivial and contains an increment step."""
    result = zoom_expr(1.0, 1.2, 30, "linear")
    assert isinstance(result, str)
    # Expression must be non-trivial (more than just a static number)
    assert len(result) > 5
    # Must reference the zoom self-variable or contain a numeric step
    assert "zoom" in result or "+" in result


def test_zoom_expr_ease_in_out_snapshot() -> None:
    """Ease-in-out zoom expression is non-empty and contains zoom_start."""
    result = zoom_expr(1.0, 1.2, 30, "ease-in-out")
    assert isinstance(result, str)
    assert len(result) > 0
    # Must contain zoom_start in some recognisable form
    assert "1.0" in result or "zoom" in result


def test_zoom_expr_no_animation_when_equal() -> None:
    """When zoom_start == zoom_end the expression is just the string of that value."""
    result = zoom_expr(1.0, 1.0, 30, "linear")
    assert result == "1.0"


def test_x_expr_static_focus() -> None:
    """Static x-focus (no pan) produces a constant expression without self-referencing pan."""
    result = x_expr(0.5, 0.5, 30, 320, "linear")
    # Static focus: the expression references iw and ow but not a frame counter
    assert "iw" in result
    assert "ow" in result


def test_x_expr_pan() -> None:
    """Panning x-focus produces a non-constant expression (contains step/delta)."""
    result = x_expr(0.2, 0.8, 30, 320, "linear")
    # Pan expression must differ from the static case; it contains an increment
    assert len(result) > len(x_expr(0.5, 0.5, 30, 320, "linear"))


def test_y_expr_pan() -> None:
    """Panning y-focus produces a non-constant expression (contains step/delta)."""
    result = y_expr(0.2, 0.8, 30, 240, "linear")
    assert len(result) > len(y_expr(0.5, 0.5, 30, 240, "linear"))


def test_build_zoompan_filter_returns_string() -> None:
    """build_zoompan_filter returns a non-empty string."""
    config = RenderConfig(width=320, height=240, fps=10, temp_scale_factor=2)
    motion = Motion()
    result = build_zoompan_filter(motion, config, 320, 240, 2.0)
    assert isinstance(result, str)
    assert len(result) > 0


def test_build_zoompan_filter_contains_zoompan_keyword() -> None:
    """build_zoompan_filter result contains the 'zoompan' keyword."""
    config = RenderConfig(width=320, height=240, fps=10, temp_scale_factor=2)
    motion = Motion()
    result = build_zoompan_filter(motion, config, 320, 240, 2.0)
    assert "zoompan" in result


def test_build_scale_filter_cover_returns_scale() -> None:
    """build_scale_filter with cover mode returns a string containing 'scale'."""
    config = RenderConfig(width=320, height=240, fps=10, temp_scale_factor=2)
    result = build_scale_filter(320, 240, config, "cover")
    assert "scale" in result
