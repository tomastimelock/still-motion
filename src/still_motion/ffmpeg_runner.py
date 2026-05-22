# Filepath: still-motion/src/still_motion/ffmpeg_runner.py
# Condensed Description: The sole module that invokes ffmpeg as a subprocess.
# Architecture Layer: ffmpeg_runner
# Environment: Local
# Script Hierarchy: internal
# Dependencies: Internal: config exceptions / External: none
# Exposes: run_ffmpeg detect_ffmpeg build_input_args build_output_args
# Configuration: RenderConfig.ffmpeg_binary RenderConfig.verbose_ffmpeg
from __future__ import annotations

import logging
import shutil
import subprocess
from pathlib import Path

from still_motion.config import RenderConfig
from still_motion.exceptions import FfmpegError

logger = logging.getLogger(__name__)


def detect_ffmpeg(binary: str = "ffmpeg") -> bool:
    """Check whether the ffmpeg binary is available on PATH.

    Args:
        binary: Name or absolute path to the ffmpeg executable.

    Returns:
        ``True`` if the binary can be located, ``False`` otherwise.
    """
    return shutil.which(binary) is not None


def run_ffmpeg(args: list[str], config: RenderConfig) -> None:
    """Run the ffmpeg command described by ``args``.

    This is THE ONLY function in still-motion that invokes ffmpeg as a
    subprocess.  All other modules build strings; only this function runs them.

    The full argv is ``[config.ffmpeg_binary, *args]`` when ``args`` does not
    already start with the binary name, OR ``args`` verbatim when the first
    element matches ``config.ffmpeg_binary``.  Callers should pass the full
    argv (including the binary as the first element) for clarity.

    Args:
        args: Full ffmpeg argument list, starting with the binary name.
        config: Render configuration controlling verbosity.

    Raises:
        FfmpegError: If ffmpeg exits with a non-zero return code.
        RuntimeError: If the ffmpeg binary is not found on PATH.
    """
    # Normalise: ensure the first element is the binary
    argv = list(args) if args and args[0] == config.ffmpeg_binary else [config.ffmpeg_binary, *args]

    if not detect_ffmpeg(argv[0]):
        raise RuntimeError(
            f"ffmpeg not found at {argv[0]!r}. "
            "Install via 'winget install Gyan.FFmpeg' (Windows), "
            "'brew install ffmpeg' (macOS), or 'apt install ffmpeg' (Linux), "
            "or set RenderConfig.ffmpeg_binary to the absolute path."
        )

    # Inject -loglevel error unless verbose mode is requested
    if not config.verbose_ffmpeg:
        argv = [argv[0], "-loglevel", "error", *argv[1:]]

    logger.debug(f"Running ffmpeg: {' '.join(argv)}")

    try:
        result = subprocess.run(argv, capture_output=True, check=False)
    except FileNotFoundError as exc:
        raise RuntimeError(
            f"ffmpeg not found at {argv[0]!r}. Ensure ffmpeg is installed and on PATH."
        ) from exc

    if result.returncode != 0:
        stderr = result.stderr.decode(errors="replace")
        raise FfmpegError(
            f"ffmpeg exited with code {result.returncode}. "
            f"Command: {' '.join(argv)}\nstderr: {stderr}",
            returncode=result.returncode,
            stderr=stderr,
        )

    logger.info("ffmpeg completed successfully.")


def build_input_args(image: Path, config: RenderConfig) -> list[str]:
    """Build the ffmpeg input argument list for a looped still image.

    Args:
        image: Path to the source image file.
        config: Render configuration (currently unused; kept for API symmetry).

    Returns:
        A list of ffmpeg arguments: ``["-loop", "1", "-i", "<path>"]``.
    """
    return ["-loop", "1", "-i", str(image)]


def build_output_args(output: Path, config: RenderConfig) -> list[str]:
    """Build the ffmpeg output encoding argument list.

    Args:
        output: Path to the output video file.
        config: Render configuration controlling codec, CRF, and preset.

    Returns:
        A list of ffmpeg arguments controlling encoding and the output path.
    """
    return [
        "-c:v",
        config.video_codec,
        "-pix_fmt",
        config.pixel_format,
        "-crf",
        str(config.crf),
        "-preset",
        config.preset,
        "-an",
        str(output),
    ]
