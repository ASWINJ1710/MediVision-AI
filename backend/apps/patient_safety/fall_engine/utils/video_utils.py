"""Video validation and metadata extraction utilities."""

from dataclasses import dataclass
import math
from pathlib import Path
from typing import Tuple

import cv2

from fall_config import DEFAULT_CONFIG


@dataclass(frozen=True)
class VideoMetadata:
    """Metadata describing an uploaded MP4 video."""

    path: Path
    width: int
    height: int
    fps: float
    frame_count: int
    duration_sec: float
    codec: str


def _decode_fourcc(fourcc_int: int) -> str:
    """Convert an OpenCV integer FOURCC code into a readable 4-char string."""
    if fourcc_int <= 0:
        return "unknown"
    chars = [chr((fourcc_int >> (8 * i)) & 0xFF) for i in range(4)]
    decoded = "".join(c if 32 <= ord(c) <= 126 else "?" for c in chars)
    return decoded.strip() or "unknown"


def validate_video_file(
    video_path: str | Path,
    allowed_extensions: Tuple[str, ...] = DEFAULT_CONFIG.video.allowed_extensions,
) -> Tuple[bool, str]:
    """Validate that a file exists, is non-empty, has an allowed extension, and decodes."""
    path = Path(video_path)

    if not path.exists() or not path.is_file():
        return False, f"Video file not found: {path}"

    if path.stat().st_size == 0:
        return False, f"Video file is empty: {path}"

    if path.suffix.lower() not in tuple(ext.lower() for ext in allowed_extensions):
        return (
            False,
            f"Unsupported video format '{path.suffix}'. Allowed: {', '.join(allowed_extensions)}",
        )

    cap = cv2.VideoCapture(str(path))
    try:
        if not cap.isOpened():
            return False, f"OpenCV could not open video: {path}"

        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        if width <= 0 or height <= 0:
            return False, f"Invalid video dimensions ({width}x{height}) in: {path}"

        ok, frame = cap.read()
        if not ok or frame is None or frame.size == 0:
            return False, f"Video contains no readable frames or is corrupted: {path}"
    finally:
        cap.release()

    return True, "Valid video file."


def extract_video_metadata(
    video_path: str | Path,
    default_fps: float = DEFAULT_CONFIG.video.default_fps,
) -> VideoMetadata:
    """Extract width, height, FPS, frame count, duration, and codec from a video file."""
    path = Path(video_path)
    is_valid, reason = validate_video_file(path)
    if not is_valid:
        raise ValueError(reason)

    cap = cv2.VideoCapture(str(path))
    try:
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        raw_fps = float(cap.get(cv2.CAP_PROP_FPS))
        fps = raw_fps if (math.isfinite(raw_fps) and raw_fps > 0.0) else default_fps

        frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        if frame_count < 0:
            frame_count = 0

        duration_sec = round(frame_count / fps, 3) if frame_count > 0 else 0.0
        fourcc = int(cap.get(cv2.CAP_PROP_FOURCC))
        codec = _decode_fourcc(fourcc)

        return VideoMetadata(
            path=path,
            width=width,
            height=height,
            fps=round(fps, 3),
            frame_count=frame_count,
            duration_sec=duration_sec,
            codec=codec,
        )
    finally:
        cap.release()
