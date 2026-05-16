"""ffmpeg cutting, vertical reframing, subtitle burn-in, thumbnails."""
from __future__ import annotations

import logging
import shlex
import subprocess
from pathlib import Path

log = logging.getLogger(__name__)

ASPECT_DIMS = {
    "9:16": (1080, 1920),
    "1:1": (1080, 1080),
    "16:9": (1920, 1080),
}


def _run(cmd: list[str]) -> None:
    log.info("ffmpeg: %s", " ".join(shlex.quote(c) for c in cmd))
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(f"ffmpeg failed: {proc.stderr[-2000:]}")


def probe_duration(media_path: Path) -> float:
    out = subprocess.run(
        [
            "ffprobe", "-v", "error",
            "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1",
            str(media_path),
        ],
        capture_output=True, text=True, check=True,
    )
    try:
        return float(out.stdout.strip())
    except ValueError:
        return 0.0


def _reframe_filter(aspect: str) -> str:
    """Center-crop + scale into the target aspect.

    For 9:16 we crop horizontally to the centered vertical strip.
    A v2 would use face-tracking to choose the crop x-offset.
    """
    w, h = ASPECT_DIMS[aspect]
    if aspect == "9:16":
        # crop to 9:16 from center, then scale to 1080x1920
        return (
            f"crop='min(iw\\,ih*9/16)':'min(ih\\,iw*16/9)':"
            f"(iw-min(iw\\,ih*9/16))/2:(ih-min(ih\\,iw*16/9))/2,"
            f"scale={w}:{h}:flags=lanczos"
        )
    if aspect == "1:1":
        return (
            f"crop='min(iw\\,ih)':'min(iw\\,ih)':"
            f"(iw-min(iw\\,ih))/2:(ih-min(iw\\,ih))/2,"
            f"scale={w}:{h}:flags=lanczos"
        )
    # 16:9: just scale, pad if needed
    return f"scale={w}:{h}:force_original_aspect_ratio=decrease,pad={w}:{h}:(ow-iw)/2:(oh-ih)/2"


def cut_clip(
    source: Path,
    out_path: Path,
    start: float,
    end: float,
    aspect: str = "9:16",
) -> Path:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    duration = max(0.1, end - start)
    vf = _reframe_filter(aspect)
    cmd = [
        "ffmpeg", "-y",
        "-ss", f"{start:.3f}",
        "-i", str(source),
        "-t", f"{duration:.3f}",
        "-vf", vf,
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
        "-c:a", "aac", "-b:a", "160k",
        "-movflags", "+faststart",
        str(out_path),
    ]
    _run(cmd)
    return out_path


def burn_subtitles(
    source_clip: Path,
    ass_path: Path,
    out_path: Path,
) -> Path:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    # ffmpeg `subtitles` filter requires escaping the path
    ass_arg = str(ass_path).replace(":", r"\:").replace("'", r"\'")
    cmd = [
        "ffmpeg", "-y",
        "-i", str(source_clip),
        "-vf", f"subtitles='{ass_arg}'",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
        "-c:a", "copy",
        "-movflags", "+faststart",
        str(out_path),
    ]
    _run(cmd)
    return out_path


def thumbnail(source: Path, out_path: Path, t: float = 1.0) -> Path:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        "ffmpeg", "-y",
        "-ss", f"{max(0.0, t):.3f}",
        "-i", str(source),
        "-frames:v", "1",
        "-q:v", "3",
        str(out_path),
    ]
    _run(cmd)
    return out_path
