
import shutil
import subprocess
from pathlib import Path

import cv2
import numpy as np
import torch

from django.conf import settings
from ultralytics import YOLO


# =========================================================
# MODEL CONFIGURATION
# =========================================================

MODEL_PATH = (
    Path(__file__).resolve().parent.parent
    / "models"
    / "fire_smoke"
    / "best.pt"
)

IMAGE_SIZE = 640
CONFIDENCE_THRESHOLD = 0.25
IOU_THRESHOLD = 0.45
TRACK_MATCH_THRESHOLD = 0.25

MODEL_NAMES = {
    0: "smoke",
    1: "fire",
}

MODEL_COLORS = {
    "fire": (0, 0, 255),
    "smoke": (0, 165, 255),
}


# =========================================================
# PURE PYTHON IOU TRACKER
# =========================================================

class IoUTracker:

    def __init__(self, max_age=30, match_threshold=0.25):
        self.max_age = max_age
        self.match_threshold = match_threshold
        self.tracks = {}
        self.next_ids = {
            "fire": 0,
            "smoke": 0,
        }

    @staticmethod
    def calculate_iou(box_a, box_b):

        ax1, ay1, ax2, ay2 = box_a
        bx1, by1, bx2, by2 = box_b

        x1 = max(ax1, bx1)
        y1 = max(ay1, by1)
        x2 = min(ax2, bx2)
        y2 = min(ay2, by2)

        intersection = max(0, x2 - x1) * max(0, y2 - y1)

        area_a = max(0, ax2 - ax1) * max(0, ay2 - ay1)
        area_b = max(0, bx2 - bx1) * max(0, by2 - by1)

        union = area_a + area_b - intersection

        if union <= 0:
            return 0.0

        return intersection / union

    def update(self, detections):

        for track in self.tracks.values():
            track["missed"] += 1

        candidates = []

        for detection_index, detection in enumerate(detections):

            for track_id, track in self.tracks.items():

                if track["label"] != detection["label"]:
                    continue

                overlap = self.calculate_iou(
                    track["box"],
                    detection["box"],
                )

                if overlap >= self.match_threshold:
                    candidates.append(
                        (overlap, track_id, detection_index)
                    )

        candidates.sort(reverse=True)

        matched_tracks = set()
        matched_detections = set()

        assignments = {}

        for overlap, track_id, detection_index in candidates:

            if track_id in matched_tracks:
                continue

            if detection_index in matched_detections:
                continue

            matched_tracks.add(track_id)
            matched_detections.add(detection_index)

            detection = detections[detection_index]

            self.tracks[track_id]["box"] = detection["box"]
            self.tracks[track_id]["missed"] = 0

            assignments[detection_index] = track_id

        for detection_index, detection in enumerate(detections):

            if detection_index in matched_detections:
                continue

            label = detection["label"]

            self.next_ids[label] += 1

            if label == "fire":
                track_id = f"FIRE-{self.next_ids[label]:03d}"
            else:
                track_id = f"SMOKE-{self.next_ids[label]:03d}"

            self.tracks[track_id] = {
                "label": label,
                "box": detection["box"],
                "missed": 0,
            }

            assignments[detection_index] = track_id

        expired = [
            track_id
            for track_id, track in self.tracks.items()
            if track["missed"] > self.max_age
        ]

        for track_id in expired:
            del self.tracks[track_id]

        return assignments


# =========================================================
# DATABASE PROGRESS
# =========================================================

def save_progress(analysis, result):

    analysis.result = result

    analysis.save(
        update_fields=["result", "updated_at"]
    )


# =========================================================
# VIDEO HELPERS
# =========================================================

def format_timestamp(seconds):

    minutes = int(seconds // 60)
    remaining_seconds = int(seconds % 60)

    return f"{minutes:02d}:{remaining_seconds:02d}"


# =========================================================
# MAIN FIRE AND SMOKE PROCESSING
# =========================================================

def process_fire_smoke_video(analysis):

    video_path = Path(analysis.video.path)

    if not video_path.exists():
        raise FileNotFoundError(
            "Uploaded video was not found."
        )

    if not MODEL_PATH.exists():
        raise FileNotFoundError(
            f"Fire and smoke model not found: {MODEL_PATH}"
        )

    use_gpu = torch.cuda.is_available()
    device = 0 if use_gpu else "cpu"
    use_half = bool(use_gpu)

    model = YOLO(str(MODEL_PATH))

    cap = cv2.VideoCapture(str(video_path))

    if not cap.isOpened():
        raise ValueError(
            "Unable to open the uploaded video."
        )

    writer = None
    temporary_video_path = None

    try:

        # -------------------------------------------------
        # VIDEO INFORMATION
        # -------------------------------------------------

        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

        fps = cap.get(cv2.CAP_PROP_FPS)

        if not np.isfinite(fps) or fps <= 0:
            fps = 25.0

        total_frames = int(
            cap.get(cv2.CAP_PROP_FRAME_COUNT)
        )

        if width <= 0 or height <= 0:
            raise ValueError(
                "Invalid uploaded video dimensions."
            )

        # -------------------------------------------------
        # OUTPUT DIRECTORIES
        # -------------------------------------------------

        output_dir = (
            Path(settings.MEDIA_ROOT)
            / "hospital_operations"
            / "processed"
        )

        output_dir.mkdir(
            parents=True,
            exist_ok=True,
        )

        output_filename = (
            f"analysis_{analysis.id}_fire_smoke.mp4"
        )

        output_path = output_dir / output_filename

        temporary_video_path = (
            output_dir
            / f"analysis_{analysis.id}_fire_smoke_temp.avi"
        )

        # -------------------------------------------------
        # VIDEO WRITER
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
                "Unable to create temporary video."
            )

        # -------------------------------------------------
        # TRACKER
        # -------------------------------------------------

        tracker = IoUTracker(
            max_age=max(10, int(fps * 1.5)),
            match_threshold=TRACK_MATCH_THRESHOLD,
        )

        # -------------------------------------------------
        # STATISTICS
        # -------------------------------------------------

        frame_number = 0

        fire_count = 0
        smoke_count = 0

        peak_fire = 0
        peak_smoke = 0

        unique_fire_tracks = set()
        unique_smoke_tracks = set()

        events = []
        event_tracks = set()

        progress_interval = max(1, int(round(fps)))

        partial_result = {
            "analysis_id": analysis.id,

            "progress": {
                "phase": "processing",
                "percent": 0,
                "processed_frames": 0,
                "total_frames": total_frames,
            },

            "detection_statistics": {
                "fire": 0,
                "smoke": 0,
            },

            "tracking_statistics": {
                "unique_fire_tracks": 0,
                "unique_smoke_tracks": 0,
            },

            "alerts": [],
        }

        save_progress(analysis, partial_result)

        # -------------------------------------------------
        # PROCESS VIDEO
        # -------------------------------------------------

        while True:

            success, frame = cap.read()

            if not success:
                break

            frame_number += 1

            timestamp = frame_number / fps

            # ---------------------------------------------
            # YOLO DETECTION (NO BYTE TRACK)
            # ---------------------------------------------

            results = model.predict(
                frame,
                imgsz=IMAGE_SIZE,
                conf=CONFIDENCE_THRESHOLD,
                iou=IOU_THRESHOLD,
                device=device,
                half=use_half,
                verbose=False,
            )

            result = results[0]

            current_fire = 0
            current_smoke = 0

            output_frame = frame.copy()

            detections = []

            # ---------------------------------------------
            # READ YOLO DETECTIONS
            # ---------------------------------------------

            if result.boxes is not None and len(result.boxes) > 0:

                xyxy = result.boxes.xyxy.cpu().numpy()
                confidences = result.boxes.conf.cpu().numpy()
                classes = result.boxes.cls.cpu().numpy()

                for box, confidence, class_id in zip(
                    xyxy,
                    confidences,
                    classes,
                ):

                    class_id = int(class_id)

                    if class_id not in MODEL_NAMES:
                        continue

                    label = MODEL_NAMES[class_id]

                    detections.append({
                        "box": tuple(map(float, box)),
                        "confidence": float(confidence),
                        "label": label,
                    })

            # ---------------------------------------------
            # UPDATE PURE PYTHON TRACKER
            # ---------------------------------------------

            assignments = tracker.update(detections)

            # ---------------------------------------------
            # DRAW DETECTIONS AND CREATE ALERTS
            # ---------------------------------------------

            for detection_index, detection in enumerate(detections):

                label = detection["label"]
                confidence = detection["confidence"]
                box = detection["box"]

                tracking_id = assignments[detection_index]

                if label == "fire":
                    current_fire += 1
                    unique_fire_tracks.add(tracking_id)
                else:
                    current_smoke += 1
                    unique_smoke_tracks.add(tracking_id)

                # One alert per unique tracked object.
                if tracking_id not in event_tracks:

                    event_tracks.add(tracking_id)

                    events.append({
                        "event_id": f"EVENT-{len(events) + 1:03d}",
                        "type": label.upper(),
                        "tracking_id": tracking_id,
                        "confidence": round(confidence, 4),
                        "frame": frame_number,
                        "timestamp_seconds": round(timestamp, 2),
                        "timestamp": format_timestamp(timestamp),
                        "severity": (
                            "CRITICAL"
                            if label == "fire"
                            else "WARNING"
                        ),
                    })

                # Draw bounding box.
                x1, y1, x2, y2 = map(int, box)

                color = MODEL_COLORS[label]

                cv2.rectangle(
                    output_frame,
                    (x1, y1),
                    (x2, y2),
                    color,
                    2,
                )

                box_label = (
                    f"{label.upper()} | "
                    f"{tracking_id} | "
                    f"{confidence:.2f}"
                )

                cv2.putText(
                    output_frame,
                    box_label,
                    (x1, max(22, y1 - 8)),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.55,
                    color,
                    2,
                    cv2.LINE_AA,
                )

            # ---------------------------------------------
            # UPDATE STATISTICS
            # ---------------------------------------------

            fire_count = current_fire
            smoke_count = current_smoke

            peak_fire = max(peak_fire, current_fire)
            peak_smoke = max(peak_smoke, current_smoke)

            # ---------------------------------------------
            # INFORMATION OVERLAY
            # ---------------------------------------------

            overlay_lines = [
                f"FIRE DETECTED: {fire_count}",
                f"SMOKE DETECTED: {smoke_count}",
                f"UNIQUE FIRE TRACKS: {len(unique_fire_tracks)}",
                f"UNIQUE SMOKE TRACKS: {len(unique_smoke_tracks)}",
                f"FRAME: {frame_number}/{total_frames}",
            ]

            for index, line in enumerate(overlay_lines):

                cv2.putText(
                    output_frame,
                    line,
                    (20, 35 + index * 28),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.65,
                    (255, 255, 255),
                    2,
                    cv2.LINE_AA,
                )

            writer.write(output_frame)

            # ---------------------------------------------
            # SAVE PROCESSING PROGRESS
            # ---------------------------------------------

            if (
                frame_number % progress_interval == 0
                or frame_number == total_frames
            ):

                percentage = (
                    min(
                        99,
                        int(frame_number / total_frames * 100),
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

                    "detection_statistics": {
                        "current_fire": fire_count,
                        "current_smoke": smoke_count,
                        "peak_fire": peak_fire,
                        "peak_smoke": peak_smoke,
                    },

                    "tracking_statistics": {
                        "unique_fire_tracks": len(unique_fire_tracks),
                        "unique_smoke_tracks": len(unique_smoke_tracks),
                    },

                    "alerts": events.copy(),
                })

                save_progress(analysis, partial_result)

        # -------------------------------------------------
        # FINISH VIDEO
        # -------------------------------------------------

        if frame_number == 0:
            raise ValueError(
                "No readable frames found in uploaded video."
            )

        writer.release()
        writer = None

        cap.release()

        # -------------------------------------------------
        # CONVERT TO H.264 MP4
        # -------------------------------------------------

        ffmpeg_path = shutil.which("ffmpeg")

        if not ffmpeg_path:
            raise RuntimeError(
                "FFmpeg was not found in PATH."
            )

        partial_result["progress"] = {
            "phase": "encoding",
            "percent": 99,
            "processed_frames": frame_number,
            "total_frames": total_frames,
        }

        save_progress(analysis, partial_result)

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
                "Video conversion failed: "
                + conversion.stderr[-2500:]
            )

        if (
            not output_path.exists()
            or output_path.stat().st_size == 0
        ):
            raise RuntimeError(
                "Processed MP4 was not created."
            )

        # -------------------------------------------------
        # FINAL RESULT
        # -------------------------------------------------

        relative_path = (
            Path("hospital_operations")
            / "processed"
            / output_filename
        ).as_posix()

        processed_video_url = (
            settings.MEDIA_URL.rstrip("/")
            + "/"
            + relative_path
        )

        return {

            "analysis_id": analysis.id,

            "processed_video": processed_video_url,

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
                "duration_seconds": round(frame_number / fps, 2),
                "codec": "H.264",
            },

            "detection_statistics": {
                "peak_fire": peak_fire,
                "peak_smoke": peak_smoke,
                "final_fire": fire_count,
                "final_smoke": smoke_count,
            },

            "tracking_statistics": {
                "unique_fire_tracks": len(unique_fire_tracks),
                "unique_smoke_tracks": len(unique_smoke_tracks),
            },

            "alerts": events,

            "tracking": {
                "tracker": "Pure Python IoU Tracker",
                "fire_id_format": "FIRE-001",
                "smoke_id_format": "SMOKE-001",
                "matching_threshold": TRACK_MATCH_THRESHOLD,
            },

            "performance": {
                "device": (
                    torch.cuda.get_device_name(0)
                    if use_gpu
                    else "CPU"
                ),
                "half_precision": use_half,
                "image_size": IMAGE_SIZE,
            },

            "safety_note": (
                "AI detection is an assistance feature and "
                "does not replace certified fire alarms, "
                "smoke detectors or emergency procedures."
            ),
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
