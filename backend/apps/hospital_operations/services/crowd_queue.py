
import json
import shutil
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np

from django.conf import settings


# ---------------------------------------------------------
# AI MODULE IMPORTS
# ---------------------------------------------------------

PROJECT_ROOT = Path(settings.BASE_DIR).parent

AI_MODULE_DIR = (
    PROJECT_ROOT
    / "ml_training"
    / "hospital_operations"
    / "crowd_queue_management"
)

if str(AI_MODULE_DIR) not in sys.path:
    sys.path.insert(0, str(AI_MODULE_DIR))

from detector import PersonDetector
from visualizer import BoundingBoxVisualizer
from queue_filter import QueueFilter
from congestion_analyzer import CongestionAnalyzer


CONFIG_FILE = AI_MODULE_DIR / "config" / "queue_path.json"


# ---------------------------------------------------------
# LIVE PROGRESS HELPER
# ---------------------------------------------------------

def save_progress(analysis, result):
    analysis.__class__.objects.filter(
        pk=analysis.pk
    ).update(result=result)


def save_live_frame(frame, frame_path):
    success, encoded = cv2.imencode(
        ".jpg",
        frame,
        [cv2.IMWRITE_JPEG_QUALITY, 80],
    )

    if not success:
        return

    temporary_path = frame_path.with_suffix(".tmp.jpg")
    temporary_path.write_bytes(encoded.tobytes())
    temporary_path.replace(frame_path)


# ---------------------------------------------------------
# MAIN VIDEO PROCESSING SERVICE
# ---------------------------------------------------------

def process_crowd_queue_video(analysis):

    video_path = Path(analysis.video.path)

    if not video_path.exists():
        raise FileNotFoundError(
            "Uploaded video file was not found."
        )

    if not CONFIG_FILE.exists():
        raise FileNotFoundError(
            "Queue boundary configuration was not found."
        )

    with open(CONFIG_FILE, "r", encoding="utf-8") as file:
        config = json.load(file)

    reference_width = int(config["frame_width"])
    reference_height = int(config["frame_height"])

    points = np.array(
        config["queue_path_points"],
        dtype=np.float32,
    )

    if len(points) < 3:
        raise ValueError(
            "Queue boundary must contain at least 3 points."
        )

    # -----------------------------------------------------
    # OPEN VIDEO
    # -----------------------------------------------------

    cap = cv2.VideoCapture(str(video_path))

    if not cap.isOpened():
        raise ValueError(
            "Unable to open the uploaded video."
        )

    writer = None
    output_path = None
    temporary_video_path = None

    try:

        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

        fps = cap.get(cv2.CAP_PROP_FPS)

        if not fps or not np.isfinite(fps) or fps <= 0:
            fps = 25.0

        total_frames = int(
            cap.get(cv2.CAP_PROP_FRAME_COUNT)
        )

        if width <= 0 or height <= 0:
            raise ValueError(
                "Uploaded video has invalid dimensions."
            )

        # -------------------------------------------------
        # SCALE QUEUE POLYGON
        # -------------------------------------------------

        scale_x = width / reference_width
        scale_y = height / reference_height

        scaled_points = points.copy()
        scaled_points[:, 0] *= scale_x
        scaled_points[:, 1] *= scale_y

        polygon = scaled_points.astype(
            np.int32
        ).reshape((-1, 1, 2))

        # -------------------------------------------------
        # INITIALIZE AI
        # -------------------------------------------------

        detector = PersonDetector()

        visualizer = BoundingBoxVisualizer()

        queue_filter = QueueFilter(
            dwell_seconds=2.0,
            movement_threshold=45,
        )

        queue_filter.polygon = polygon

        congestion_analyzer = CongestionAnalyzer(
            moderate_limit=4,
            high_limit=8,
            critical_limit=13,
        )

        # -------------------------------------------------
        # OUTPUT DIRECTORIES
        # -------------------------------------------------

        output_dir = (
            Path(settings.MEDIA_ROOT)
            / "hospital_operations"
            / "processed"
        )

        live_dir = (
            Path(settings.MEDIA_ROOT)
            / "hospital_operations"
            / "live"
        )

        output_dir.mkdir(
            parents=True,
            exist_ok=True,
        )

        live_dir.mkdir(
            parents=True,
            exist_ok=True,
        )

        output_filename = (
            f"analysis_{analysis.id}_annotated.mp4"
        )

        output_path = output_dir / output_filename

        temporary_video_path = (
            output_dir
            / f"analysis_{analysis.id}_temporary.avi"
        )

        live_frame_path = (
            live_dir
            / f"analysis_{analysis.id}_latest.jpg"
        )

        # -------------------------------------------------
        # TEMPORARY VIDEO WRITER
        # -------------------------------------------------

        fourcc = cv2.VideoWriter_fourcc(*"MJPG")

        writer = cv2.VideoWriter(
            str(temporary_video_path),
            fourcc,
            fps,
            (width, height),
        )

        if not writer.isOpened():
            raise RuntimeError(
                "Unable to create temporary analysis video."
            )

        # -------------------------------------------------
        # ANALYSIS COUNTERS
        # -------------------------------------------------

        frame_number = 0

        peak_crowd = 0
        peak_queue = 0

        final_crowd = 0
        final_queue = 0
        final_level = "LOW"

        level_frames = {
            "LOW": 0,
            "MODERATE": 0,
            "HIGH": 0,
            "CRITICAL": 0,
        }

        progress_interval = max(
            1,
            int(round(fps)),
        )

        # -------------------------------------------------
        # INITIAL LIVE RESULT
        # -------------------------------------------------

        partial_result = {
            "analysis_id": analysis.id,
            "progress": {
                "phase": "processing",
                "percent": 0,
                "processed_frames": 0,
                "total_frames": total_frames,
            },
            "live_frame_url": (
                f"/api/v1/hospital-operations/"
                f"analyses/{analysis.id}/live-frame/"
            ),
            "crowd_statistics": {
                "peak_people": 0,
                "final_people": 0,
            },
            "queue_statistics": {
                "peak_waiting": 0,
                "final_waiting": 0,
            },
            "congestion": {
                "current_level": "LOW",
                "level_frame_counts": level_frames.copy(),
            },
        }

        save_progress(
            analysis,
            partial_result,
        )

        # -------------------------------------------------
        # PROCESS VIDEO FRAMES
        # -------------------------------------------------

        while True:

            success, frame = cap.read()

            if not success:
                break

            frame_number += 1

            # 1. Detect and track people.
            detections = detector.detect_and_track(frame)

            # 2. Crowd analysis.
            congestion = congestion_analyzer.analyze(
                detections,
                polygon,
            )

            crowd_people = congestion["people"]
            crowd_count = congestion["people_count"]

            # 3. Queue analysis.
            queue_people = queue_filter.update(
                detections,
                frame_number,
                fps,
            )

            queue_count = len(queue_people)

            # 4. Update statistics.
            peak_crowd = max(
                peak_crowd,
                crowd_count,
            )

            peak_queue = max(
                peak_queue,
                queue_count,
            )

            final_crowd = crowd_count
            final_queue = queue_count
            final_level = congestion["level"]

            level_frames[final_level] += 1

            # 5. Draw tracked people.
            output_frame = visualizer.draw(
                frame,
                crowd_people,
            )

            # 6. Draw queue boundary.
            cv2.polylines(
                output_frame,
                [polygon],
                True,
                (255, 200, 0),
                2,
            )

            # 7. Draw information overlay.
            overlay_lines = [
                f"PEOPLE INSIDE AREA: {crowd_count}",
                f"QUEUE WAITING: {queue_count}",
                f"PEAK CROWD: {peak_crowd}",
                f"CONGESTION: {final_level}",
                f"FRAME: {frame_number}/{total_frames}",
            ]

            for index, line in enumerate(overlay_lines):

                cv2.putText(
                    output_frame,
                    line,
                    (25, 35 + index * 30),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.75,
                    (255, 255, 255),
                    2,
                    cv2.LINE_AA,
                )

            # 8. Save annotated video frame.
            writer.write(output_frame)

            # 9. Update latest live JPEG.
            if frame_number % 2 == 0 or frame_number == 1:
                save_live_frame(
                    output_frame,
                    live_frame_path,
                )

            # 10. Publish live statistics once per second.
            if (
                frame_number % progress_interval == 0
                or frame_number == total_frames
            ):

                percentage = (
                    min(
                        99,
                        int(
                            frame_number
                            / total_frames
                            * 100
                        ),
                    )
                    if total_frames > 0
                    else 0
                )

                partial_result.update({
                    "progress": {
                        "phase": "processing",
                        "percent": percentage,
                        "processed_frames": frame_number,
                        "total_frames": total_frames,
                    },
                    "crowd_statistics": {
                        "peak_people": peak_crowd,
                        "final_people": final_crowd,
                    },
                    "queue_statistics": {
                        "peak_waiting": peak_queue,
                        "final_waiting": final_queue,
                    },
                    "congestion": {
                        "current_level": final_level,
                        "level_frame_counts": level_frames.copy(),
                    },
                })

                save_progress(
                    analysis,
                    partial_result,
                )

        # -------------------------------------------------
        # FINISH FRAME PROCESSING
        # -------------------------------------------------

        if frame_number == 0:
            raise ValueError(
                "No readable frames found in uploaded video."
            )

        writer.release()
        writer = None

        cap.release()

        # -------------------------------------------------
        # CONVERT TO BROWSER-COMPATIBLE H.264 MP4
        # -------------------------------------------------

        ffmpeg_path = shutil.which("ffmpeg")

        if not ffmpeg_path:
            raise RuntimeError(
                "FFmpeg was not found. Install FFmpeg and "
                "make sure it is available in PATH."
            )

        partial_result["progress"] = {
            "phase": "encoding",
            "percent": 99,
            "processed_frames": frame_number,
            "total_frames": total_frames,
        }

        save_progress(
            analysis,
            partial_result,
        )

        command = [
            ffmpeg_path,
            "-y",
            "-i",
            str(temporary_video_path),
            "-an",
            "-c:v",
            "libx264",
            "-preset",
            "ultrafast",
            "-crf",
            "23",
            "-pix_fmt",
            "yuv420p",
            "-movflags",
            "+faststart",
            str(output_path),
        ]

        conversion = subprocess.run(
            command,
            capture_output=True,
            text=True,
            timeout=1800,
        )

        if conversion.returncode != 0:
            raise RuntimeError(
                "H.264 video conversion failed: "
                + conversion.stderr[-2500:]
            )

        if (
            not output_path.exists()
            or output_path.stat().st_size == 0
        ):
            raise RuntimeError(
                "Final annotated MP4 was not created."
            )

        # -------------------------------------------------
        # FINAL RESULTS
        # -------------------------------------------------

        relative_media_path = (
            Path("hospital_operations")
            / "processed"
            / output_filename
        ).as_posix()

        processed_video_url = (
            settings.MEDIA_URL.rstrip("/")
            + "/"
            + relative_media_path
        )

        return {
            "analysis_id": analysis.id,

            "processed_video": processed_video_url,

            "live_frame_url": (
                f"/api/v1/hospital-operations/"
                f"analyses/{analysis.id}/live-frame/"
            ),

            "progress": {
                "phase": "completed",
                "percent": 100,
                "processed_frames": frame_number,
                "total_frames": total_frames,
            },

            "video_information": {
                "width": width,
                "height": height,
                "fps": round(float(fps), 2),
                "total_frames": total_frames,
                "processed_frames": frame_number,
                "duration_seconds": round(
                    frame_number / fps,
                    2,
                ),
                "codec": "H.264",
            },

            "crowd_statistics": {
                "peak_people": peak_crowd,
                "final_people": final_crowd,
            },

            "queue_statistics": {
                "peak_waiting": peak_queue,
                "final_waiting": final_queue,
                "minimum_stationary_seconds": 2.0,
            },

            "congestion": {
                "current_level": final_level,
                "level_frame_counts": level_frames,
                "thresholds": {
                    "moderate": 4,
                    "high": 8,
                    "critical": 13,
                    "note": (
                        "Initial demonstration thresholds; "
                        "not validated hospital safety limits."
                    ),
                },
            },

            "tracking": {
                "tracker": "Pure Python IoU",
                "person_id_format": "PERSON-001",
                "confidence_threshold": 0.35,
            },
        }

    finally:

        cap.release()

        if writer is not None:
            writer.release()

        if (
            temporary_video_path
            and temporary_video_path.exists()
        ):
            temporary_video_path.unlink()
