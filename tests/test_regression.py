# Filepath: still-motion/tests/test_regression.py
# Condensed Description: Regression tests for known bugs referenced in the spec.
# Architecture Layer: tests
# Environment: test
# Script Hierarchy: test
# Dependencies: pytest, still_motion
# Exposes: test_pan_without_zoom_no_division_by_zero, test_very_short_duration_render_succeeds,
#          test_large_image_temp_scale_does_not_exceed_cap,
#          test_non_square_image_contain_filter
# Configuration: pytest.ini / pyproject.toml [tool.pytest.ini_options]
from __future__ import annotations

import re
from pathlib import Path

import pytest

from still_motion.config import RenderConfig
from still_motion.filter_graph import build_scale_filter, zoom_expr


# Regression: zoom_start == zoom_end must not raise (div-by-zero guard)
def test_pan_without_zoom_no_division_by_zero() -> None:
    """zoom_expr(1.0, 1.0, 30, 'linear') does not raise and returns '1.0'."""
    # Spec: "zoom_start == zoom_end, result is just the string representation of that value"
    result = zoom_expr(1.0, 1.0, 30, "linear")
    assert result == "1.0"


# Regression: very short (0.5 s) KenBurns clip must not fail
@pytest.mark.ffmpeg
def test_very_short_duration_render_succeeds(
    fixture_image_small: Path,
    test_render_config,
    tmp_path: Path,
) -> None:
    """KenBurns with duration=0.5 renders without error."""
    from still_motion.ken_burns import KenBurns

    out = tmp_path / "short.mp4"
    KenBurns(fixture_image_small, duration=0.5).render(out, config=test_render_config)
    assert out.exists()


# Regression: working resolution must be capped at 16384 px on the long edge
def test_large_image_temp_scale_does_not_exceed_cap() -> None:
    """build_scale_filter for a 5000x3000 image with scale_factor=4 stays within 16384 px."""
    # 5000*4 = 20000 px long edge — must be capped to 16384
    config = RenderConfig(width=5000, height=3000, temp_scale_factor=4)
    result = build_scale_filter(5000, 3000, config, "cover")
    # Extract all integers from the scale filter string and verify none exceed 16384
    numbers = [int(n) for n in re.findall(r"\d+", result) if int(n) > 1]
    assert all(n <= 16384 for n in numbers), f"scale filter contains a value > 16384: {result!r}"


# Regression: non-square contain filter must not raise
def test_non_square_image_contain_filter() -> None:
    """build_scale_filter for a 720x1280 portrait with contain mode returns a filter string."""
    config = RenderConfig(width=320, height=240, temp_scale_factor=2)
    result = build_scale_filter(720, 1280, config, "contain")
    assert isinstance(result, str)
    assert len(result) > 0
