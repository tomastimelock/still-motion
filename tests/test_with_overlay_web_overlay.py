# Filepath: still-motion/tests/test_with_overlay_web_overlay.py
# Condensed Description: Tests for KenBurns.with_overlay() using web_overlay objects.
# Architecture Layer: tests
# Environment: test
# Script Hierarchy: test
# Dependencies: pytest, still_motion, web_overlay
# Exposes: test_html_overlay_object_accepted, test_html_overlay_render_creates_output,
#          test_svg_overlay_object_accepted
# Configuration: pytest.ini / pyproject.toml [tool.pytest.ini_options]
from __future__ import annotations

from pathlib import Path

import pytest

pytestmark = [pytest.mark.overlay, pytest.mark.ffmpeg]


def test_html_overlay_object_accepted(
    fixture_image_small: Path,
    test_render_config,
) -> None:
    """HtmlOverlay object is accepted by with_overlay(); export_command() returns a list."""
    from web_overlay import HtmlOverlay  # type: ignore[import]

    from still_motion.ken_burns import KenBurns

    overlay = HtmlOverlay(html="<html><body></body></html>", duration=1.0)
    cmd = (
        KenBurns(fixture_image_small, 1.0)
        .with_overlay(overlay)
        .export_command(config=test_render_config)
    )
    assert isinstance(cmd, list)


def test_html_overlay_render_creates_output(
    fixture_image_small: Path,
    test_render_config,
    tmp_path: Path,
) -> None:
    """Rendering with an HtmlOverlay creates the output file."""
    from web_overlay import HtmlOverlay  # type: ignore[import]

    from still_motion.ken_burns import KenBurns

    out = tmp_path / "out.mp4"
    overlay = HtmlOverlay(html="<html><body></body></html>", duration=1.0)
    KenBurns(fixture_image_small, 1.0).with_overlay(overlay).render(out, config=test_render_config)
    assert out.exists()
    assert out.stat().st_size > 0


def test_svg_overlay_object_accepted(
    fixture_image_small: Path,
    test_render_config,
) -> None:
    """SvgOverlay object is accepted by with_overlay(); export_command() returns a list."""
    from web_overlay import SvgOverlay  # type: ignore[import]

    from still_motion.ken_burns import KenBurns

    overlay = SvgOverlay(
        svg='<svg xmlns="http://www.w3.org/2000/svg"><rect width="100" height="100"/></svg>',
        duration=1.0,
    )
    cmd = (
        KenBurns(fixture_image_small, 1.0)
        .with_overlay(overlay)
        .export_command(config=test_render_config)
    )
    assert isinstance(cmd, list)
