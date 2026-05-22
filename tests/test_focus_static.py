# Filepath: still-motion/tests/test_focus_static.py
# Condensed Description: Tests for static (non-panning) focus expressions and renders.
# Architecture Layer: tests
# Environment: test
# Script Hierarchy: test
# Dependencies: pytest, still_motion
# Exposes: test_static_focus_x_expr_no_pan_term, test_static_focus_y_expr_no_pan_term,
#          test_static_focus_render_does_not_error
# Configuration: pytest.ini / pyproject.toml [tool.pytest.ini_options]
from __future__ import annotations

from pathlib import Path

import pytest

from still_motion.filter_graph import x_expr, y_expr
from still_motion.ken_burns import KenBurns


def test_static_focus_x_expr_no_pan_term() -> None:
    """When focus == focus_end, x_expr is shorter than the panning version (no step term)."""
    static = x_expr(0.5, 0.5, 30, 320, "linear")
    panning = x_expr(0.2, 0.8, 30, 320, "linear")
    # Static expression should be simpler (shorter or equal; definitely no increment step)
    assert len(static) < len(panning)


def test_static_focus_y_expr_no_pan_term() -> None:
    """When focus == focus_end, y_expr is shorter than the panning version (no step term)."""
    static = y_expr(0.5, 0.5, 30, 240, "linear")
    panning = y_expr(0.2, 0.8, 30, 240, "linear")
    assert len(static) < len(panning)


@pytest.mark.ffmpeg
def test_static_focus_render_does_not_error(
    fixture_image_small: Path, test_render_config, tmp_path: Path
) -> None:
    """KenBurns with a static focus renders without error."""
    out = tmp_path / "out.mp4"
    KenBurns(
        fixture_image_small,
        duration=1.0,
        focus=(0.3, 0.4),
    ).render(out, config=test_render_config)
    assert out.exists()
