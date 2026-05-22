# Filepath: still-motion/src/still_motion/ken_burns.py
# Condensed Description: KenBurns public class orchestrating filter assembly and rendering.
# Architecture Layer: ken_burns
# Environment: Local
# Script Hierarchy: public
# Dependencies: Internal: config models exceptions filter_graph title overlay_compose ffmpeg_runner probe / External: none
# Exposes: KenBurns
# Configuration: RenderConfig
from __future__ import annotations

import logging
import os
from pathlib import Path
from typing import Any

from still_motion.config import RenderConfig
from still_motion.models import Motion, OverlayElement

logger = logging.getLogger(__name__)

_DEFAULT_CONFIG = RenderConfig()


class KenBurns:
    """A still image animated with a Ken Burns pan/zoom effect.

    Build your clip by constructing a ``KenBurns`` instance and optionally
    chaining ``.with_title()`` and ``.with_overlay()`` calls before calling
    ``.render()``.

    Example::

        path = (
            KenBurns("poster.jpg", duration=5.0, zoom_end=1.3)
            .with_title("Episode 3", animate="slide-up")
            .render("intro.mp4")
        )

    Args:
        image: Path to the source image file.
        duration: Clip duration in seconds.
        width: Output video width in pixels.
        height: Output video height in pixels.
        fps: Output frames per second.
        zoom_start: Starting zoom level (1.0 = no zoom).
        zoom_end: Ending zoom level.
        focus: Fractional anchor point at frame 0. ``(0, 0)`` = top-left,
            ``(1, 1)`` = bottom-right.
        focus_end: Fractional anchor point at the last frame. ``None`` means
            no pan (same as ``focus``).
        easing: Interpolation curve name.
        background: Fill colour for letterbox bars.
        fit: How the source image is scaled.  ``"cover"`` fills the frame;
            ``"contain"`` letterboxes; ``"fill"`` stretches.
    """

    def __init__(
        self,
        image: str | Path,
        duration: float,
        width: int = 1920,
        height: int = 1080,
        fps: int = 30,
        zoom_start: float = 1.0,
        zoom_end: float = 1.2,
        focus: tuple[float, float] = (0.5, 0.5),
        focus_end: tuple[float, float] | None = None,
        easing: str = "ease-in-out",
        background: str = "black",
        fit: str = "cover",
    ) -> None:
        self._image = Path(image)
        self._duration = float(duration)
        self._width = width
        self._height = height
        self._fps = fps
        self._zoom_start = zoom_start
        self._zoom_end = zoom_end
        self._focus = focus
        self._focus_end = focus_end
        self._easing = easing
        self._background = background
        self._fit = fit

        # Lazy state
        self._src_w: int | None = None
        self._src_h: int | None = None
        self._title: dict[str, Any] | None = None
        self._overlays: list[OverlayElement] = []
        self._output_path: Path | None = None
        self._temp_render: Path | None = None

    # ------------------------------------------------------------------
    # Properties
    # ------------------------------------------------------------------

    @property
    def duration(self) -> float:
        """Clip duration in seconds."""
        return self._duration

    @property
    def output_path(self) -> Path | None:
        """Resolved output path after a successful ``render()`` call; otherwise ``None``."""
        return self._output_path

    # ------------------------------------------------------------------
    # Chainable configuration
    # ------------------------------------------------------------------

    def with_title(
        self,
        text: str,
        position: tuple[int, int] | str = "bottom",
        font: str | None = None,
        size: int = 80,
        color: str = "white",
        stroke_color: str | None = "black",
        stroke_width: int = 3,
        fade_in: float = 0.5,
        fade_out: float = 0.5,
        animate: str = "fade",
    ) -> KenBurns:
        """Add an animated title to the clip.

        Only one title is supported per clip in v0.1.  Calling this method
        multiple times replaces the previous title.

        Args:
            text: Title text.
            position: Named position or ``(x, y)`` pixel tuple.
            font: Path to a font file; ``None`` uses ffmpeg's built-in font.
            size: Font size in points.
            color: Font fill colour.
            stroke_color: Border colour; ``None`` disables the stroke.
            stroke_width: Border width in pixels.
            fade_in: Fade-in duration in seconds.
            fade_out: Fade-out duration in seconds.
            animate: Animation mode — ``"none"``, ``"fade"``, ``"slide-up"``,
                ``"slide-down"``, or ``"scale-in"``.

        Returns:
            ``self`` (chainable).
        """
        self._title = {
            "text": text,
            "position": position,
            "font": font,
            "size": size,
            "color": color,
            "stroke_color": stroke_color,
            "stroke_width": stroke_width,
            "fade_in": fade_in,
            "fade_out": fade_out,
            "animate": animate,
        }
        return self

    def with_overlay(
        self,
        overlay: Any,
        position: tuple[int, int] | str = "center",
        at: float = 0.0,
        duration: float | None = None,
    ) -> KenBurns:
        """Add a composited overlay element.

        Multiple overlays can be added; they are composited in the order added.

        Args:
            overlay: An ``HtmlOverlay``/``SvgOverlay`` object, a path to a
                PNG/SVG file, or a path to a PNG sequence directory.
            position: Named position string or ``(x, y)`` pixel tuple.
            at: Start time offset in seconds.
            duration: Visible duration in seconds; ``None`` = until end of clip.

        Returns:
            ``self`` (chainable).
        """
        self._overlays.append(
            OverlayElement(source=overlay, position=position, at=at, duration=duration)
        )
        return self

    # ------------------------------------------------------------------
    # Image probing (lazy)
    # ------------------------------------------------------------------

    def _ensure_dims(self, config: RenderConfig) -> tuple[int, int]:
        """Return the source image dimensions, probing if not yet cached.

        Args:
            config: Render configuration supplying the ffmpeg binary path for
                the ffprobe fallback.

        Returns:
            ``(width, height)`` of the source image.
        """
        if self._src_w is None or self._src_h is None:
            from still_motion.probe import probe_image

            self._src_w, self._src_h = probe_image(self._image, ffmpeg_binary=config.ffmpeg_binary)
            logger.debug(f"Probed {self._image}: {self._src_w}x{self._src_h}")
        return self._src_w, self._src_h

    # ------------------------------------------------------------------
    # Command assembly
    # ------------------------------------------------------------------

    def export_command(
        self,
        config: RenderConfig | None = None,
        output: str | Path | None = None,
    ) -> list[str]:
        """Return the complete ffmpeg argv that ``render()`` would invoke.

        No subprocess is spawned.  The first element of the returned list is
        always the ffmpeg binary name/path from ``config.ffmpeg_binary``.

        Args:
            config: Render configuration; defaults to ``RenderConfig()`` if
                ``None``.
            output: Output file path; defaults to ``os.devnull`` if ``None``.

        Returns:
            Complete ffmpeg argument list including the binary as element 0.
        """
        if config is None:
            config = RenderConfig(
                width=self._width,
                height=self._height,
                fps=self._fps,
            )

        if output is None:
            output = Path(os.devnull)

        src_w, src_h = self._ensure_dims(config)

        motion = Motion(
            zoom_start=self._zoom_start,
            zoom_end=self._zoom_end,
            focus=self._focus,
            focus_end=self._focus_end,
            easing=self._easing,  # type: ignore[arg-type]
            fit=self._fit,  # type: ignore[arg-type]
            background=self._background,
        )

        from still_motion import ffmpeg_runner as runner
        from still_motion import filter_graph as fg

        # Base filter chain: scale + zoompan + scale-down
        vf_parts = [fg.build_zoompan_filter(motion, config, src_w, src_h, self._duration)]

        # Optional title (drawtext chained onto the filter graph)
        if self._title is not None:
            from still_motion.title import build_drawtext_filter

            drawtext = build_drawtext_filter(
                text=self._title["text"],
                position=self._title["position"],
                font=self._title["font"],
                size=self._title["size"],
                color=self._title["color"],
                stroke_color=self._title["stroke_color"],
                stroke_width=self._title["stroke_width"],
                fade_in=self._title["fade_in"],
                fade_out=self._title["fade_out"],
                animate=self._title["animate"],
                duration=self._duration,
                fps=config.fps,
                width=config.width,
                height=config.height,
            )
            vf_parts.append(drawtext)

        # Build the argument list
        # [binary, -loglevel, error, *input_args, -t, duration, -vf, filter_chain, *output_args]
        # (Note: run_ffmpeg adds -loglevel internally; export_command returns raw argv)
        input_args = runner.build_input_args(self._image, config)
        output_args = runner.build_output_args(Path(output), config)

        # Overlays: each contributes extra inputs and an overlay filter
        extra_inputs: list[str] = []
        overlay_filters: list[str] = []

        if self._overlays:
            from still_motion.overlay_compose import compose_overlay

            for element in self._overlays:
                extra_in, overlay_frag = compose_overlay(element, config, self._duration)
                extra_inputs.extend(extra_in)
                overlay_filters.append(overlay_frag)

        # When there are overlays, the filter graph needs to use a complex filter
        # rather than a simple -vf chain because overlays require multiple inputs.
        if overlay_filters:
            # Build filtergraph: [0:v] → zoompan chain → [base]; overlay each in sequence
            base_filter = ",".join(vf_parts)
            filter_complex_parts = [f"[0:v]{base_filter}[base0]"]
            prev_label = "base0"
            for i, ov_filter in enumerate(overlay_filters):
                in_label = prev_label
                in_idx = i + 1  # overlay inputs start at stream index 1
                out_label = f"vout{i}" if i < len(overlay_filters) - 1 else "vout"
                filter_complex_parts.append(f"[{in_label}][{in_idx}:v]{ov_filter}[{out_label}]")
                prev_label = out_label

            filter_complex = ";".join(filter_complex_parts)

            argv = [
                config.ffmpeg_binary,
                *input_args,
                *extra_inputs,
                "-t",
                str(self._duration),
                "-filter_complex",
                filter_complex,
                "-map",
                "[vout]",
                *output_args,
            ]
        else:
            vf_chain = ",".join(vf_parts)
            argv = [
                config.ffmpeg_binary,
                *input_args,
                "-t",
                str(self._duration),
                "-vf",
                vf_chain,
                *output_args,
            ]

        logger.debug(f"export_command: {' '.join(argv)}")
        return argv

    # ------------------------------------------------------------------
    # Render
    # ------------------------------------------------------------------

    def render(
        self,
        output: str | Path,
        config: RenderConfig | None = None,
    ) -> Path:
        """Render the Ken Burns clip to a video file.

        Args:
            output: Destination path for the output video file.
            config: Render configuration; if ``None``, a default config is
                constructed from the width/height/fps set on this instance.

        Returns:
            Resolved absolute path to the rendered output file.

        Raises:
            FfmpegError: If ffmpeg exits with a non-zero return code.
            ProbeError: If the source image dimensions cannot be determined.
            StillMotionError: On any other still-motion error.
        """
        from still_motion.ffmpeg_runner import run_ffmpeg

        if config is None:
            config = RenderConfig(
                width=self._width,
                height=self._height,
                fps=self._fps,
            )

        output_path = Path(output).resolve()
        output_path.parent.mkdir(parents=True, exist_ok=True)

        argv = self.export_command(config=config, output=output_path)
        logger.info(f"Rendering Ken Burns clip to {output_path}")
        run_ffmpeg(argv, config)

        self._output_path = output_path
        return output_path

    # ------------------------------------------------------------------
    # Clip interop
    # ------------------------------------------------------------------

    def as_clip(self) -> Any:
        """Return a ``video-arrange`` ``Clip`` pointing to the rendered output.

        Renders to a temporary file on the first call; the result is cached for
        the lifetime of this ``KenBurns`` instance.

        Returns:
            A ``video_arrange.models.Clip`` instance.

        Raises:
            ImportError: If the ``still-motion[arrange]`` extra is not installed.
            StillMotionError: If rendering fails.
        """
        try:
            from video_arrange.clip import Clip  # type: ignore[import]
        except ImportError as exc:
            raise ImportError(
                "still-motion[arrange] is required for KenBurns.as_clip(). "
                "Install it with: pip install still-motion[arrange]"
            ) from exc

        if self._temp_render is None:
            import tempfile as _tf

            fd, tmp_name = _tf.mkstemp(suffix=".mp4", prefix="still_motion_")
            import os

            os.close(fd)
            self._temp_render = Path(tmp_name)
            self.render(self._temp_render)

        return Clip(path=self._temp_render)
