# Filepath: still-motion/src/still_motion/probe.py
# Condensed Description: Returns image (width, height) via Pillow or ffprobe fallback.
# Architecture Layer: probe
# Environment: Local
# Script Hierarchy: leaf
# Dependencies: Internal: exceptions / External: pillow>=10.0 (optional)
# Exposes: probe_image
# Configuration: none
from __future__ import annotations

import json
import logging
import subprocess
from pathlib import Path

from still_motion.exceptions import ProbeError

logger = logging.getLogger(__name__)


def _probe_with_pillow(path: Path) -> tuple[int, int]:
    """Return (width, height) using PIL.Image.

    Args:
        path: Path to the image file.

    Returns:
        A ``(width, height)`` integer tuple.

    Raises:
        ProbeError: If Pillow cannot open the file.
    """
    try:
        from PIL import Image  # type: ignore[import]
    except ImportError as exc:
        raise ProbeError("Pillow is not installed; cannot use _probe_with_pillow.") from exc

    try:
        with Image.open(path) as img:
            return img.size  # (width, height)
    except Exception as exc:
        raise ProbeError(
            f"Pillow could not open {path!r}: {exc}. "
            "Ensure the file is a valid image format supported by Pillow."
        ) from exc


def _probe_with_ffprobe(path: Path, binary: str = "ffmpeg") -> tuple[int, int]:
    """Return (width, height) using ffprobe (the ffprobe binary sibling of ffmpeg).

    Args:
        path: Path to the image file.
        binary: Name or path of the ffmpeg binary; ffprobe is located alongside it.

    Returns:
        A ``(width, height)`` integer tuple.

    Raises:
        ProbeError: If ffprobe is not found or returns an error.
    """
    # Derive ffprobe binary name from the ffmpeg binary path/name
    import shutil

    ffprobe_bin = binary.replace("ffmpeg", "ffprobe") if "ffmpeg" in binary else "ffprobe"
    if shutil.which(ffprobe_bin) is None:
        ffprobe_bin = "ffprobe"

    cmd = [
        ffprobe_bin,
        "-v",
        "quiet",
        "-of",
        "json",
        "-show_streams",
        str(path),
    ]
    logger.debug(f"Probing image dimensions via ffprobe: {' '.join(cmd)}")

    try:
        result = subprocess.run(cmd, capture_output=True, check=True)
    except FileNotFoundError as exc:
        raise ProbeError(
            f"ffprobe not found at {ffprobe_bin!r}. "
            "Install ffmpeg (which includes ffprobe): https://ffmpeg.org/download.html"
        ) from exc
    except subprocess.CalledProcessError as exc:
        stderr = exc.stderr.decode(errors="replace")
        raise ProbeError(
            f"ffprobe returned non-zero exit code {exc.returncode} for {path!r}. stderr: {stderr}"
        ) from exc

    try:
        raw = json.loads(result.stdout)
    except json.JSONDecodeError as exc:
        raise ProbeError(f"ffprobe output for {path!r} was not valid JSON: {exc}") from exc

    streams = raw.get("streams", [])
    video_stream = next(
        (s for s in streams if s.get("codec_type") == "video"),
        None,
    )
    if video_stream is None:
        # For still images ffprobe may report them as video streams without codec_type
        video_stream = next(iter(streams), None)

    if video_stream is None:
        raise ProbeError(f"No stream found in {path!r}. Ensure the file is a valid image.")

    try:
        width = int(video_stream["width"])
        height = int(video_stream["height"])
    except (KeyError, ValueError) as exc:
        raise ProbeError(
            f"Could not read width/height from ffprobe output for {path!r}: {exc}"
        ) from exc

    return width, height


def probe_image(path: Path, ffmpeg_binary: str = "ffmpeg") -> tuple[int, int]:
    """Return the pixel dimensions of an image file.

    Tries Pillow first (fast, no subprocess). Falls back to ffprobe when
    Pillow is not installed.

    Args:
        path: Path to the image file.
        ffmpeg_binary: Name or path of the ffmpeg binary, used to locate
            ffprobe when the Pillow fallback is needed.

    Returns:
        A ``(width, height)`` integer tuple.

    Raises:
        ProbeError: If neither Pillow nor ffprobe can determine the dimensions.
    """
    try:
        from PIL import Image as _  # noqa: F401  # just probe availability

        dims = _probe_with_pillow(path)
        logger.debug(f"Probed {path} via Pillow: {dims[0]}x{dims[1]}")
        return dims
    except ImportError:
        logger.debug("Pillow not available; falling back to ffprobe for image probe.")

    dims = _probe_with_ffprobe(path, binary=ffmpeg_binary)
    logger.debug(f"Probed {path} via ffprobe: {dims[0]}x{dims[1]}")
    return dims
