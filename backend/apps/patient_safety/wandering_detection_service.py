
import sys
import cv2
import subprocess

from pathlib import Path
from django.conf import settings


# Locate the standalone Wandering Detection engine
PROJECT_ROOT = Path(settings.BASE_DIR).parent

ENGINE_DIR = (
    PROJECT_ROOT
    / "ml_training"
    / "patient_safety"
    / "wandering_detection"
)

if str(ENGINE_DIR) not in sys.path:
    sys.path.insert(0, str(ENGINE_DIR))

import wandering_detection as engine


def convert_to_browser_video(input_video, output_video):
    """Convert annotated video to browser-compatible H.264 MP4."""

    command = [
        "ffmpeg",
        "-y",
        "-i", str(input_video),
        "-an",
        "-c:v", "libx264",
        "-preset", "veryfast",
        "-crf", "23",
        "-pix_fmt", "yuv420p",
        "-movflags", "+faststart",
        str(output_video),
    ]

    try:
        subprocess.run(
            command,
            check=True,
            capture_output=True,
            text=True,
        )
    except subprocess.CalledProcessError as error:
        raise RuntimeError(
            "FFmpeg conversion failed:\n" + error.stderr[-3000:]
        ) from error

    if not output_video.exists() or output_video.stat().st_size == 0:
        raise RuntimeError("Converted video was not created.")


def process_wandering_detection_video(input_path, output_path):

    input_path = Path(input_path)
    output_path = Path(output_path)

    if not input_path.exists():
        raise FileNotFoundError(f"Input video not found: {input_path}")

    output_path.parent.mkdir(parents=True, exist_ok=True)

    temporary_video = output_path.with_name(
        output_path.stem + "_opencv.mp4"
    )

    try:
        # Run the existing Wandering Detection engine
        engine_result = engine.process_video(
            input_path,
            temporary_video,
        )

        if not temporary_video.exists() or temporary_video.stat().st_size == 0:
            raise RuntimeError(
                "Wandering Detection engine did not produce an output video."
            )

        # Convert annotated video for browser playback
        convert_to_browser_video(temporary_video, output_path)

    finally:
        if temporary_video.exists():
            temporary_video.unlink()

    cap = cv2.VideoCapture(str(output_path))

    if not cap.isOpened():
        raise RuntimeError("Could not read the final annotated video.")

    result = {
        "total_frames": int(cap.get(cv2.CAP_PROP_FRAME_COUNT)),
        "fps": round(cap.get(cv2.CAP_PROP_FPS), 2),
        "width": int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)),
        "height": int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT)),
        "alert_frames": engine_result.get("alert_frames", 0),
        "unique_alerted_ids": engine_result.get("unique_alerted_ids", 0),
        "output_video": str(output_path),
    }

    cap.release()

    return result
