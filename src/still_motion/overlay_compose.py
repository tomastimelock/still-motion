# Filepath: still-motion/src/still_motion/overlay_compose.py
# Condensed Description: Composes PNG/SVG/web-overlay elements onto a Ken Burns clip.
# Architecture Layer: overlay_compose
# Environment: Local
# Script Hierarchy: internal
# Dependencies: Internal: config models exceptions / External: web-overlay>=0.1 (optional)
# Exposes: compose_overlay
# Configuration: none
from __future__ import annotations

import contextlib
import logging
import tempfile
from pathlib import Path
from typing import Any

from still_motion.config import RenderConfig
from still_motion.exceptions import StillMotionError
from still_motion.models import OverlayElement

logger = logging.getLogger(__name__)

# Optional import of web_overlay; available only when the [overlay] extra is installed.
_WEB_OVERLAY: Any = None
with contextlib.suppress(ImportError):
    import web_overlay as _WEB_OVERLAY  # type: ignore[import]


def _position_to_xy(
    position: tuple[int, int] | str,
    out_w: int,
    out_h: int,
) -> tuple[str, str]:
    """Convert a position argument to ffmpeg overlay x/y expression strings.

    For overlay filters the reference dimensions are ``W`` (main stream width)
    and ``H`` (main stream height); the overlay dimensions are ``w`` and ``h``.

    Args:
        position: A named position string or ``(x, y)`` pixel tuple.
        out_w: Output video width (unused for named positions; kept for API symmetry).
        out_h: Output video height.

    Returns:
        ``(x_expr, y_expr)`` tuple of ffmpeg overlay expression strings.
    """
    if isinstance(position, tuple):
        return str(position[0]), str(position[1])

    named: dict[str, tuple[str, str]] = {
        "center": ("(W-w)/2", "(H-h)/2"),
        "top": ("(W-w)/2", "10"),
        "bottom": ("(W-w)/2", "H-h-10"),
        "top-left": ("10", "10"),
        "top-right": ("W-w-10", "10"),
        "bottom-left": ("10", "H-h-10"),
        "bottom-right": ("W-w-10", "H-h-10"),
    }
    if position in named:
        return named[position]

    logger.warning(
        f"Unrecognised overlay position {position!r}; falling back to 'center'. "
        "Valid values: 'center', 'top', 'bottom', 'top-left', 'top-right', "
        "'bottom-left', 'bottom-right', or a (x, y) tuple."
    )
    return named["center"]


def _render_web_overlay_to_png_sequence(
    obj: Any,
    config: RenderConfig,
    clip_duration: float,
    tmp_dir: Path,
) -> Path:
    """Render a web-overlay object to a PNG sequence directory.

    Args:
        obj: An ``HtmlOverlay`` or ``SvgOverlay`` instance from the
            ``web_overlay`` package.
        config: Render configuration (fps, output dimensions).
        clip_duration: Clip duration in seconds (used to compute frame count).
        tmp_dir: Directory in which to write the PNG sequence.

    Returns:
        Path to the directory containing ``frame_%05d.png`` files.

    Raises:
        StillMotionError: If web-overlay render fails.
    """
    out_dir = tmp_dir / "web_overlay_frames"
    out_dir.mkdir(parents=True, exist_ok=True)
    try:
        # web_overlay.HtmlOverlay / SvgOverlay take fps/duration at construction;
        # render() only accepts output_dir and an optional web_overlay.RenderConfig.
        import web_overlay as _wo  # type: ignore[import]

        wo_config = _wo.RenderConfig(fps=config.fps, width=config.width, height=config.height)
        obj.render(output_dir=str(out_dir), config=wo_config)
    except Exception as exc:
        raise StillMotionError(
            f"web_overlay render failed: {exc}. "
            "Ensure web-overlay is correctly installed and the overlay source is valid."
        ) from exc
    return out_dir


def compose_overlay(
    element: OverlayElement,
    config: RenderConfig,
    clip_duration: float,
) -> tuple[list[str], str]:
    """Build the ffmpeg extra input arguments and overlay filter fragment.

    Handles four source types:

    - **Single PNG file**: Added as a static ``-loop 1 -i <path>`` input.
    - **Directory**: Treated as a ``frame_%05d.png`` PNG sequence; added with
      ``-framerate <fps> -i <dir>/frame_%05d.png``.
    - **SVG file**: Added directly as ``-i <path>``; ffmpeg's built-in SVG
      rasterizer handles it.
    - **HtmlOverlay / SvgOverlay object**: Rendered to a temporary PNG
      sequence by ``web_overlay`` then treated as the directory case.

    Args:
        element: The overlay element to compose.
        config: Render configuration.
        clip_duration: Duration of the Ken Burns clip in seconds.

    Returns:
        A ``(extra_inputs, overlay_filter_fragment)`` tuple where
        ``extra_inputs`` is a list of ffmpeg argument strings to prepend to
        the command and ``overlay_filter_fragment`` is an ``overlay=...``
        filter string.

    Raises:
        StillMotionError: If the source type cannot be handled.
        ImportError: If the source is a web-overlay object but ``web-overlay``
            is not installed.
    """
    source = element.source
    position = element.position
    at = element.at
    dur = element.duration if element.duration is not None else clip_duration - at

    x_str, y_str = _position_to_xy(position, config.width, config.height)

    # Build the time-enable expression
    enable_expr = f"between(t,{at},{at + dur})"
    overlay_filter = f"overlay=x={x_str}:y={y_str}:enable='{enable_expr}'"

    # Determine input type
    if _WEB_OVERLAY is not None and isinstance(
        source,
        (
            getattr(_WEB_OVERLAY, "HtmlOverlay", type(None)),
            getattr(_WEB_OVERLAY, "SvgOverlay", type(None)),
        ),
    ):
        # web-overlay object: render to temp PNG sequence
        tmp_dir = Path(tempfile.mkdtemp(prefix="still_motion_overlay_"))
        seq_dir = _render_web_overlay_to_png_sequence(source, config, clip_duration, tmp_dir)
        pattern = str(seq_dir / "frame_%05d.png")
        extra_inputs = ["-framerate", str(config.fps), "-i", pattern]
        logger.debug(f"Overlay: web-overlay PNG sequence at {pattern}")
        return extra_inputs, overlay_filter

    # Path-based sources
    if not isinstance(source, Path):
        try:
            source = Path(source)
        except TypeError as exc:
            if _WEB_OVERLAY is None:
                raise ImportError(
                    "The overlay source appears to be a web-overlay object but "
                    "the 'web-overlay' package is not installed. "
                    "Install it with: pip install still-motion[overlay]"
                ) from exc
            raise StillMotionError(
                f"Cannot handle overlay source of type {type(source).__name__!r}. "
                "Expected a Path, str, HtmlOverlay, or SvgOverlay."
            ) from exc

    if source.is_dir():
        # PNG sequence directory
        pattern = str(source / "frame_%05d.png")
        extra_inputs = ["-framerate", str(config.fps), "-i", pattern]
        logger.debug(f"Overlay: PNG sequence directory {source}")
        return extra_inputs, overlay_filter

    if source.suffix.lower() == ".svg":
        # SVG: use ffmpeg's built-in rasterizer
        extra_inputs = ["-i", str(source)]
        logger.debug(f"Overlay: SVG file {source}")
        return extra_inputs, overlay_filter

    if source.suffix.lower() == ".png":
        # Static PNG: loop for the full clip duration
        extra_inputs = ["-loop", "1", "-i", str(source)]
        logger.debug(f"Overlay: static PNG {source}")
        return extra_inputs, overlay_filter

    # Other image formats: treat as static image
    logger.debug(f"Overlay: static image (unknown format) {source}")
    extra_inputs = ["-loop", "1", "-i", str(source)]
    return extra_inputs, overlay_filter
