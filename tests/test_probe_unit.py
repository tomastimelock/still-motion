# Filepath: still-motion/tests/test_probe_unit.py
# Condensed Description: Direct unit tests for probe.py — Pillow and ffprobe paths.
# Architecture Layer: tests
# Environment: test
# Script Hierarchy: test
# Dependencies: pytest, still_motion, PIL
# Exposes: test_probe_with_pillow_*, test_probe_image_*, test_probe_with_ffprobe_*
# Configuration: pytest.ini / pyproject.toml [tool.pytest.ini_options]
from __future__ import annotations

from pathlib import Path

import pytest
from PIL import Image

from still_motion.exceptions import ProbeError
from still_motion.probe import _probe_with_ffprobe, _probe_with_pillow, probe_image


def test_probe_with_pillow_returns_correct_dimensions(tmp_path: Path) -> None:
    path = tmp_path / "img.png"
    Image.new("RGB", (320, 240)).save(str(path))
    assert _probe_with_pillow(path) == (320, 240)


def test_probe_with_pillow_portrait_image(tmp_path: Path) -> None:
    path = tmp_path / "portrait.png"
    Image.new("RGB", (480, 720)).save(str(path))
    assert _probe_with_pillow(path) == (480, 720)


def test_probe_with_pillow_invalid_file_raises_probe_error(tmp_path: Path) -> None:
    path = tmp_path / "junk.png"
    path.write_bytes(b"this is not an image at all")
    with pytest.raises(ProbeError, match="Pillow could not open"):
        _probe_with_pillow(path)


def test_probe_image_returns_correct_dimensions(tmp_path: Path) -> None:
    path = tmp_path / "img.jpg"
    Image.new("RGB", (640, 480)).save(str(path), "JPEG")
    w, h = probe_image(path)
    assert (w, h) == (640, 480)


def test_probe_image_rgba_png(tmp_path: Path) -> None:
    path = tmp_path / "rgba.png"
    Image.new("RGBA", (200, 150)).save(str(path))
    w, h = probe_image(path)
    assert (w, h) == (200, 150)


@pytest.mark.ffmpeg
def test_probe_with_ffprobe_returns_correct_dimensions(tmp_path: Path) -> None:
    path = tmp_path / "img.png"
    Image.new("RGB", (320, 240)).save(str(path))
    w, h = _probe_with_ffprobe(path)
    assert (w, h) == (320, 240)


@pytest.mark.ffmpeg
def test_probe_with_ffprobe_jpeg(tmp_path: Path) -> None:
    path = tmp_path / "img.jpg"
    Image.new("RGB", (800, 600)).save(str(path), "JPEG")
    w, h = _probe_with_ffprobe(path)
    assert (w, h) == (800, 600)


@pytest.mark.ffmpeg
def test_probe_with_ffprobe_invalid_file_raises(tmp_path: Path) -> None:
    path = tmp_path / "junk.dat"
    path.write_bytes(b"not an image file")
    with pytest.raises(ProbeError):
        _probe_with_ffprobe(path)
