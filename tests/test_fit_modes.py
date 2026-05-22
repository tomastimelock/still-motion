# Filepath: still-motion/tests/test_fit_modes.py
# Condensed Description: Tests for cover/contain/fill fit modes in scale filter and renders.
# Architecture Layer: tests
# Environment: test
# Script Hierarchy: test
# Dependencies: pytest, still_motion
# Exposes: test_cover_scale_filter_contains_scale, test_contain_scale_filter_contains_scale,
#          test_fill_scale_filter_contains_scale, test_cover_render_succeeds,
#          test_contain_render_succeeds
# Configuration: pytest.ini / pyproject.toml [tool.pytest.ini_options]
from __future__ import annotations

from pathlib import Path

import pytest

from still_motion.config import RenderConfig
from still_motion.filter_graph import build_scale_filter
from still_motion.ken_burns import KenBurns


def test_cover_scale_filter_contains_scale() -> None:
    """build_scale_filter for 'cover' returns a string containing 'scale'."""
    config = RenderConfig(width=320, height=240, fps=10, temp_scale_factor=2)
    result = build_scale_filter(320, 240, config, "cover")
    assert "scale" in result


def test_contain_scale_filter_contains_scale() -> None:
    """build_scale_filter for 'contain' returns a string containing 'scale'."""
    config = RenderConfig(width=320, height=240, fps=10, temp_scale_factor=2)
    result = build_scale_filter(320, 240, config, "contain")
    assert "scale" in result


def test_fill_scale_filter_contains_scale() -> None:
    """build_scale_filter for 'fill' returns a string containing 'scale'."""
    config = RenderConfig(width=320, height=240, fps=10, temp_scale_factor=2)
    result = build_scale_filter(320, 240, config, "fill")
    assert "scale" in result


@pytest.mark.ffmpeg
def test_cover_render_succeeds(
    fixture_image_small: Path, test_render_config, tmp_path: Path
) -> None:
    """KenBurns with fit='cover' renders without error."""
    out = tmp_path / "out_cover.mp4"
    KenBurns(fixture_image_small, duration=1.0, fit="cover").render(out, config=test_render_config)
    assert out.exists()


@pytest.mark.ffmpeg
def test_contain_render_succeeds(
    fixture_image_small: Path, test_render_config, tmp_path: Path
) -> None:
    """KenBurns with fit='contain' renders without error."""
    out = tmp_path / "out_contain.mp4"
    KenBurns(fixture_image_small, duration=1.0, fit="contain").render(
        out, config=test_render_config
    )
    assert out.exists()
