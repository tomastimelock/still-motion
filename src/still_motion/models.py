# Filepath: still-motion/src/still_motion/models.py
# Condensed Description: Pydantic v2 and dataclass models for motion and overlay parameters.
# Architecture Layer: models
# Environment: Local
# Script Hierarchy: leaf
# Dependencies: Internal: none / External: pydantic>=2.5
# Exposes: Motion OverlayElement
# Configuration: none
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


class Motion(BaseModel):
    """Parameters describing the Ken Burns motion for a single clip.

    Attributes:
        zoom_start: Starting zoom level. 1.0 = no zoom; values > 1 zoom in.
        zoom_end: Ending zoom level.
        focus: Fractional anchor point at the start. (0, 0) = top-left,
            (1, 1) = bottom-right, (0.5, 0.5) = center.
        focus_end: Fractional anchor point at the end. If None, defaults to
            the same value as ``focus`` (pure zoom, no pan).
        easing: Interpolation curve for zoom and pan motion.
        fit: How the source image is scaled to the working resolution.
            ``cover`` fills the frame, ``contain`` letterboxes, ``fill``
            stretches.
        background: Fill colour for letterbox bars when ``fit="contain"``.
    """

    model_config = ConfigDict(frozen=True)

    zoom_start: float = Field(default=1.0, gt=0.0)
    zoom_end: float = Field(default=1.2, gt=0.0)
    focus: tuple[float, float] = Field(default=(0.5, 0.5))
    focus_end: tuple[float, float] | None = Field(default=None)
    easing: Literal["linear", "ease-in", "ease-out", "ease-in-out"] = "ease-in-out"
    fit: Literal["cover", "contain", "fill"] = "cover"
    background: str = "black"


@dataclass
class OverlayElement:
    """A single composited overlay element placed on top of a KenBurns clip.

    Attributes:
        source: An HtmlOverlay/SvgOverlay object, a Path to a single PNG/SVG,
            or a Path to a directory containing a PNG sequence
            (``frame_%05d.png``).
        position: Where to place the overlay. Accepts a ``(x, y)`` pixel tuple
            or a named position string such as ``"center"``, ``"top-right"``,
            ``"bottom-left"``, etc.
        at: Time offset in seconds from the start of the clip at which the
            overlay becomes visible.
        duration: How long the overlay is visible in seconds. If ``None``, the
            overlay is shown until the end of the clip.
    """

    source: Any
    position: tuple[int, int] | str = "center"
    at: float = 0.0
    duration: float | None = None
