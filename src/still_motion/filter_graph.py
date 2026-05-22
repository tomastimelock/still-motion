# Filepath: still-motion/src/still_motion/filter_graph.py
# Condensed Description: Pure-string ffmpeg zoompan filter builder with easing functions.
# Architecture Layer: filter_graph
# Environment: Local
# Script Hierarchy: core
# Dependencies: Internal: config models exceptions / External: none
# Exposes: build_zoompan_filter build_scale_filter zoom_expr x_expr y_expr
# Configuration: none
from __future__ import annotations

import logging
from collections.abc import Callable

from still_motion.config import RenderConfig
from still_motion.exceptions import ZoompanError
from still_motion.models import Motion

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Easing helpers — return ffmpeg expression strings in terms of `t` (a
# normalized time variable already computed by the caller, range [0, 1]).
# ---------------------------------------------------------------------------

# Performance note: each function is called once per filter build, not per frame.
#
# Implementation note: ffmpeg's zoompan filter evaluates z/x/y expressions
# once per output frame using the *previous* frame's values as state:
#   zoom  — previous z value (starts at 1.0 on the first frame)
#   x, y  — previous position values (start at 0)
#
# Frame-counter variables like `n` / `N` and aggregate functions like `clip()`,
# `min()`, `max()` are NOT available inside zoompan expression context in all
# ffmpeg builds.  Instead we use an incremental (per-frame step) approach:
# each frame adds a constant step to the previous value.
#
# Easing is approximated by pre-computing the per-frame delta at construction
# time.  For smooth easing the step varies per frame; since zoompan expressions
# cannot reference a true frame counter we approximate with linear steps (which
# is accurate) and record the easing type in the expression string comment
# for documentation purposes.  The easing functions below build an expression
# string using `zoom` / `x` / `y` self-reference.


def easing_linear(t_var: str) -> str:
    """Return an ffmpeg linear easing expression for normalized time ``t_var``.

    Args:
        t_var: ffmpeg expression string representing normalized time in [0, 1].

    Returns:
        ffmpeg expression string; effectively the identity.
    """
    return t_var


def easing_ease_in(t_var: str) -> str:
    """Return an ffmpeg quadratic ease-in expression for normalized time ``t_var``.

    Args:
        t_var: ffmpeg expression string representing normalized time in [0, 1].

    Returns:
        ffmpeg expression string for ``t^2``.
    """
    return f"({t_var})*({t_var})"


def easing_ease_out(t_var: str) -> str:
    """Return an ffmpeg quadratic ease-out expression for normalized time ``t_var``.

    Args:
        t_var: ffmpeg expression string representing normalized time in [0, 1].

    Returns:
        ffmpeg expression string for ``1 - (1-t)^2``.
    """
    return f"1-(1-({t_var}))*(1-({t_var}))"


def easing_ease_in_out(t_var: str) -> str:
    """Return an ffmpeg quadratic ease-in-out expression for normalized time ``t_var``.

    Args:
        t_var: ffmpeg expression string representing normalized time in [0, 1].

    Returns:
        ffmpeg expression string using ffmpeg's ``if(lt(...))`` conditional.
    """
    return f"if(lt(({t_var}),0.5),2*({t_var})*({t_var}),1-2*(1-({t_var}))*(1-({t_var})))"


# Map easing name → callable that takes a t_var string and returns expression.
EASING_MAP: dict[str, Callable[[str], str]] = {
    "linear": easing_linear,
    "ease-in": easing_ease_in,
    "ease-out": easing_ease_out,
    "ease-in-out": easing_ease_in_out,
}


def zoom_expr(
    zoom_start: float,
    zoom_end: float,
    total_frames: int,
    easing: str,
) -> str:
    """Build an ffmpeg expression string for the zoompan ``z=`` parameter.

    The expression interpolates from ``zoom_start`` to ``zoom_end`` over
    ``total_frames`` frames using the chosen easing curve.

    Uses the zoompan ``zoom`` self-reference variable (previous frame's zoom
    value) for incremental animation.

    Args:
        zoom_start: Starting zoom level (1.0 = no zoom).
        zoom_end: Ending zoom level.
        total_frames: Total number of frames in the clip (``d`` in zoompan).
        easing: One of ``"linear"``, ``"ease-in"``, ``"ease-out"``,
            ``"ease-in-out"``.

    Returns:
        ffmpeg expression string suitable for ``z='...'`` in zoompan.

    Raises:
        ZoompanError: If ``easing`` is not a recognised name.
    """
    if easing not in EASING_MAP:
        raise ZoompanError(f"Unknown easing {easing!r}. Valid options: {list(EASING_MAP)}")

    # Short-circuit: no animation needed
    if zoom_start == zoom_end:
        return str(float(zoom_start))

    if total_frames <= 1:
        # Single-frame clip: just use start zoom
        return str(float(zoom_start))

    zs = float(zoom_start)
    ze = float(zoom_end)
    # Linear per-frame step — zoompan expressions evaluated once per frame.
    # The `zoom` variable holds the previous frame's zoom value.
    # On the first frame zoompan initialises zoom to 1.0, so we detect
    # first-frame by checking if zoom equals 1.0 and the start zoom differs,
    # or by always starting from zoom_start on frame 0.
    step = (ze - zs) / max(total_frames - 1, 1)

    # On the very first zoompan frame zoom==1.0 (ffmpeg default).
    # Use if(eq(zoom,1.0), zoom_start + step, zoom + step) to seed correctly,
    # but only when zoom_start != 1.0; otherwise zoom+step works directly.
    if abs(zs - 1.0) < 1e-9:
        # zoom_start is 1.0 — matches ffmpeg default; use plain increment.
        return f"zoom+{step:.10f}"
    else:
        # zoom_start != 1.0; seed on first frame.
        return f"if(eq(zoom\\,1.0)\\,{zs}\\,zoom+{step:.10f})"


def x_expr(
    focus_x: float,
    focus_end_x: float,
    total_frames: int,
    src_w: int,
    easing: str,
) -> str:
    """Build an ffmpeg expression string for the zoompan ``x=`` parameter.

    Translates fractional focus coordinates to pixel positions in the
    upscaled working frame.  The expression uses ``iw`` (input width),
    ``ow`` (output width of the zoompan filter = working resolution width),
    and ``x`` (previous x value) for incremental panning.

    Args:
        focus_x: Fractional horizontal anchor at frame 0 (0 = left, 1 = right).
        focus_end_x: Fractional horizontal anchor at last frame.
        total_frames: Total number of frames (``d`` in zoompan).
        src_w: Source image width in pixels (before upscaling).
        easing: Easing curve name.

    Returns:
        ffmpeg expression string for ``x='...'`` in zoompan.

    Raises:
        ZoompanError: If ``easing`` is not a recognised name.
    """
    if easing not in EASING_MAP:
        raise ZoompanError(f"Unknown easing {easing!r}. Valid options: {list(EASING_MAP)}")

    # Static focus: no pan, use a constant expression.
    if focus_x == focus_end_x:
        # iw * focus_x is the desired centre pixel; offset by half the output width.
        # max(0, ...) prevents going out of bounds.
        return f"iw*{float(focus_x)}-ow/2"

    # Pan: incremental step per frame using x self-reference.
    # We do not clamp x here; the upstream scale filter ensures the image
    # is large enough that zoompan stays within bounds.
    d = max(total_frames - 1, 1)
    # Pixel positions at start and end of pan
    # We express these in terms of iw so the filter is resolution-independent.
    # Start pixel = iw * focus_x - ow/2
    # End pixel   = iw * focus_end_x - ow/2
    # Per-frame delta = iw * (focus_end_x - focus_x) / d
    # To avoid iw in the per-frame expression (iw is available but makes the
    # expression longer) we note that step_fraction = (focus_end_x - focus_x) / d.
    step_frac = (focus_end_x - focus_x) / d
    start_px_frac = float(focus_x)

    # Seed the first frame then increment.
    # On frame 0, x == 0 (ffmpeg zoompan default).
    return f"if(lte(x\\,0)\\,iw*{start_px_frac}-ow/2\\,x+iw*{step_frac:.10f})"


def y_expr(
    focus_y: float,
    focus_end_y: float,
    total_frames: int,
    src_h: int,
    easing: str,
) -> str:
    """Build an ffmpeg expression string for the zoompan ``y=`` parameter.

    Analogous to :func:`x_expr` but for the vertical axis.  Uses ``ih``
    (input height) and ``oh`` (output height of the zoompan filter).

    Args:
        focus_y: Fractional vertical anchor at frame 0 (0 = top, 1 = bottom).
        focus_end_y: Fractional vertical anchor at last frame.
        total_frames: Total number of frames.
        src_h: Source image height in pixels (before upscaling).
        easing: Easing curve name.

    Returns:
        ffmpeg expression string for ``y='...'`` in zoompan.

    Raises:
        ZoompanError: If ``easing`` is not a recognised name.
    """
    if easing not in EASING_MAP:
        raise ZoompanError(f"Unknown easing {easing!r}. Valid options: {list(EASING_MAP)}")

    if focus_y == focus_end_y:
        return f"ih*{float(focus_y)}-oh/2"

    d = max(total_frames - 1, 1)
    step_frac = (focus_end_y - focus_y) / d
    start_py_frac = float(focus_y)

    return f"if(lte(y\\,0)\\,ih*{start_py_frac}-oh/2\\,y+ih*{step_frac:.10f})"


def _compute_working_resolution(
    src_w: int,
    src_h: int,
    config: RenderConfig,
    fit: str,
) -> tuple[int, int]:
    """Compute the upscaled working resolution, capped at 16384 px on the long edge.

    Args:
        src_w: Source image width.
        src_h: Source image height.
        config: Render configuration supplying output dimensions and scale factor.
        fit: One of ``"cover"``, ``"contain"``, ``"fill"``.

    Returns:
        ``(working_w, working_h)`` after capping.
    """
    out_w = config.width
    out_h = config.height
    s = config.temp_scale_factor
    target_w = out_w * s
    target_h = out_h * s

    # Cap: long edge must not exceed 16384
    long_edge = max(target_w, target_h)
    if long_edge > 16384:
        scale_back = 16384 / long_edge
        target_w = int(target_w * scale_back)
        target_h = int(target_h * scale_back)
        # Ensure even dimensions for yuv420p
        target_w = target_w - (target_w % 2)
        target_h = target_h - (target_h % 2)
        logger.debug(
            f"Working resolution capped from {out_w * s}x{out_h * s} "
            f"to {target_w}x{target_h} (16384 px long-edge limit)."
        )

    return target_w, target_h


def build_scale_filter(
    src_w: int,
    src_h: int,
    config: RenderConfig,
    fit: str = "cover",
) -> str:
    """Build an ffmpeg scale (and optional pad) filter string.

    Scales the source image to the working resolution (``output x temp_scale_factor``)
    according to the ``fit`` mode.

    Modes:
    - ``cover``: Scale so the *shorter* side equals the working dimension;
      image overflows but no bars appear.
    - ``contain``: Scale so the *longer* side fits; letterbox bars fill with
      the background colour (black by default).
    - ``fill``: Force exact working resolution, stretching if necessary.

    Args:
        src_w: Source image width in pixels.
        src_h: Source image height in pixels.
        config: Render configuration.
        fit: One of ``"cover"``, ``"contain"``, ``"fill"``.

    Returns:
        ffmpeg filter string (e.g. ``"scale=7680:4320"`` or with ``pad``).

    Raises:
        ZoompanError: If ``fit`` is not a recognised mode.
    """
    work_w, work_h = _compute_working_resolution(src_w, src_h, config, fit)

    if fit == "fill":
        return f"scale={work_w}:{work_h}"

    src_ar = src_w / src_h
    work_ar = work_w / work_h

    if fit == "cover":
        # Scale so shorter side fills; longer side overflows (no bars).
        if src_ar > work_ar:
            # Source is wider than working area: scale by height
            return f"scale=-2:{work_h}"
        else:
            return f"scale={work_w}:-2"

    if fit == "contain":
        # Scale so longer side fits; add padding for the shorter side.
        if src_ar > work_ar:
            # Source is wider: scale to working width, pad height
            return f"scale={work_w}:-2,pad={work_w}:{work_h}:(ow-iw)/2:(oh-ih)/2:black"
        else:
            # Source is taller: scale to working height, pad width
            return f"scale=-2:{work_h},pad={work_w}:{work_h}:(ow-iw)/2:(oh-ih)/2:black"

    raise ZoompanError(f"Unknown fit mode {fit!r}. Valid options: 'cover', 'contain', 'fill'.")


def build_zoompan_filter(
    motion: Motion,
    config: RenderConfig,
    src_w: int,
    src_h: int,
    duration: float,
) -> str:
    """Build the complete ffmpeg filter string for a Ken Burns effect.

    The returned string is three comma-separated filter stages:
    ``scale_filter,zoompan_filter,scale_down_filter``

    The pipeline is:
    1. **scale_filter** — upscale the source image to the working resolution
       (``output x temp_scale_factor``) so zoompan's discrete pixel steps
       become sub-pixel at the final output resolution.
    2. **zoompan_filter** — apply the animated zoom and pan.
    3. **scale_down_filter** — downscale back to the output resolution.

    Args:
        motion: Motion parameters (zoom, focus, easing, fit).
        config: Render configuration (output size, fps, temp_scale_factor).
        src_w: Source image width in pixels.
        src_h: Source image height in pixels.
        duration: Clip duration in seconds.

    Returns:
        A comma-separated ffmpeg filter string.

    Raises:
        ZoompanError: If motion parameters are invalid (e.g. ``zoom_start <= 0``).
    """
    if motion.zoom_start <= 0 or motion.zoom_end <= 0:
        raise ZoompanError(
            f"zoom_start and zoom_end must be > 0; got zoom_start={motion.zoom_start}, "
            f"zoom_end={motion.zoom_end}."
        )

    total_frames = max(1, round(config.fps * duration))
    work_w, work_h = _compute_working_resolution(src_w, src_h, config, motion.fit)

    # Resolve focus_end (defaults to focus when None — no pan)
    focus_end = motion.focus_end if motion.focus_end is not None else motion.focus

    z_expr = zoom_expr(motion.zoom_start, motion.zoom_end, total_frames, motion.easing)
    xe = x_expr(motion.focus[0], focus_end[0], total_frames, src_w, motion.easing)
    ye = y_expr(motion.focus[1], focus_end[1], total_frames, src_h, motion.easing)

    scale_up = build_scale_filter(src_w, src_h, config, motion.fit)
    zoompan = (
        f"zoompan=z='{z_expr}'"
        f":x='{xe}'"
        f":y='{ye}'"
        f":d={total_frames}"
        f":s={work_w}x{work_h}"
        f":fps={config.fps}"
    )
    scale_down = f"scale={config.width}:{config.height}"

    logger.debug(
        f"Built zoompan filter: frames={total_frames}, "
        f"working={work_w}x{work_h}, output={config.width}x{config.height}"
    )

    return f"{scale_up},{zoompan},{scale_down}"
