# Filepath: still-motion/src/still_motion/cli.py
# Condensed Description: argparse CLI with ken-burns and slideshow subcommands.
# Architecture Layer: cli
# Environment: Local
# Script Hierarchy: entrypoint
# Dependencies: Internal: config ken_burns slideshow exceptions ffmpeg_runner / External: none
# Exposes: main
# Configuration: none
from __future__ import annotations

import argparse
import contextlib
import sys

from still_motion.exceptions import StillMotionError


def _parse_focus(value: str) -> tuple[float, float]:
    """Parse a ``"x,y"`` focus string into a float tuple.

    Args:
        value: Comma-separated pair of floats, e.g. ``"0.4,0.3"``.

    Returns:
        ``(x, y)`` float tuple.

    Raises:
        argparse.ArgumentTypeError: If the value cannot be parsed.
    """
    try:
        x_str, y_str = value.split(",", 1)
        return float(x_str.strip()), float(y_str.strip())
    except (ValueError, TypeError) as exc:
        raise argparse.ArgumentTypeError(
            f"Invalid focus value {value!r}. Expected format: 'x,y' (e.g. '0.4,0.3')."
        ) from exc


def _build_parser() -> argparse.ArgumentParser:
    """Construct the top-level argument parser with all subcommands.

    Returns:
        Configured :class:`argparse.ArgumentParser`.
    """
    parser = argparse.ArgumentParser(
        prog="still-motion",
        description="Turn still images into animated Ken Burns video clips.",
    )
    parser.add_argument(
        "--version",
        action="store_true",
        help="Print the package version and exit.",
    )
    subparsers = parser.add_subparsers(dest="command")

    # ------------------------------------------------------------------ #
    # ken-burns subcommand
    # ------------------------------------------------------------------ #
    kb = subparsers.add_parser(
        "ken-burns",
        help="Render a single image with the Ken Burns effect.",
    )
    kb.add_argument("image", help="Path to the source image file.")
    kb.add_argument(
        "--duration",
        "-d",
        type=float,
        default=5.0,
        metavar="D",
        help="Clip duration in seconds. (default: 5.0)",
    )
    kb.add_argument(
        "--zoom-start",
        type=float,
        default=1.0,
        metavar="Z",
        help="Starting zoom level. 1.0 = no zoom. (default: 1.0)",
    )
    kb.add_argument(
        "--zoom-end",
        type=float,
        default=1.2,
        metavar="Z",
        help="Ending zoom level. (default: 1.2)",
    )
    kb.add_argument(
        "--focus",
        type=_parse_focus,
        default=(0.5, 0.5),
        metavar="X,Y",
        help="Zoom anchor at start as 'x,y' fractions. (default: 0.5,0.5)",
    )
    kb.add_argument(
        "--focus-end",
        type=_parse_focus,
        default=None,
        metavar="X,Y",
        help="Zoom anchor at end. If omitted, no pan is applied.",
    )
    kb.add_argument(
        "--easing",
        default="ease-in-out",
        choices=["linear", "ease-in", "ease-out", "ease-in-out"],
        help="Interpolation curve. (default: ease-in-out)",
    )
    kb.add_argument(
        "--fit",
        default="cover",
        choices=["cover", "contain", "fill"],
        help="Image fit mode. (default: cover)",
    )
    kb.add_argument(
        "--width",
        type=int,
        default=1920,
        help="Output video width in pixels. (default: 1920)",
    )
    kb.add_argument(
        "--height",
        type=int,
        default=1080,
        help="Output video height in pixels. (default: 1080)",
    )
    kb.add_argument(
        "--fps",
        type=int,
        default=30,
        help="Output frames per second. (default: 30)",
    )
    kb.add_argument(
        "--title",
        "-T",
        default=None,
        metavar="TEXT",
        help="Add a title text overlay to the clip.",
    )
    kb.add_argument(
        "--title-position",
        default="bottom",
        metavar="P",
        help="Title position: bottom, top, center, or 'x,y'. (default: bottom)",
    )
    kb.add_argument(
        "--title-size",
        type=int,
        default=80,
        metavar="S",
        help="Title font size in points. (default: 80)",
    )
    kb.add_argument(
        "--title-color",
        default="white",
        metavar="C",
        help="Title font colour. (default: white)",
    )
    kb.add_argument(
        "--title-stroke",
        default="black",
        metavar="SC",
        help="Title stroke colour. (default: black)",
    )
    kb.add_argument(
        "--title-stroke-width",
        type=int,
        default=3,
        metavar="W",
        help="Title stroke width in pixels. (default: 3)",
    )
    kb.add_argument(
        "--title-animate",
        default="fade",
        choices=["none", "fade", "slide-up", "slide-down", "scale-in"],
        help="Title animation mode. (default: fade)",
    )
    kb.add_argument(
        "--output",
        "-o",
        default="output.mp4",
        metavar="O",
        help="Output file path. (default: output.mp4)",
    )
    kb.add_argument(
        "--dry-run",
        action="store_true",
        help="Print the ffmpeg command without running it, then exit.",
    )

    # ------------------------------------------------------------------ #
    # slideshow subcommand
    # ------------------------------------------------------------------ #
    ss = subparsers.add_parser(
        "slideshow",
        help="Render a slideshow from multiple images with transitions.",
    )
    ss.add_argument(
        "images",
        nargs="+",
        help="Paths to source image files (in display order).",
    )
    ss.add_argument(
        "--duration",
        "-d",
        type=float,
        default=4.0,
        metavar="D",
        help="Duration per slide in seconds. (default: 4.0)",
    )
    ss.add_argument(
        "--zoom-start",
        type=float,
        default=1.0,
        metavar="Z",
        help="Starting zoom level per slide. (default: 1.0)",
    )
    ss.add_argument(
        "--zoom-end",
        type=float,
        default=1.15,
        metavar="Z",
        help="Ending zoom level per slide. (default: 1.15)",
    )
    ss.add_argument(
        "--transition",
        default="fade",
        metavar="T",
        help="ffmpeg xfade transition name. (default: fade)",
    )
    ss.add_argument(
        "--transition-duration",
        type=float,
        default=0.5,
        metavar="TD",
        help="Transition duration in seconds. (default: 0.5)",
    )
    ss.add_argument(
        "--width",
        type=int,
        default=1920,
        help="Output video width in pixels. (default: 1920)",
    )
    ss.add_argument(
        "--height",
        type=int,
        default=1080,
        help="Output video height in pixels. (default: 1080)",
    )
    ss.add_argument(
        "--fps",
        type=int,
        default=30,
        help="Output frames per second. (default: 30)",
    )
    ss.add_argument(
        "--output",
        "-o",
        default="slideshow.mp4",
        metavar="O",
        help="Output file path. (default: slideshow.mp4)",
    )

    return parser


def _cmd_ken_burns(args: argparse.Namespace) -> int:
    """Execute the ``ken-burns`` subcommand.

    Args:
        args: Parsed CLI arguments.

    Returns:
        Exit code (0 = success, 1 = error).
    """
    from still_motion.config import RenderConfig
    from still_motion.ken_burns import KenBurns

    config = RenderConfig(
        width=args.width,
        height=args.height,
        fps=args.fps,
    )

    # Title position can be 'x,y' string or a named position
    title_pos: tuple[float, float] | str = args.title_position
    with contextlib.suppress(argparse.ArgumentTypeError, AttributeError):
        title_pos = _parse_focus(args.title_position)

    clip = KenBurns(
        image=args.image,
        duration=args.duration,
        width=args.width,
        height=args.height,
        fps=args.fps,
        zoom_start=args.zoom_start,
        zoom_end=args.zoom_end,
        focus=args.focus,
        focus_end=args.focus_end,
        easing=args.easing,
        fit=args.fit,
    )

    if args.title:
        clip.with_title(
            text=args.title,
            position=title_pos,
            size=args.title_size,
            color=args.title_color,
            stroke_color=args.title_stroke or None,
            stroke_width=args.title_stroke_width,
            animate=args.title_animate,
        )

    if args.dry_run:
        cmd = clip.export_command(config=config, output=args.output)
        print(" ".join(cmd))
        return 0

    output_path = clip.render(args.output, config=config)
    print(str(output_path), file=sys.stdout)
    return 0


def _cmd_slideshow(args: argparse.Namespace) -> int:
    """Execute the ``slideshow`` subcommand.

    Args:
        args: Parsed CLI arguments.

    Returns:
        Exit code (0 = success, 1 = error).
    """
    from still_motion.config import RenderConfig
    from still_motion.slideshow import Slideshow

    config = RenderConfig(
        width=args.width,
        height=args.height,
        fps=args.fps,
    )

    show = Slideshow(width=args.width, height=args.height, fps=args.fps)
    for image_path in args.images:
        show.add(
            image=image_path,
            duration=args.duration,
            zoom_start=args.zoom_start,
            zoom_end=args.zoom_end,
        )

    output_path = show.render(
        output=args.output,
        transition=args.transition,
        transition_duration=args.transition_duration,
        config=config,
    )
    print(str(output_path), file=sys.stdout)
    return 0


def main(argv: list[str] | None = None) -> int:
    """Entry point for the ``still-motion`` CLI.

    Args:
        argv: Argument list (defaults to ``sys.argv[1:]`` when ``None``).

    Returns:
        Exit code: 0 on success, 1 on error.
    """
    parser = _build_parser()
    args = parser.parse_args(argv)

    if getattr(args, "version", False):
        from still_motion import __version__

        print(f"still-motion {__version__}")
        return 0

    if args.command is None:
        parser.print_help(sys.stderr)
        return 1

    try:
        if args.command == "ken-burns":
            return _cmd_ken_burns(args)
        if args.command == "slideshow":
            return _cmd_slideshow(args)
        # Should not happen due to subparser choices enforcement
        print(f"Unknown command: {args.command}", file=sys.stderr)
        return 1
    except StillMotionError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("\nInterrupted.", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
