# Filepath: still-motion/src/still_motion/config.py
# Condensed Description: Pydantic v2 model holding all rendering and encoding parameters.
# Architecture Layer: config
# Environment: Local
# Script Hierarchy: leaf
# Dependencies: Internal: none / External: pydantic>=2.5
# Exposes: RenderConfig
# Configuration: none
from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field


class RenderConfig(BaseModel):
    """All rendering and encoding parameters for a still-motion render pass.

    Attributes:
        width: Output video width in pixels.
        height: Output video height in pixels.
        fps: Output frames per second.
        temp_scale_factor: Internal upscale factor for smooth zoompan. The source
            image is scaled up by this factor before the zoompan filter runs,
            then scaled back down to output resolution. Values 4-8 are the sweet
            spot for smoothness vs. memory usage.
        video_codec: ffmpeg video codec name (e.g. "libx264", "libx265").
        pixel_format: ffmpeg pixel format (e.g. "yuv420p").
        crf: Constant Rate Factor for lossy codecs; lower = higher quality.
        preset: Encoder preset controlling speed vs. compression trade-off.
        ffmpeg_binary: Name or absolute path to the ffmpeg executable.
        parallel_workers: Number of concurrent render workers for Slideshow.
        verbose_ffmpeg: If True, ffmpeg stderr is not suppressed.
    """

    model_config = ConfigDict(frozen=True)

    width: int = Field(default=1920, gt=0)
    height: int = Field(default=1080, gt=0)
    fps: int = Field(default=30, gt=0)
    temp_scale_factor: int = Field(default=4, ge=1, le=16)
    video_codec: str = "libx264"
    pixel_format: str = "yuv420p"
    crf: int = Field(default=20, ge=0, le=51)
    preset: str = "medium"
    ffmpeg_binary: str = "ffmpeg"
    parallel_workers: int = Field(default=1, ge=1)
    verbose_ffmpeg: bool = False
