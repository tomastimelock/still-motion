# Filepath: still-motion/tests/test_chain_api.py
# Condensed Description: Tests for KenBurns fluent chain API return types and behaviour.
# Architecture Layer: tests
# Environment: test
# Script Hierarchy: test
# Dependencies: pytest, still_motion
# Exposes: test_with_title_returns_self, test_with_overlay_returns_self,
#          test_chain_returns_path, test_chain_multiple_overlays
# Configuration: pytest.ini / pyproject.toml [tool.pytest.ini_options]
from __future__ import annotations

from pathlib import Path

import pytest

from still_motion.ken_burns import KenBurns


def test_with_title_returns_self(fixture_image_small: Path) -> None:
    """with_title() returns the same KenBurns instance (chainable)."""
    kb = KenBurns(fixture_image_small, 1.0)
    result = kb.with_title("X")
    assert result is kb


def test_with_overlay_returns_self(
    fixture_image_small: Path,
    fixture_static_png_overlay: Path,
) -> None:
    """with_overlay() returns the same KenBurns instance (chainable)."""
    kb = KenBurns(fixture_image_small, 1.0)
    result = kb.with_overlay(fixture_static_png_overlay)
    assert result is kb


@pytest.mark.ffmpeg
def test_chain_returns_path(
    fixture_image_small: Path,
    fixture_static_png_overlay: Path,
    test_render_config,
    tmp_path: Path,
) -> None:
    """Full chain .with_title().with_overlay().render() returns a Path."""
    out = tmp_path / "out.mp4"
    result = (
        KenBurns(fixture_image_small, 1.0)
        .with_title("T")
        .with_overlay(fixture_static_png_overlay)
        .render(out, config=test_render_config)
    )
    assert isinstance(result, Path)
    assert result.exists()


@pytest.mark.ffmpeg
def test_chain_multiple_overlays(
    fixture_image_small: Path,
    fixture_static_png_overlay: Path,
    test_render_config,
    tmp_path: Path,
) -> None:
    """Two .with_overlay() calls render without error."""
    out = tmp_path / "out.mp4"
    (
        KenBurns(fixture_image_small, 1.0)
        .with_overlay(fixture_static_png_overlay)
        .with_overlay(fixture_static_png_overlay)
        .render(out, config=test_render_config)
    )
    assert out.exists()
