# Filepath: still-motion/src/still_motion/slideshow.py
# Condensed Description: Slideshow class rendering multiple KenBurns clips with xfade transitions.
# Architecture Layer: slideshow
# Environment: Local
# Script Hierarchy: public
# Dependencies: Internal: config models exceptions ken_burns ffmpeg_runner / External: none
# Exposes: Slideshow
# Configuration: RenderConfig
from __future__ import annotations

import concurrent.futures
import logging
import tempfile
from pathlib import Path

from still_motion.config import RenderConfig
from still_motion.exceptions import StillMotionError
from still_motion.ken_burns import KenBurns

logger = logging.getLogger(__name__)


class Slideshow:
    """A sequence of Ken Burns clips rendered with transitions between them.

    Example::

        path = (
            Slideshow()
            .add("photo1.jpg", duration=4.0, zoom_end=1.15, title="Paris")
            .add("photo2.jpg", duration=4.0, zoom_start=1.1, zoom_end=1.0)
            .render("slideshow.mp4", transition="fade")
        )

    Args:
        width: Output video width in pixels.
        height: Output video height in pixels.
        fps: Output frames per second.
    """

    def __init__(
        self,
        width: int = 1920,
        height: int = 1080,
        fps: int = 30,
    ) -> None:
        self._width = width
        self._height = height
        self._fps = fps
        self._clips: list[KenBurns] = []

    def add(
        self,
        image: str | Path,
        duration: float = 4.0,
        zoom_start: float = 1.0,
        zoom_end: float = 1.15,
        focus: tuple[float, float] = (0.5, 0.5),
        title: str | None = None,
        title_position: tuple[int, int] | str = "bottom",
    ) -> KenBurns:
        """Add a still image as a Ken Burns clip to the slideshow.

        Args:
            image: Path to the source image file.
            duration: Clip duration in seconds.
            zoom_start: Starting zoom level.
            zoom_end: Ending zoom level.
            focus: Fractional anchor point (0.5, 0.5) = center.
            title: Optional title text to overlay.  If supplied, ``with_title()``
                is called with default animation parameters.
            title_position: Named position or ``(x, y)`` for the title.

        Returns:
            The newly created :class:`KenBurns` instance for optional further
            chaining.
        """
        clip = KenBurns(
            image=image,
            duration=duration,
            width=self._width,
            height=self._height,
            fps=self._fps,
            zoom_start=zoom_start,
            zoom_end=zoom_end,
            focus=focus,
        )
        if title is not None:
            clip.with_title(text=title, position=title_position)
        self._clips.append(clip)
        return clip

    def render(
        self,
        output: str | Path,
        transition: str = "fade",
        transition_duration: float = 0.5,
        config: RenderConfig | None = None,
    ) -> Path:
        """Render the slideshow to a single video file.

        Each clip is rendered to an intermediate temporary file (in parallel
        when ``config.parallel_workers > 1``), then all intermediates are
        concatenated via a chain of ``xfade`` filters in a single final ffmpeg
        invocation.

        Args:
            output: Destination path for the output video file.
            transition: An ffmpeg xfade transition name (e.g. ``"fade"``,
                ``"wipeleft"``).  Passed through to ffmpeg without validation;
                an unsupported name will cause ffmpeg to error.
            transition_duration: Duration of each transition in seconds.
            config: Render configuration; if ``None``, a config is constructed
                from the slideshow's width/height/fps.

        Returns:
            Resolved absolute path to the rendered slideshow file.

        Raises:
            StillMotionError: If there are no clips, or rendering fails.
            FfmpegError: If ffmpeg exits with a non-zero return code.
        """
        if not self._clips:
            raise StillMotionError(
                "Slideshow has no clips. Call .add() at least once before .render()."
            )

        if config is None:
            config = RenderConfig(
                width=self._width,
                height=self._height,
                fps=self._fps,
            )

        output_path = Path(output).resolve()
        output_path.parent.mkdir(parents=True, exist_ok=True)

        # Single clip: delegate directly
        if len(self._clips) == 1:
            return self._clips[0].render(output_path, config=config)

        # Render each clip to a temp file
        tmp_dir = Path(tempfile.mkdtemp(prefix="still_motion_slideshow_"))
        tmp_paths: list[Path] = [tmp_dir / f"clip_{i:04d}.mp4" for i in range(len(self._clips))]

        logger.info(
            f"Rendering {len(self._clips)} clips (parallel_workers={config.parallel_workers})"
        )

        if config.parallel_workers > 1:
            self._render_parallel(self._clips, tmp_paths, config)
        else:
            self._render_sequential(self._clips, tmp_paths, config)

        # Build the final concat+xfade ffmpeg command
        argv = self._build_concat_command(
            tmp_paths,
            output_path,
            transition,
            transition_duration,
            config,
        )

        logger.info(f"Concatenating clips with '{transition}' transition → {output_path}")
        from still_motion.ffmpeg_runner import run_ffmpeg

        run_ffmpeg(argv, config)
        return output_path

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _render_sequential(
        self,
        clips: list[KenBurns],
        paths: list[Path],
        config: RenderConfig,
    ) -> None:
        """Render clips one after another in the calling thread.

        Args:
            clips: Ken Burns clip instances.
            paths: Corresponding output paths (same order).
            config: Render configuration.
        """
        for clip, path in zip(clips, paths, strict=False):
            logger.debug(f"Rendering clip to {path}")
            clip.render(path, config=config)

    def _render_parallel(
        self,
        clips: list[KenBurns],
        paths: list[Path],
        config: RenderConfig,
    ) -> None:
        """Render clips concurrently using a ThreadPoolExecutor.

        Args:
            clips: Ken Burns clip instances.
            paths: Corresponding output paths (same order).
            config: Render configuration.

        Raises:
            StillMotionError: If any clip render raises an exception.
        """
        errors: list[Exception] = []

        def _render_one(args: tuple[KenBurns, Path]) -> None:
            clip, path = args
            try:
                clip.render(path, config=config)
            except Exception as exc:
                errors.append(exc)

        with concurrent.futures.ThreadPoolExecutor(max_workers=config.parallel_workers) as executor:
            list(executor.map(_render_one, zip(clips, paths, strict=False)))

        if errors:
            raise StillMotionError(
                f"{len(errors)} clip(s) failed to render. First error: {errors[0]}"
            ) from errors[0]

    def _build_concat_command(
        self,
        tmp_paths: list[Path],
        output: Path,
        transition: str,
        transition_duration: float,
        config: RenderConfig,
    ) -> list[str]:
        """Build the ffmpeg argv for concatenating clips with xfade transitions.

        The xfade offset for clip ``i`` (0-based, where 0 is the first clip)
        is computed as::

            offset_i = sum(clip.duration for clip in clips[:i+1]) - (i+1) * transition_duration

        This produces correct overlap so each transition starts when the
        previous clip has ``transition_duration`` seconds remaining.

        Args:
            tmp_paths: Ordered list of intermediate clip paths.
            output: Destination output path.
            transition: xfade transition name.
            transition_duration: Transition duration in seconds.
            config: Render configuration.

        Returns:
            Complete ffmpeg argv including the binary.
        """
        n = len(tmp_paths)

        # Build input arguments for each temp file
        input_args: list[str] = []
        for p in tmp_paths:
            input_args.extend(["-i", str(p)])

        # Build the xfade filter chain
        # [0][1]xfade=...[xf01]; [xf01][2]xfade=...[xf02]; ...
        filter_parts: list[str] = []

        # Running accumulated offset: sum of durations minus transitions so far
        cumulative = self._clips[0].duration
        for i in range(1, n):
            offset = cumulative - i * transition_duration
            offset = max(0.0, offset)  # guard against very short clips
            in_a = f"[xf{i - 1:02d}]" if i > 1 else "[0:v]"
            in_b = f"[{i}:v]"
            out = f"[xf{i:02d}]" if i < n - 1 else "[vout]"
            filter_parts.append(
                f"{in_a}{in_b}xfade=transition={transition}"
                f":duration={transition_duration}"
                f":offset={offset:.6f}{out}"
            )
            cumulative += self._clips[i].duration

        filter_complex = ";".join(filter_parts)

        from still_motion.ffmpeg_runner import build_output_args

        output_args = build_output_args(output, config)

        argv = [
            config.ffmpeg_binary,
            *input_args,
            "-filter_complex",
            filter_complex,
            "-map",
            "[vout]",
            *output_args,
        ]
        logger.debug(f"Concat command: {' '.join(argv)}")
        return argv
