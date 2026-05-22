# Filepath: still-motion/tests/test_dry_run.py
# Condensed Description: Tests for KenBurns.export_command() dry-run (no subprocess).
# Architecture Layer: tests
# Environment: test
# Script Hierarchy: test
# Dependencies: pytest, still_motion
# Exposes: test_export_command_returns_list, test_export_command_starts_with_ffmpeg,
#          test_export_command_contains_input_path, test_export_command_contains_output_codec,
#          test_dry_run_does_not_call_subprocess
# Configuration: pytest.ini / pyproject.toml [tool.pytest.ini_options]
from __future__ import annotations

from pathlib import Path

import pytest

from still_motion.ken_burns import KenBurns


def test_export_command_returns_list(fixture_image_small: Path) -> None:
    """export_command() returns a list."""
    cmd = KenBurns(fixture_image_small, 1.0).export_command()
    assert isinstance(cmd, list)


def test_export_command_starts_with_ffmpeg(fixture_image_small: Path) -> None:
    """First element of export_command() is the ffmpeg binary name."""
    cmd = KenBurns(fixture_image_small, 1.0).export_command()
    assert cmd[0] == "ffmpeg"


def test_export_command_contains_input_path(fixture_image_small: Path) -> None:
    """export_command() contains the source image path as a string element."""
    cmd = KenBurns(fixture_image_small, 1.0).export_command()
    assert str(fixture_image_small) in cmd


def test_export_command_contains_output_codec(fixture_image_small: Path) -> None:
    """export_command() contains '-c:v' or 'libx264' for codec specification."""
    cmd = KenBurns(fixture_image_small, 1.0).export_command()
    assert "-c:v" in cmd or "libx264" in cmd


def test_dry_run_does_not_call_subprocess(
    fixture_image_small: Path,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """export_command() does not create any output file (no subprocess is spawned)."""
    sentinel = tmp_path / "should_not_exist.mp4"
    # export_command uses os.devnull as default output, no real file is written.
    KenBurns(fixture_image_small, 1.0).export_command(output=sentinel)
    assert not sentinel.exists()
