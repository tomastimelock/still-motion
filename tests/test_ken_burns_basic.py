# Filepath: still-motion/tests/test_ken_burns_basic.py
# Condensed Description: Basic KenBurns render smoke tests (file creation, duration, codec).
# Architecture Layer: tests
# Environment: test
# Script Hierarchy: test
# Dependencies: pytest, still_motion, ffprobe
# Exposes: test_output_file_created, test_frame_count_is_correct,
#          test_duration_within_tolerance, test_output_is_video_stream,
#          test_render_returns_path
# Configuration: pytest.ini / pyproject.toml [tool.pytest.ini_options]
from __future__ import annotations

from pathlib import Path

import pytest

from still_motion.ken_burns import KenBurns
from tests._helpers import _ffprobe_streams, _probe_duration

pytestmark = pytest.mark.ffmpeg


def test_output_file_created(fixture_image_small: Path, test_render_config, tmp_path: Path) -> None:
    """Rendered file exists and is non-empty."""
    out = tmp_path / "out.mp4"
    KenBurns(fixture_image_small, duration=1.0).render(out, config=test_render_config)
    assert out.exists()
    assert out.stat().st_size > 0


def test_render_returns_path(fixture_image_small: Path, test_render_config, tmp_path: Path) -> None:
    """render() returns a Path pointing to the output file."""
    out = tmp_path / "out.mp4"
    result = KenBurns(fixture_image_small, duration=1.0).render(out, config=test_render_config)
    assert isinstance(result, Path)
    assert result.exists()


def test_duration_within_tolerance(
    fixture_image_small: Path, test_render_config, tmp_path: Path
) -> None:
    """ffprobe-reported duration is within 0.1 s of the requested 2 s."""
    out = tmp_path / "out.mp4"
    KenBurns(fixture_image_small, duration=2.0).render(out, config=test_render_config)
    duration = _probe_duration(out)
    assert duration == pytest.approx(2.0, abs=0.1)


def test_frame_count_is_correct(
    fixture_image_small: Path, test_render_config, tmp_path: Path
) -> None:
    """ffprobe nb_frames equals fps * duration within ±2 frames (2 s at 10 fps = 20 frames)."""
    out = tmp_path / "out.mp4"
    KenBurns(fixture_image_small, duration=2.0).render(out, config=test_render_config)
    streams = _ffprobe_streams(out)
    video_stream = next(s for s in streams if s.get("codec_type") == "video")
    nb_frames = int(video_stream.get("nb_frames", 0))
    expected = test_render_config.fps * 2  # 10 * 2 = 20
    assert abs(nb_frames - expected) <= 2


def test_output_is_video_stream(
    fixture_image_small: Path, test_render_config, tmp_path: Path
) -> None:
    """ffprobe reports a video codec_type in the output."""
    out = tmp_path / "out.mp4"
    KenBurns(fixture_image_small, duration=1.0).render(out, config=test_render_config)
    streams = _ffprobe_streams(out)
    codec_types = [s.get("codec_type") for s in streams]
    assert "video" in codec_types
