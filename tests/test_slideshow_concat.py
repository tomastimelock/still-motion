# Filepath: still-motion/tests/test_slideshow_concat.py
# Condensed Description: Tests for Slideshow concatenation and render behaviour.
# Architecture Layer: tests
# Environment: test
# Script Hierarchy: test
# Dependencies: pytest, still_motion
# Exposes: test_slideshow_output_file_created, test_slideshow_duration_within_tolerance,
#          test_slideshow_add_returns_ken_burns, test_slideshow_parallel_workers_option
# Configuration: pytest.ini / pyproject.toml [tool.pytest.ini_options]
from __future__ import annotations

from pathlib import Path

import pytest

from still_motion.config import RenderConfig
from still_motion.ken_burns import KenBurns
from still_motion.slideshow import Slideshow
from tests._helpers import _probe_duration

pytestmark = pytest.mark.ffmpeg


def test_slideshow_output_file_created(
    fixture_image_small: Path,
    test_render_config,
    tmp_path: Path,
) -> None:
    """A 2-image slideshow renders without error and the output file exists."""
    out = tmp_path / "slideshow.mp4"
    show = Slideshow(width=320, height=240, fps=10)
    show.add(fixture_image_small, duration=2.0)
    show.add(fixture_image_small, duration=2.0)
    show.render(out, config=test_render_config)
    assert out.exists()
    assert out.stat().st_size > 0


def test_slideshow_duration_within_tolerance(
    fixture_image_small: Path,
    test_render_config,
    tmp_path: Path,
) -> None:
    """3 images x 2 s each - 2 x 0.5 s transition = 5.0 s; ffprobe within +-0.5 s."""
    out = tmp_path / "slideshow.mp4"
    show = Slideshow(width=320, height=240, fps=10)
    show.add(fixture_image_small, duration=2.0)
    show.add(fixture_image_small, duration=2.0)
    show.add(fixture_image_small, duration=2.0)
    show.render(out, transition_duration=0.5, config=test_render_config)
    duration = _probe_duration(out)
    assert duration == pytest.approx(5.0, abs=0.5)


def test_slideshow_add_returns_ken_burns(fixture_image_small: Path) -> None:
    """Slideshow.add() returns a KenBurns instance."""
    show = Slideshow(width=320, height=240, fps=10)
    result = show.add(fixture_image_small, duration=2.0)
    assert isinstance(result, KenBurns)


def test_slideshow_parallel_workers_option(
    fixture_image_small: Path,
    tmp_path: Path,
) -> None:
    """Slideshow renders correctly with parallel_workers=2 in RenderConfig."""
    out = tmp_path / "slideshow_parallel.mp4"
    config = RenderConfig(
        width=320,
        height=240,
        fps=10,
        crf=35,
        preset="ultrafast",
        verbose_ffmpeg=False,
        temp_scale_factor=2,
        parallel_workers=2,
    )
    show = Slideshow(width=320, height=240, fps=10)
    show.add(fixture_image_small, duration=2.0)
    show.add(fixture_image_small, duration=2.0)
    show.render(out, config=config)
    assert out.exists()
