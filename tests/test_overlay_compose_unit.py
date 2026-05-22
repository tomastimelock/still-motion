# Filepath: still-motion/tests/test_overlay_compose_unit.py
# Condensed Description: Unit tests for overlay_compose.py — path-based sources and position helpers.
# Architecture Layer: tests
# Environment: test
# Script Hierarchy: test
# Dependencies: pytest, still_motion
# Exposes: test_position_*, test_compose_overlay_*
# Configuration: pytest.ini / pyproject.toml [tool.pytest.ini_options]
from __future__ import annotations

from pathlib import Path

import pytest
from PIL import Image

from still_motion.config import RenderConfig
from still_motion.models import OverlayElement
from still_motion.overlay_compose import _position_to_xy, compose_overlay


@pytest.fixture
def fast_config() -> RenderConfig:
    return RenderConfig(width=320, height=240, fps=10)


# ---------------------------------------------------------------------------
# _position_to_xy
# ---------------------------------------------------------------------------


def test_position_tuple() -> None:
    x, y = _position_to_xy((50, 80), 320, 240)
    assert x == "50" and y == "80"


@pytest.mark.parametrize(
    "name,x_frag,y_frag",
    [
        ("center", "(W-w)/2", "(H-h)/2"),
        ("top", "(W-w)/2", "10"),
        ("bottom", "(W-w)/2", "H-h-10"),
        ("top-left", "10", "10"),
        ("top-right", "W-w-10", "10"),
        ("bottom-left", "10", "H-h-10"),
        ("bottom-right", "W-w-10", "H-h-10"),
    ],
)
def test_position_named(name: str, x_frag: str, y_frag: str) -> None:
    x, y = _position_to_xy(name, 320, 240)
    assert x_frag in x
    assert y_frag in y


def test_position_unknown_falls_back_to_center() -> None:
    x, y = _position_to_xy("nowhere", 320, 240)
    assert x == "(W-w)/2"
    assert y == "(H-h)/2"


# ---------------------------------------------------------------------------
# compose_overlay — static PNG source
# ---------------------------------------------------------------------------


def test_compose_overlay_static_png(tmp_path: Path, fast_config: RenderConfig) -> None:
    png = tmp_path / "overlay.png"
    Image.new("RGBA", (320, 240), (255, 0, 0, 128)).save(str(png))
    element = OverlayElement(source=png, position="center")
    extra_inputs, filter_frag = compose_overlay(element, fast_config, clip_duration=3.0)
    assert "-loop" in extra_inputs
    assert str(png) in extra_inputs
    assert "overlay=" in filter_frag
    assert "enable=" in filter_frag


def test_compose_overlay_png_with_at_and_duration(
    tmp_path: Path, fast_config: RenderConfig
) -> None:
    png = tmp_path / "o.png"
    Image.new("RGBA", (100, 100)).save(str(png))
    element = OverlayElement(source=png, position=(10, 20), at=1.0, duration=2.0)
    _extra_inputs, filter_frag = compose_overlay(element, fast_config, clip_duration=5.0)
    assert "between(t,1.0,3.0)" in filter_frag
    assert "x=10" in filter_frag
    assert "y=20" in filter_frag


# ---------------------------------------------------------------------------
# compose_overlay — SVG source
# ---------------------------------------------------------------------------


def test_compose_overlay_svg_file(tmp_path: Path, fast_config: RenderConfig) -> None:
    svg = tmp_path / "test.svg"
    svg.write_text(
        '<svg xmlns="http://www.w3.org/2000/svg" width="320" height="240">'
        '<rect x="0" y="0" width="320" height="240" fill="red"/>'
        "</svg>",
        encoding="utf-8",
    )
    element = OverlayElement(source=svg, position="top-left")
    extra_inputs, filter_frag = compose_overlay(element, fast_config, clip_duration=3.0)
    assert str(svg) in extra_inputs
    assert "-loop" not in extra_inputs  # SVG: no loop flag
    assert "overlay=" in filter_frag


# ---------------------------------------------------------------------------
# compose_overlay — PNG sequence directory
# ---------------------------------------------------------------------------


def test_compose_overlay_directory_source(tmp_path: Path, fast_config: RenderConfig) -> None:
    seq_dir = tmp_path / "frames"
    seq_dir.mkdir()
    for i in range(3):
        Image.new("RGBA", (320, 240)).save(str(seq_dir / f"frame_{i:05d}.png"))
    element = OverlayElement(source=seq_dir, position="bottom-right")
    extra_inputs, filter_frag = compose_overlay(element, fast_config, clip_duration=3.0)
    assert "-framerate" in extra_inputs
    assert "frame_%05d.png" in " ".join(extra_inputs)
    assert "overlay=" in filter_frag


# ---------------------------------------------------------------------------
# compose_overlay — string path (non-Path input)
# ---------------------------------------------------------------------------


def test_compose_overlay_string_path_converted(tmp_path: Path, fast_config: RenderConfig) -> None:
    png = tmp_path / "img.png"
    Image.new("RGBA", (320, 240)).save(str(png))
    element = OverlayElement(source=str(png), position="center")
    _extra_inputs, filter_frag = compose_overlay(element, fast_config, clip_duration=3.0)
    assert "overlay=" in filter_frag


# ---------------------------------------------------------------------------
# compose_overlay — unknown image format (fallback to static)
# ---------------------------------------------------------------------------


def test_compose_overlay_unknown_format(tmp_path: Path, fast_config: RenderConfig) -> None:
    img = tmp_path / "photo.jpg"
    Image.new("RGB", (320, 240)).save(str(img), "JPEG")
    element = OverlayElement(source=img, position="center")
    extra_inputs, filter_frag = compose_overlay(element, fast_config, clip_duration=3.0)
    assert "-loop" in extra_inputs
    assert "overlay=" in filter_frag
