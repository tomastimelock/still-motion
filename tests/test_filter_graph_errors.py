# Filepath: still-motion/tests/test_filter_graph_errors.py
# Condensed Description: Error-path and edge-case tests for filter_graph.py.
# Architecture Layer: tests
# Environment: test
# Script Hierarchy: test
# Dependencies: pytest, still_motion
# Exposes: test_zoom_expr_*, test_x_expr_*, test_y_expr_*, test_build_scale_filter_*,
#          test_build_zoompan_filter_*, test_ffmpeg_error_*, test_probe_error_*
# Configuration: pytest.ini / pyproject.toml [tool.pytest.ini_options]
from __future__ import annotations

import pytest

from still_motion.config import RenderConfig
from still_motion.exceptions import FfmpegError, ProbeError, StillMotionError, ZoompanError
from still_motion.filter_graph import (
    build_scale_filter,
    build_zoompan_filter,
    x_expr,
    y_expr,
    zoom_expr,
)
from still_motion.models import Motion

# ---------------------------------------------------------------------------
# zoom_expr edge cases
# ---------------------------------------------------------------------------


def test_zoom_expr_single_frame_returns_start() -> None:
    result = zoom_expr(1.2, 1.5, 1, "linear")
    assert result == "1.2"


def test_zoom_expr_invalid_easing_raises() -> None:
    with pytest.raises(ZoompanError, match="Unknown easing"):
        zoom_expr(1.0, 1.2, 30, "bad-easing")


def test_zoom_expr_nonunit_start_seeds_first_frame() -> None:
    result = zoom_expr(1.3, 1.6, 30, "linear")
    assert "if(eq(zoom" in result


# ---------------------------------------------------------------------------
# x_expr / y_expr error cases
# ---------------------------------------------------------------------------


def test_x_expr_invalid_easing_raises() -> None:
    with pytest.raises(ZoompanError, match="Unknown easing"):
        x_expr(0.5, 0.5, 30, 320, "invalid-easing")


def test_y_expr_invalid_easing_raises() -> None:
    with pytest.raises(ZoompanError, match="Unknown easing"):
        y_expr(0.5, 0.5, 30, 240, "invalid-easing")


# ---------------------------------------------------------------------------
# build_scale_filter
# ---------------------------------------------------------------------------


def test_build_scale_filter_unknown_fit_raises() -> None:
    config = RenderConfig(width=320, height=240, fps=10)
    with pytest.raises(ZoompanError, match="Unknown fit mode"):
        build_scale_filter(320, 240, config, "unknown-fit")


def test_build_scale_filter_contain_wider_source() -> None:
    config = RenderConfig(width=320, height=240, fps=10, temp_scale_factor=2)
    result = build_scale_filter(640, 240, config, "contain")
    assert "pad" in result


def test_build_scale_filter_contain_taller_source() -> None:
    config = RenderConfig(width=320, height=240, fps=10, temp_scale_factor=2)
    result = build_scale_filter(320, 640, config, "contain")
    assert "pad" in result


def test_build_scale_filter_cover_wider_source() -> None:
    config = RenderConfig(width=320, height=240, fps=10, temp_scale_factor=2)
    result = build_scale_filter(640, 240, config, "cover")
    assert "scale" in result


# ---------------------------------------------------------------------------
# build_zoompan_filter
# ---------------------------------------------------------------------------


def test_motion_zoom_start_zero_raises_validation_error() -> None:
    from pydantic import ValidationError

    with pytest.raises(ValidationError):
        Motion(zoom_start=0.0, zoom_end=1.2)


def test_motion_zoom_end_negative_raises_validation_error() -> None:
    from pydantic import ValidationError

    with pytest.raises(ValidationError):
        Motion(zoom_start=1.0, zoom_end=-0.5)


def test_build_zoompan_filter_with_pan() -> None:
    config = RenderConfig(width=320, height=240, fps=10, temp_scale_factor=2)
    motion = Motion(focus=(0.2, 0.3), focus_end=(0.8, 0.7))
    result = build_zoompan_filter(motion, config, 320, 240, 2.0)
    assert "zoompan" in result


# ---------------------------------------------------------------------------
# exceptions
# ---------------------------------------------------------------------------


def test_ffmpeg_error_stores_returncode_and_stderr() -> None:
    exc = FfmpegError("ffmpeg failed", returncode=1, stderr="some stderr output")
    assert exc.returncode == 1
    assert exc.stderr == "some stderr output"
    assert str(exc) == "ffmpeg failed"
    assert isinstance(exc, StillMotionError)


def test_ffmpeg_error_default_values() -> None:
    exc = FfmpegError("msg")
    assert exc.returncode is None
    assert exc.stderr == ""


def test_probe_error_is_still_motion_error() -> None:
    exc = ProbeError("probe failed")
    assert isinstance(exc, StillMotionError)


def test_zoompan_error_is_still_motion_error() -> None:
    exc = ZoompanError("bad zoom")
    assert isinstance(exc, StillMotionError)
