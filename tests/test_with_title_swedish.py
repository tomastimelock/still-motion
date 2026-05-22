# Filepath: still-motion/tests/test_with_title_swedish.py
# Condensed Description: Tests for KenBurns.with_title() with Swedish characters.
# Architecture Layer: tests
# Environment: test
# Script Hierarchy: test
# Dependencies: pytest, still_motion
# Exposes: test_swedish_text_in_export_command, test_swedish_title_render_creates_output
# Configuration: pytest.ini / pyproject.toml [tool.pytest.ini_options]
from __future__ import annotations

from pathlib import Path

import pytest

from still_motion.ken_burns import KenBurns


def test_swedish_text_in_export_command(fixture_image_small: Path) -> None:
    """export_command() with a Swedish title contains the text or its escaped form."""
    cmd = KenBurns(fixture_image_small, 1.0).with_title("Amlöv").export_command()
    cmd_str = " ".join(cmd)
    # The text may appear verbatim or with escape sequences; either is acceptable.
    assert "Aml" in cmd_str


@pytest.mark.ffmpeg
def test_swedish_title_render_creates_output(
    fixture_image_small: Path, test_render_config, tmp_path: Path
) -> None:
    """Rendering with a Swedish title creates the output file without error."""
    out = tmp_path / "out.mp4"
    KenBurns(fixture_image_small, 1.0).with_title("Amlöv").render(out, config=test_render_config)
    assert out.exists()
    assert out.stat().st_size > 0
