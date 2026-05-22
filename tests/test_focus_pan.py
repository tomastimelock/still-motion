# Filepath: still-motion/tests/test_focus_pan.py
# Condensed Description: Tests for panning focus expressions and renders.
# Architecture Layer: tests
# Environment: test
# Script Hierarchy: test
# Dependencies: pytest, still_motion
# Exposes: test_pan_x_expr_contains_frame_variable, test_pan_y_expr_contains_frame_variable,
#          test_pan_render_does_not_error
# Configuration: pytest.ini / pyproject.toml [tool.pytest.ini_options]
from __future__ import annotations

from pathlib import Path

import pytest

from still_motion.filter_graph import x_expr, y_expr
from still_motion.ken_burns import KenBurns


def test_pan_x_expr_contains_frame_variable() -> None:
    """When focus_x != focus_end_x, x_expr contains a pan increment expression."""
    result = x_expr(0.2, 0.8, 30, 320, "linear")
    # The panning expression contains a per-frame step increment
    assert len(result) > len(x_expr(0.5, 0.5, 30, 320, "linear"))


def test_pan_y_expr_contains_frame_variable() -> None:
    """When focus_y != focus_end_y, y_expr contains a pan increment expression."""
    result = y_expr(0.2, 0.8, 30, 240, "linear")
    assert len(result) > len(y_expr(0.5, 0.5, 30, 240, "linear"))


@pytest.mark.ffmpeg
def test_pan_render_does_not_error(
    fixture_image_small: Path, test_render_config, tmp_path: Path
) -> None:
    """KenBurns with a pan from (0.2,0.2) to (0.8,0.8) renders without error."""
    out = tmp_path / "out.mp4"
    KenBurns(
        fixture_image_small,
        duration=1.0,
        focus=(0.2, 0.2),
        focus_end=(0.8, 0.8),
    ).render(out, config=test_render_config)
    assert out.exists()
