# Filepath: still-motion/tests/test_with_title.py
# Condensed Description: Tests for KenBurns.with_title() — drawtext filter and render.
# Architecture Layer: tests
# Environment: test
# Script Hierarchy: test
# Dependencies: pytest, still_motion
# Exposes: test_with_title_adds_drawtext_to_command, test_with_title_render_creates_output,
#          test_title_position_bottom_in_command, test_title_fade_in_out_in_filter
# Configuration: pytest.ini / pyproject.toml [tool.pytest.ini_options]
from __future__ import annotations

from pathlib import Path

import pytest

from still_motion.ken_burns import KenBurns


def test_with_title_adds_drawtext_to_command(fixture_image_small: Path) -> None:
    """export_command() for a clip with a title contains 'drawtext'."""
    cmd = KenBurns(fixture_image_small, 2.0).with_title("Hello").export_command()
    cmd_str = " ".join(cmd)
    assert "drawtext" in cmd_str


def test_title_position_bottom_in_command(fixture_image_small: Path) -> None:
    """Default bottom position produces h-th or h- in the drawtext filter."""
    cmd = KenBurns(fixture_image_small, 2.0).with_title("Hello", position="bottom").export_command()
    cmd_str = " ".join(cmd)
    # bottom position uses "h-th-40" for y
    assert "h-th" in cmd_str or "h-" in cmd_str


def test_title_fade_in_out_in_filter(fixture_image_small: Path) -> None:
    """Fade animation produces 'alpha' in the drawtext filter expression."""
    cmd = KenBurns(fixture_image_small, 2.0).with_title("Hello", animate="fade").export_command()
    cmd_str = " ".join(cmd)
    assert "alpha" in cmd_str


@pytest.mark.ffmpeg
def test_with_title_render_creates_output(
    fixture_image_small: Path, test_render_config, tmp_path: Path
) -> None:
    """KenBurns with a title renders and creates the output file."""
    out = tmp_path / "out.mp4"
    KenBurns(fixture_image_small, 1.0).with_title("Test").render(out, config=test_render_config)
    assert out.exists()
    assert out.stat().st_size > 0
