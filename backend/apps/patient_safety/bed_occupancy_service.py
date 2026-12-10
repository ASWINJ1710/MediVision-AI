
import sys
import cv2
import numpy as np
import subprocess

from pathlib import Path
from django.conf import settings


# Locate the existing YOLO26 bed occupancy engine
PROJECT_ROOT = Path(settings.BASE_DIR).parent

ENGINE_DIR = (
    PROJECT_ROOT
    / "ml_training"
    / "patient_safety"
    / "bed_occupancy"
)

if str(ENGINE_DIR) not in sys.path:
    sys.path.insert(0, str(ENGINE_DIR))

import bed_occupancy as engine


PANEL_WIDTH = 420
PANEL_COLOR = (28, 28, 28)
OVERLAP_THRESHOLD = 0.08


def reset_tracking():
    """Reset tracking IDs before processing a new video."""
    engine.tracks = {
        0: {},
        59: {}
    }

    engine.next_ids = {
        0: 1,
        59: 1
    }


def calculate_occupancy(beds, people):
    occupancy = []

    for bed in beds:
        bed_area = max(
            (bed["x2"] - bed["x1"])
            * (bed["y2"] - bed["y1"]),
            1
        )

        is_occupied = False

        for person in people:
            x1 = max(bed["x1"], person["x1"])
            y1 = max(bed["y1"], person["y1"])
            x2 = min(bed["x2"], person["x2"])
            y2 = min(bed["y2"], person["y2"])

            if x2 > x1 and y2 > y1:
                intersection = (x2 - x1) * (y2 - y1)
                overlap = intersection / bed_area

                if overlap >= OVERLAP_THRESHOLD:
                    is_occupied = True
                    break

        occupancy.append(is_occupied)

    return occupancy


def draw_text(
    panel,
    text,
    position,
    color=(240, 240, 240),
    scale=0.65,
    thickness=1
):
    cv2.putText(
        panel,
        str(text),
        position,
        cv2.FONT_HERSHEY_SIMPLEX,
        scale,
        color,
        thickness,
        cv2.LINE_AA
    )


def create_panel(height, beds, people, occupancy, frame_count):

    panel = np.full(
        (height, PANEL_WIDTH, 3),
        PANEL_COLOR,
        dtype=np.uint8
    )

    occupied_count = sum(occupancy)
    total_beds = len(beds)
    available_count = total_beds - occupied_count

    rate = (
        occupied_count / total_beds * 100
        if total_beds else 0
    )

    draw_text(panel, "MEDIVISION AI",
              (25, 42), (255, 255, 255), 0.9, 2)

    draw_text(panel, "BED OCCUPANCY ANALYTICS",
              (25, 75), (180, 200, 255), 0.55)

    cv2.line(
        panel,
        (25, 95),
        (PANEL_WIDTH - 25, 95),
        (90, 90, 90),
        1
    )

    draw_text(panel, "LIVE SUMMARY",
              (25, 130), (200, 200, 200), 0.65, 2)

    draw_text(panel, f"Total beds       : {total_beds}", (25, 170))

    draw_text(panel, f"Occupied beds    : {occupied_count}",
              (25, 210), (80, 220, 100))

    draw_text(panel, f"Available beds   : {available_count}",
              (25, 250), (255, 190, 70))

    draw_text(panel, f"People detected  : {len(people)}", (25, 290))

    cv2.line(
        panel,
        (25, 320),
        (PANEL_WIDTH - 25, 320),
        (90, 90, 90),
        1
    )

    draw_text(panel, "OCCUPANCY RATE",
              (25, 355), (200, 200, 200), 0.65, 2)

    draw_text(panel, f"{rate:.1f}%",
              (25, 405), (100, 220, 255), 1.3, 2)

    bar_x = 25
    bar_y = 430
    bar_width = PANEL_WIDTH - 50

    cv2.rectangle(
        panel,
        (bar_x, bar_y),
        (bar_x + bar_width, bar_y + 18),
        (75, 75, 75),
        -1
    )

    filled = int(bar_width * rate / 100)

    if filled > 0:
        cv2.rectangle(
            panel,
            (bar_x, bar_y),
            (bar_x + filled, bar_y + 18),
            (70, 190, 100),
            -1
        )

    cv2.line(
        panel,
        (25, 475),
        (PANEL_WIDTH - 25, 475),
        (90, 90, 90),
        1
    )

    draw_text(panel, "BED STATUS",
              (25, 510), (200, 200, 200), 0.65, 2)

    y = 550

    for bed, status in zip(beds, occupancy):
        status_text = "OCCUPIED" if status else "AVAILABLE"

        color = (
            (80, 220, 100)
            if status else (255, 190, 70)
        )

        draw_text(
            panel,
            f"Bed ID {bed['track_id']} : {status_text}",
            (25, y),
            color,
            0.55
        )

        y += 35

        if y > height - 100:
            break

    cv2.line(
        panel,
        (25, height - 75),
        (PANEL_WIDTH - 25, height - 75),
        (90, 90, 90),
        1
    )

    draw_text(
        panel,
        "VIDEO PROCESSING: ACTIVE",
        (25, height - 45),
        (80, 220, 100),
        0.5
    )

    draw_text(
        panel,
        f"Frame: {frame_count}",
        (25, height - 18),
        (190, 190, 190),
        0.45
    )

    return panel


def convert_to_browser_video(input_video, output_video):
    """Convert OpenCV MP4 into browser-compatible H.264 MP4."""

    command = [
        "ffmpeg",
        "-y",
        "-i", str(input_video),
        "-an",
        "-c:v", "libx264",
        "-preset", "veryfast",
        "-crf", "23",
        "-pix_fmt", "yuv420p",
        "-vf", "scale=trunc(iw/2)*2:trunc(ih/2)*2",
        "-movflags", "+faststart",
        str(output_video)
    ]

    try:
        subprocess.run(
            command,
            check=True,
            capture_output=True,
            text=True
        )

    except subprocess.CalledProcessError as error:
        raise RuntimeError(
            "FFmpeg video conversion failed:\n"
            + error.stderr[-3000:]
        ) from error

    if not output_video.exists() or output_video.stat().st_size == 0:
        raise RuntimeError("Converted video file was not created.")


def process_bed_occupancy_video(input_path, output_path):

    input_path = Path(input_path)
    output_path = Path(output_path)

    if not input_path.exists():
        raise FileNotFoundError(
            f"Input video not found: {input_path}"
        )

    output_path.parent.mkdir(parents=True, exist_ok=True)

    # Temporary OpenCV video
    temporary_video = output_path.with_name(
        output_path.stem + "_opencv.mp4"
    )

    if temporary_video.exists():
        temporary_video.unlink()

    reset_tracking()

    cap = cv2.VideoCapture(str(input_path))

    if not cap.isOpened():
        raise ValueError("Cannot open uploaded video")

    fps = cap.get(cv2.CAP_PROP_FPS) or 25
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

    if width <= 0 or height <= 0:
        cap.release()
        raise ValueError("Invalid video dimensions")

    output_width = width + PANEL_WIDTH

    writer = cv2.VideoWriter(
        str(temporary_video),
        cv2.VideoWriter_fourcc(*"mp4v"),
        fps,
        (output_width, height)
    )

    if not writer.isOpened():
        cap.release()
        raise ValueError("Cannot create temporary output video")

    frame_count = 0
    max_beds = 0
    max_occupied = 0
    max_people = 0

    latest_beds = []
    latest_occupancy = []

    try:
        while True:
            ret, frame = cap.read()

            if not ret:
                break

            objects = engine.detect_objects(frame)

            beds = [
                obj for obj in objects
                if obj["label"] == "Bed"
            ]

            people = [
                obj for obj in objects
                if obj["label"] == "Person"
            ]

            occupancy = calculate_occupancy(beds, people)

            max_beds = max(max_beds, len(beds))
            max_occupied = max(max_occupied, sum(occupancy))
            max_people = max(max_people, len(people))

            latest_beds = beds
            latest_occupancy = occupancy

            for obj in objects:
                x1, y1 = obj["x1"], obj["y1"]
                x2, y2 = obj["x2"], obj["y2"]

                color = (
                    (255, 150, 40)
                    if obj["label"] == "Bed"
                    else (60, 220, 80)
                )

                cv2.rectangle(
                    frame,
                    (x1, y1),
                    (x2, y2),
                    color,
                    2
                )

                label = (
                    f'{obj["label"]} ID:{obj["track_id"]}'
                )

                cv2.putText(
                    frame,
                    label,
                    (x1, max(22, y1 - 8)),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.55,
                    color,
                    2
                )

            panel = create_panel(
                height,
                beds,
                people,
                occupancy,
                frame_count
            )

            writer.write(cv2.hconcat([frame, panel]))

            frame_count += 1

    finally:
        cap.release()
        writer.release()

    if frame_count == 0:
        raise ValueError("No frames could be processed")

    # Convert temporary video to H.264 for browser playback
    convert_to_browser_video(
        temporary_video,
        output_path
    )

    # Remove temporary OpenCV video after successful conversion
    if temporary_video.exists():
        temporary_video.unlink()

    final_occupied = sum(latest_occupancy)
    final_total = len(latest_beds)

    return {
        "total_frames": frame_count,
        "total_beds": final_total,
        "occupied_beds": final_occupied,
        "available_beds": final_total - final_occupied,
        "occupancy_rate": round(
            final_occupied / final_total * 100, 2
        ) if final_total else 0,
        "people_detected": max_people,
        "maximum_beds_detected": max_beds,
        "maximum_occupied_beds": max_occupied,
        "output_video": str(output_path)
    }
