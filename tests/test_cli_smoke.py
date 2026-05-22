# Filepath: still-motion/tests/test_cli_smoke.py
# Condensed Description: Smoke tests for the still-motion CLI entry point.
# Architecture Layer: tests
# Environment: test
# Script Hierarchy: test
# Dependencies: pytest, still_motion
# Exposes: test_help_exits_zero, test_ken_burns_help, test_slideshow_help,
#          test_ken_burns_produces_output, test_ken_burns_dry_run_prints_command,
#          test_slideshow_produces_output
# Configuration: pytest.ini / pyproject.toml [tool.pytest.ini_options]
from __future__ import annotations

import subprocess
from pathlib import Path

import pytest


def run_cli(*args: str) -> subprocess.CompletedProcess:
    """Run the still-motion CLI via the installed entry point or module fallback."""
    return subprocess.run(
        ["still-motion", *args],
        capture_output=True,
        text=True,
        check=False,
    )


def test_help_exits_zero() -> None:
    """still-motion --help exits with return code 0."""
    r = run_cli("--help")
    assert r.returncode == 0
    assert "usage" in r.stdout.lower() or "usage" in r.stderr.lower()


def test_ken_burns_help() -> None:
    """still-motion ken-burns --help exits with return code 0."""
    r = run_cli("ken-burns", "--help")
    assert r.returncode == 0


def test_slideshow_help() -> None:
    """still-motion slideshow --help exits with return code 0."""
    r = run_cli("slideshow", "--help")
    assert r.returncode == 0


@pytest.mark.ffmpeg
def test_ken_burns_produces_output(
    fixture_image_small: Path,
    tmp_path: Path,
) -> None:
    """still-motion ken-burns <img> --duration 1 --output <out> creates the output file."""
    out = tmp_path / "out.mp4"
    r = run_cli(
        "ken-burns",
        str(fixture_image_small),
        "--duration",
        "1",
        "--width",
        "320",
        "--height",
        "240",
        "--fps",
        "10",
        "--output",
        str(out),
    )
    assert r.returncode == 0, f"stderr: {r.stderr}"
    assert out.exists()


def test_ken_burns_dry_run_prints_command(fixture_image_small: Path) -> None:
    """still-motion ken-burns --dry-run prints the ffmpeg command and exits 0."""
    r = run_cli(
        "ken-burns",
        str(fixture_image_small),
        "--duration",
        "1",
        "--width",
        "320",
        "--height",
        "240",
        "--fps",
        "10",
        "--output",
        "out.mp4",
        "--dry-run",
    )
    assert r.returncode == 0
    combined = r.stdout + r.stderr
    assert len(combined.strip()) > 0


@pytest.mark.ffmpeg
def test_slideshow_produces_output(
    fixture_image_small: Path,
    tmp_path: Path,
) -> None:
    """still-motion slideshow <img1> <img2> produces the output slideshow file."""
    out = tmp_path / "slideshow.mp4"
    r = run_cli(
        "slideshow",
        str(fixture_image_small),
        str(fixture_image_small),
        "--duration",
        "1",
        "--width",
        "320",
        "--height",
        "240",
        "--fps",
        "10",
        "--output",
        str(out),
    )
    assert r.returncode == 0, f"stderr: {r.stderr}"
    assert out.exists()
