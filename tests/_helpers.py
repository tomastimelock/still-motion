# Filepath: still-motion/tests/_helpers.py
# Condensed Description: Shared ffprobe helper functions for test modules.
# Architecture Layer: tests
# Environment: test
# Script Hierarchy: test
# Dependencies: pytest, subprocess
# Exposes: _probe_duration, _ffprobe_streams
# Configuration: pytest.ini / pyproject.toml [tool.pytest.ini_options]
from __future__ import annotations

import json
import subprocess
from pathlib import Path


def _probe_duration(path: Path) -> float:
    """Return the duration of a video file in seconds via ffprobe."""
    r = subprocess.run(
        [
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            "format=duration",
            "-of",
            "default=noprint_wrappers=1:nokey=1",
            str(path),
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    return float(r.stdout.strip())


def _ffprobe_streams(path: Path) -> list[dict]:
    """Return the list of stream dicts from ffprobe -show_streams -print_format json."""
    r = subprocess.run(
        [
            "ffprobe",
            "-v",
            "error",
            "-show_streams",
            "-print_format",
            "json",
            str(path),
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    return json.loads(r.stdout).get("streams", [])
