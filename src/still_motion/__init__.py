# Filepath: still-motion/src/still_motion/__init__.py
# Condensed Description: Package entry point — version string and public API re-exports.
# Architecture Layer: package
# Environment: Local
# Script Hierarchy: root
# Dependencies: Internal: ken_burns slideshow config models / External: none
# Exposes: KenBurns Slideshow RenderConfig Motion OverlayElement __version__
# Configuration: none
from __future__ import annotations

import warnings

from still_motion.config import RenderConfig
from still_motion.ken_burns import KenBurns
from still_motion.models import Motion, OverlayElement
from still_motion.slideshow import Slideshow

__version__ = "0.1.0"

__all__ = [
    "KenBurns",
    "Motion",
    "OverlayElement",
    "RenderConfig",
    "Slideshow",
]

# Startup check: warn the user early if ffmpeg is not on PATH.
# The check is deferred to import time rather than to the first render() call
# so misconfigured environments are caught immediately.
from still_motion.ffmpeg_runner import detect_ffmpeg

if not detect_ffmpeg():
    warnings.warn(
        "ffmpeg was not found on PATH. still-motion requires ffmpeg at runtime. "
        "Install via 'winget install Gyan.FFmpeg' (Windows), "
        "'brew install ffmpeg' (macOS), or 'apt install ffmpeg' (Linux). "
        "Alternatively, set RenderConfig(ffmpeg_binary='<absolute_path>') "
        "when constructing KenBurns or Slideshow.",
        RuntimeWarning,
        stacklevel=2,
    )
