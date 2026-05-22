# Filepath: still-motion/src/still_motion/title.py
# Condensed Description: Builds ffmpeg drawtext filter strings with animation envelopes.
# Architecture Layer: title
# Environment: Local
# Script Hierarchy: internal
# Dependencies: Internal: config exceptions / External: none
# Exposes: build_drawtext_filter
# Configuration: none
from __future__ import annotations

import logging

logger = logging.getLogger(__name__)


def _position_to_xy(
    position: tuple[int, int] | str,
    width: int,
    height: int,
) -> tuple[str, str]:
    """Convert a position argument to ffmpeg drawtext x/y expression strings.

    Args:
        position: A named position string or a ``(x, y)`` pixel tuple.
        width: Output video width (used for named positions; not always needed
            because drawtext uses ``w``/``h``/``tw``/``th`` variables).
        height: Output video height.

    Returns:
        A ``(x_expr, y_expr)`` tuple of ffmpeg expression strings.
    """
    if isinstance(position, tuple):
        return str(position[0]), str(position[1])

    named: dict[str, tuple[str, str]] = {
        "bottom": ("(w-tw)/2", "h-th-40"),
        "top": ("(w-tw)/2", "40"),
        "center": ("(w-tw)/2", "(h-th)/2"),
        "top-left": ("10", "10"),
        "top-right": ("w-tw-10", "10"),
        "bottom-left": ("10", "h-th-40"),
        "bottom-right": ("w-tw-10", "h-th-40"),
    }
    if position in named:
        return named[position]

    # Unrecognised string: fall back to center and warn
    logger.warning(
        f"Unrecognised title position {position!r}; falling back to 'center'. "
        "Valid values: 'bottom', 'top', 'center', 'top-left', 'top-right', "
        "'bottom-left', 'bottom-right', or a (x, y) tuple."
    )
    return named["center"]


def _escape_drawtext_text(text: str) -> str:
    """Escape special characters in a drawtext ``text=`` value.

    ffmpeg drawtext requires colons and single-quotes to be escaped.

    Args:
        text: Raw title text.

    Returns:
        Escaped text safe for embedding in a drawtext= filter string.
    """
    # Escape backslash first, then single-quote, then colon
    text = text.replace("\\", "\\\\")
    text = text.replace("'", "\\'")
    text = text.replace(":", "\\:")
    return text


def build_drawtext_filter(
    text: str,
    position: tuple[int, int] | str = "bottom",
    font: str | None = None,
    size: int = 80,
    color: str = "white",
    stroke_color: str | None = "black",
    stroke_width: int = 3,
    fade_in: float = 0.5,
    fade_out: float = 0.5,
    animate: str = "fade",
    duration: float = 5.0,
    fps: int = 30,
    width: int = 1920,
    height: int = 1080,
) -> str:
    """Build an ffmpeg ``drawtext=`` filter string with optional animation.

    Args:
        text: The title text to display.
        position: Named position or ``(x, y)`` pixel tuple.
        font: Path to a font file. If ``None``, ffmpeg uses its built-in font.
        size: Font size in points.
        color: Font fill colour (any ffmpeg colour string).
        stroke_color: Font border/stroke colour. ``None`` disables the stroke.
        stroke_width: Stroke border width in pixels.
        fade_in: Fade-in duration in seconds (used when ``animate="fade"``).
        fade_out: Fade-out duration in seconds.
        animate: Animation mode.  One of ``"none"``, ``"fade"``,
            ``"slide-up"``, ``"slide-down"``, ``"scale-in"``.
        duration: Clip duration in seconds; required for fade-out timing.
        fps: Output frames per second (not used in drawtext itself, retained
            for API symmetry).
        width: Output video width (passed to ``_position_to_xy``).
        height: Output video height.

    Returns:
        ffmpeg ``drawtext=`` filter string (without the leading ``drawtext=``
        prefix so callers can chain it with a comma).
    """
    escaped_text = _escape_drawtext_text(text)
    x_str, y_str = _position_to_xy(position, width, height)

    # Build alpha expression based on animation mode
    if animate == "fade":
        # Fade in over fade_in seconds, hold, fade out over fade_out seconds
        alpha_expr = (
            f"if(lt(t,{fade_in}),t/{fade_in},"
            f"if(gt(t,{duration}-{fade_out}),({duration}-t)/{fade_out},1))"
        )
    elif animate == "slide-up":
        # Slide up from below the frame; settle at target y after fade_in seconds
        # y starts at h (off-screen bottom) and moves to y_str
        slide_progress = f"if(lt(t,{fade_in}),t/{fade_in},1)"
        y_str = f"({y_str})+(h*(1-{slide_progress}))"
        alpha_expr = f"if(gt(t,{duration}-{fade_out}),({duration}-t)/{fade_out},1)"
    elif animate == "slide-down":
        # Slide down from above the frame; settle at target y after fade_in seconds
        slide_progress = f"if(lt(t,{fade_in}),t/{fade_in},1)"
        y_str = f"({y_str})-(({y_str}+th)*{slide_progress}-({y_str}+th))"
        # Simpler: start at -th (off-screen top), animate to y_str
        slide_progress2 = f"if(lt(t,{fade_in}),t/{fade_in},1)"
        y_str = f"({y_str})-(th*(1-{slide_progress2}))"
        alpha_expr = f"if(gt(t,{duration}-{fade_out}),({duration}-t)/{fade_out},1)"
    elif animate == "scale-in":
        # NOTE v0.1: drawtext does not natively support font-size animation.
        # A true scale-in would require multiple overlay passes. For v0.1 we
        # emit a static drawtext with the requested size and log a warning.
        logger.warning(
            "animate='scale-in' is not fully supported in v0.1 — "
            "drawtext does not support dynamic fontsize. "
            "A static title will be rendered instead."
        )
        alpha_expr = (
            f"if(lt(t,{fade_in}),t/{fade_in},"
            f"if(gt(t,{duration}-{fade_out}),({duration}-t)/{fade_out},1))"
        )
    else:
        # animate == "none" (or any unrecognised value)
        alpha_expr = None

    # Assemble filter parts
    parts = [f"text='{escaped_text}'"]

    if font:
        # Escape colons and backslashes in the font path
        escaped_font = font.replace("\\", "/").replace(":", "\\:")
        parts.append(f"fontfile='{escaped_font}'")

    parts.append(f"fontsize={size}")
    parts.append(f"fontcolor={color}")

    if stroke_color:
        parts.append(f"bordercolor={stroke_color}")
        parts.append(f"borderw={stroke_width}")

    parts.append(f"x={x_str}")
    parts.append(f"y={y_str}")

    if alpha_expr is not None:
        parts.append(f"alpha='{alpha_expr}'")

    parts.append("text_shaping=1")

    filter_str = "drawtext=" + ":".join(parts)
    logger.debug(f"Built drawtext filter: {filter_str[:120]}...")
    return filter_str
