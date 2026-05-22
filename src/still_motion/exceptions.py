# Filepath: still-motion/src/still_motion/exceptions.py
# Condensed Description: Custom exception hierarchy for still-motion.
# Architecture Layer: exceptions
# Environment: Local
# Script Hierarchy: leaf
# Dependencies: Internal: none / External: none
# Exposes: StillMotionError FfmpegError ProbeError ZoompanError
# Configuration: none
from __future__ import annotations


class StillMotionError(Exception):
    """Base exception for all still-motion errors."""


class FfmpegError(StillMotionError):
    """Raised when an ffmpeg subprocess exits with a non-zero return code.

    Args:
        msg: Human-readable description of the failure.
        returncode: The ffmpeg process exit code, if captured.
        stderr: The captured stderr output from ffmpeg, if available.
    """

    def __init__(self, msg: str, returncode: int | None = None, stderr: str = "") -> None:
        super().__init__(msg)
        self.returncode = returncode
        self.stderr = stderr


class ProbeError(StillMotionError):
    """Raised when image dimension probing fails (via Pillow or ffprobe)."""


class ZoompanError(StillMotionError):
    """Raised when zoompan parameters would produce an invalid expression.

    Example: zoom_start == 0 would cause division by zero in the x/y expressions.
    """
