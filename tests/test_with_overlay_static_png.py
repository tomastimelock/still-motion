# Filepath: still-motion/tests/test_with_overlay_static_png.py
# Condensed Description: Tests for KenBurns.with_overlay() with a static PNG file.
# Architecture Layer: tests
# Environment: test
# Script Hierarchy: test
# Dependencies: pytest, still_motion
# Exposes: test_static_png_overlay_adds_input_to_command,
#          test_static_png_overlay_adds_overlay_filter,
#          test_static_png_overlay_render_creates_output
# Configuration: pytest.ini / pyproject.toml [tool.pytest.ini_options]
from __future__ import annotations

from pathlib import Path

import pytest

from still_motion.ken_burns import KenBurns


def test_static_png_overlay_adds_input_to_command(
    fixture_image_small: Path,
    fixture_static_png_overlay: Path,
) -> None:
    """export_command() with a PNG overlay contains the overlay path as an input."""
    cmd = (
        KenBurns(fixture_image_small, 1.0).with_overlay(fixture_static_png_overlay).export_command()
    )
    assert str(fixture_static_png_overlay) in cmd


def test_static_png_overlay_adds_overlay_filter(
    fixture_image_small: Path,
    fixture_static_png_overlay: Path,
) -> None:
    """export_command() with a PNG overlay contains 'overlay' in the filter graph."""
    cmd = (
        KenBurns(fixture_image_small, 1.0).with_overlay(fixture_static_png_overlay).export_command()
    )
    cmd_str = " ".join(cmd)
    assert "overlay" in cmd_str


@pytest.mark.ffmpeg
def test_static_png_overlay_render_creates_output(
    fixture_image_small: Path,
    fixture_static_png_overlay: Path,
    test_render_config,
    tmp_path: Path,
) -> None:
    """Rendering with a static PNG overlay creates the output file without error."""
    out = tmp_path / "out.mp4"
    (
        KenBurns(fixture_image_small, 1.0)
        .with_overlay(fixture_static_png_overlay)
        .render(out, config=test_render_config)
    )
    assert out.exists()
    assert out.stat().st_size > 0
