# Filepath: still-motion/benchmarks/render_ken_burns.py
# Condensed Description: Wall-time benchmark for a 5-second 1080p30 Ken Burns render.
# Architecture Layer: benchmark
# Environment: Local
# Script Hierarchy: standalone
# Dependencies: Internal: still_motion / External: none
# Exposes: main run_benchmark
# Configuration: BUDGET_SECONDS CI_BUDGET_SECONDS

"""Wall-time benchmark: 5-second Ken Burns at 1080p30.

Target: render completes in < 4 seconds on a typical CI runner.
CI smoke-test budget: 15 seconds (allows for slower hosted runners).

Run directly:
    python benchmarks/render_ken_burns.py

Run with a custom budget:
    python benchmarks/render_ken_burns.py --budget 10

The script exits with code 1 if the render exceeds the budget.
"""

from __future__ import annotations

import argparse
import os
import struct
import sys
import tempfile
import time
import zlib
from pathlib import Path

# ---------------------------------------------------------------------------
# Budget constants
# ---------------------------------------------------------------------------

BUDGET_SECONDS: float = 4.0  # target for developer machines
CI_BUDGET_SECONDS: float = 15.0  # relaxed target for hosted CI runners


# ---------------------------------------------------------------------------
# Minimal synthetic PNG generator (no Pillow required)
# ---------------------------------------------------------------------------


def _make_png(width: int, height: int, path: Path) -> None:
    """Write a valid grayscale PNG file without requiring Pillow.

    The image is a simple gradient: each row's luminance = row_index % 256.

    Args:
        width: Image width in pixels.
        height: Image height in pixels.
        path: Destination file path.
    """

    def _chunk(name: bytes, data: bytes) -> bytes:
        length = struct.pack(">I", len(data))
        crc = struct.pack(">I", zlib.crc32(name + data) & 0xFFFFFFFF)
        return length + name + data + crc

    # PNG signature
    sig = b"\x89PNG\r\n\x1a\n"

    # IHDR: width, height, bit depth=8, colour type=0 (grayscale), compression=0, filter=0, interlace=0
    ihdr_data = struct.pack(">IIBBBBB", width, height, 8, 0, 0, 0, 0)
    ihdr = _chunk(b"IHDR", ihdr_data)

    # IDAT: raw scanlines, each preceded by filter byte 0 (None)
    raw_rows = []
    for row in range(height):
        pixel_val = row % 256
        row_data = bytes([0]) + bytes([pixel_val] * width)
        raw_rows.append(row_data)
    idat_data = zlib.compress(b"".join(raw_rows))
    idat = _chunk(b"IDAT", idat_data)

    iend = _chunk(b"IEND", b"")

    path.write_bytes(sig + ihdr + idat + iend)


# ---------------------------------------------------------------------------
# Benchmark runner
# ---------------------------------------------------------------------------


def run_benchmark(budget: float = BUDGET_SECONDS) -> tuple[float, bool]:
    """Render a 5-second 1080p30 Ken Burns clip and return (elapsed, passed).

    Creates a synthetic 1920x1080 PNG in a temp directory, renders it with
    default KenBurns parameters, measures wall time, then cleans up.

    Args:
        budget: Maximum allowed render time in seconds.

    Returns:
        A ``(elapsed_seconds, passed)`` tuple where ``passed`` is True when
        the elapsed time is within budget.
    """
    from still_motion import KenBurns, RenderConfig

    with tempfile.TemporaryDirectory(prefix="still_motion_bench_") as tmpdir:
        tmp = Path(tmpdir)
        img_path = tmp / "source.png"
        out_path = tmp / "output.mp4"

        # Create a 1920x1080 synthetic PNG
        _make_png(1920, 1080, img_path)

        config = RenderConfig(
            width=1920,
            height=1080,
            fps=30,
            temp_scale_factor=4,
            preset="ultrafast",  # fastest preset for benchmark fairness
            crf=28,  # lower quality is fine for a speed test
        )

        clip = KenBurns(
            image=img_path,
            duration=5.0,
            zoom_start=1.0,
            zoom_end=1.25,
            focus=(0.5, 0.5),
            focus_end=(0.6, 0.4),
            easing="ease-in-out",
        )

        t0 = time.perf_counter()
        clip.render(out_path, config=config)
        elapsed = time.perf_counter() - t0

    passed = elapsed <= budget
    return elapsed, passed


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------


def main(argv: list[str] | None = None) -> int:
    """Run the benchmark and report results.

    Args:
        argv: Argument list; defaults to ``sys.argv[1:]``.

    Returns:
        Exit code: 0 if within budget, 1 if over budget.
    """
    parser = argparse.ArgumentParser(
        description="Wall-time benchmark for still-motion Ken Burns rendering.",
    )
    parser.add_argument(
        "--budget",
        type=float,
        default=CI_BUDGET_SECONDS if os.environ.get("CI") else BUDGET_SECONDS,
        metavar="SECONDS",
        help=(
            f"Maximum allowed render time in seconds. "
            f"Default: {CI_BUDGET_SECONDS}s in CI, {BUDGET_SECONDS}s otherwise."
        ),
    )
    parser.add_argument(
        "--quiet",
        action="store_true",
        help="Suppress progress output; only print the final result line.",
    )
    args = parser.parse_args(argv)

    budget: float = args.budget

    if not args.quiet:
        print("still-motion Ken Burns benchmark")
        print("  Target: 5s clip, 1920x1080, 30fps, temp_scale_factor=4, preset=ultrafast")
        print(f"  Budget: {budget:.1f}s")
        print("  Running ... ", end="", flush=True)

    try:
        elapsed, passed = run_benchmark(budget=budget)
    except Exception as exc:
        print(f"\nERROR: render failed — {exc}", file=sys.stderr)
        return 1

    status = "PASS" if passed else "FAIL"

    if not args.quiet:
        print(f"{elapsed:.2f}s  [{status}]")
        if not passed:
            print(
                f"  Over budget by {elapsed - budget:.2f}s. "
                "Consider upgrading hardware or reducing temp_scale_factor.",
                file=sys.stderr,
            )
    else:
        print(f"{status}: {elapsed:.2f}s (budget={budget:.1f}s)")

    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
