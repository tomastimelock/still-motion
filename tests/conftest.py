# Filepath: still-motion/tests/conftest.py
# Condensed Description: Shared pytest fixtures and hooks for still-motion tests.
# Architecture Layer: tests
# Environment: test
# Script Hierarchy: test
# Dependencies: pytest, still_motion, pillow
# Exposes: tmp_output_dir, fixture_image_1080p, fixture_image_small, fixture_image_portrait,
#          fixture_static_png_overlay, test_render_config, skip_without_ffmpeg,
#          skip_without_web_overlay
# Configuration: pytest.ini / pyproject.toml [tool.pytest.ini_options]
from __future__ import annotations

import shutil
from pathlib import Path

import pytest

from still_motion.config import RenderConfig

# ---------------------------------------------------------------------------
# Marks
# ---------------------------------------------------------------------------


def pytest_configure(config: pytest.Config) -> None:
    config.addinivalue_line("markers", "ffmpeg: tests that require ffmpeg on PATH")
    config.addinivalue_line("markers", "overlay: tests that require web-overlay installed")


def pytest_collection_modifyitems(
    items: list[pytest.Item],
    config: pytest.Config,
) -> None:
    """Auto-skip ffmpeg-marked tests when ffmpeg not on PATH; same for overlay."""
    ffmpeg_missing = shutil.which("ffmpeg") is None

    web_overlay_missing = False
    try:
        import web_overlay  # noqa: F401
    except ImportError:
        web_overlay_missing = True

    for item in items:
        if ffmpeg_missing and item.get_closest_marker("ffmpeg"):
            item.add_marker(
                pytest.mark.skip(reason="ffmpeg not found on PATH"),
                append=False,
            )
        if web_overlay_missing and item.get_closest_marker("overlay"):
            item.add_marker(
                pytest.mark.skip(reason="web-overlay package not installed"),
                append=False,
            )


# ---------------------------------------------------------------------------
# Directory fixtures
# ---------------------------------------------------------------------------


@pytest.fixture
def tmp_output_dir(tmp_path: Path) -> Path:
    """Return a tmp_path sub-directory 'output' (already created)."""
    out = tmp_path / "output"
    out.mkdir()
    return out


# ---------------------------------------------------------------------------
# Image fixtures (Pillow-based, no ffmpeg required)
# ---------------------------------------------------------------------------


@pytest.fixture
def fixture_image_1080p(tmp_path: Path) -> Path:
    """Create a 1920x1080 solid-colour JPEG; return its Path."""
    from PIL import Image

    path = tmp_path / "image_1080p.jpg"
    img = Image.new("RGB", (1920, 1080), color=(180, 100, 60))
    img.save(str(path), "JPEG")
    return path


@pytest.fixture
def fixture_image_small(tmp_path: Path) -> Path:
    """Create a 320x240 solid-colour PNG; return its Path."""
    from PIL import Image

    path = tmp_path / "image_small.png"
    img = Image.new("RGB", (320, 240), color=(60, 120, 200))
    img.save(str(path), "PNG")
    return path


@pytest.fixture
def fixture_image_portrait(tmp_path: Path) -> Path:
    """Create a 720x1280 portrait PNG; return its Path."""
    from PIL import Image

    path = tmp_path / "image_portrait.png"
    img = Image.new("RGB", (720, 1280), color=(200, 60, 120))
    img.save(str(path), "PNG")
    return path


@pytest.fixture
def fixture_static_png_overlay(tmp_path: Path) -> Path:
    """Create a 320x240 RGBA PNG with transparency; return its Path."""
    from PIL import Image

    path = tmp_path / "overlay.png"
    img = Image.new("RGBA", (320, 240), color=(255, 255, 0, 128))
    img.save(str(path), "PNG")
    return path


# ---------------------------------------------------------------------------
# Render config for fast tests
# ---------------------------------------------------------------------------


@pytest.fixture
def test_render_config() -> RenderConfig:
    """Return a RenderConfig tuned for speed in tests."""
    return RenderConfig(
        width=320,
        height=240,
        fps=10,
        crf=35,
        preset="ultrafast",
        verbose_ffmpeg=False,
        temp_scale_factor=2,
    )


# ---------------------------------------------------------------------------
# Skip fixtures
# ---------------------------------------------------------------------------


@pytest.fixture
def skip_without_ffmpeg() -> None:
    """Skip the test if ffmpeg is not on PATH."""
    if shutil.which("ffmpeg") is None:
        pytest.skip("ffmpeg not found on PATH")


@pytest.fixture
def skip_without_web_overlay() -> None:
    """Skip the test if web_overlay cannot be imported."""
    try:
        import web_overlay  # noqa: F401
    except ImportError:
        pytest.skip("web-overlay package not installed")


# ---------------------------------------------------------------------------
# ffprobe helpers re-exported from _helpers for backwards-compat in fixtures
# ---------------------------------------------------------------------------
from tests._helpers import _ffprobe_streams, _probe_duration  # noqa: F401, E402
