
import cv2
import numpy as np
from pathlib import Path
from bed_occupancy import detect_objects

BASE_DIR = Path(__file__).resolve().parent

VIDEO_PATH = BASE_DIR / "videos" / "ward_test.mp4"
OUTPUT_PATH = BASE_DIR / "videos" / "bed_occupancy_analysis.mp4"

PANEL_WIDTH = 420
PANEL_COLOR = (28, 28, 28)


def calculate_occupancy(beds, people):
    occupancy = []

    for bed in beds:
        bed_area = max(
            (bed["x2"] - bed["x1"]) *
            (bed["y2"] - bed["y1"]),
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

                if overlap >= 0.08:
                    is_occupied = True
                    break

        occupancy.append(is_occupied)

    return occupancy


def draw_text(panel, text, position, color=(240, 240, 240),
              scale=0.65, thickness=1):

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
        if total_beds > 0 else 0
    )

    draw_text(
        panel, "MEDIVISION AI",
        (25, 42), (255, 255, 255), 0.9, 2
    )

    draw_text(
        panel, "BED OCCUPANCY ANALYTICS",
        (25, 75), (180, 200, 255), 0.55
    )

    cv2.line(
        panel, (25, 95), (PANEL_WIDTH - 25, 95),
        (90, 90, 90), 1
    )

    draw_text(
        panel, "LIVE SUMMARY",
        (25, 130), (200, 200, 200), 0.65, 2
    )

    draw_text(panel, f"Total beds       : {total_beds}", (25, 170))

    draw_text(
        panel, f"Occupied beds    : {occupied_count}",
        (25, 210), (80, 220, 100)
    )

    draw_text(
        panel, f"Available beds   : {available_count}",
        (25, 250), (255, 190, 70)
    )

    draw_text(
        panel, f"People detected  : {len(people)}",
        (25, 290)
    )

    cv2.line(
        panel, (25, 320), (PANEL_WIDTH - 25, 320),
        (90, 90, 90), 1
    )

    draw_text(
        panel, "OCCUPANCY RATE",
        (25, 355), (200, 200, 200), 0.65, 2
    )

    draw_text(
        panel, f"{rate:.1f}%",
        (25, 405), (100, 220, 255), 1.3, 2
    )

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
        panel, (25, 475), (PANEL_WIDTH - 25, 475),
        (90, 90, 90), 1
    )

    draw_text(
        panel, "BED STATUS",
        (25, 510), (200, 200, 200), 0.65, 2
    )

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
        panel, "VIDEO PROCESSING: ACTIVE",
        (25, height - 45), (80, 220, 100), 0.5
    )

    draw_text(
        panel, f"Frame: {frame_count}",
        (25, height - 18), (190, 190, 190), 0.45
    )

    return panel


def main():

    cap = cv2.VideoCapture(str(VIDEO_PATH))

    if not cap.isOpened():
        raise SystemExit(f"Cannot open video: {VIDEO_PATH}")

    fps = cap.get(cv2.CAP_PROP_FPS) or 25
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

    output_width = width + PANEL_WIDTH

    writer = cv2.VideoWriter(
        str(OUTPUT_PATH),
        cv2.VideoWriter_fourcc(*"mp4v"),
        fps,
        (output_width, height)
    )

    if not writer.isOpened():
        cap.release()
        raise SystemExit("Cannot create output video")

    frame_count = 0

    print("Starting MediVision Bed Occupancy Analysis...")

    while True:

        ret, frame = cap.read()

        if not ret:
            break

        objects = detect_objects(frame)

        beds = [
            obj for obj in objects
            if obj["label"] == "Bed"
        ]

        people = [
            obj for obj in objects
            if obj["label"] == "Person"
        ]

        occupancy = calculate_occupancy(beds, people)

        # Draw detection boxes and tracking IDs
        for obj in objects:

            x1, y1 = obj["x1"], obj["y1"]
            x2, y2 = obj["x2"], obj["y2"]

            if obj["label"] == "Bed":
                color = (255, 150, 40)
            else:
                color = (60, 220, 80)

            cv2.rectangle(
                frame, (x1, y1), (x2, y2), color, 2
            )

            label = f'{obj["label"]} ID:{obj["track_id"]}'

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

        combined = cv2.hconcat([frame, panel])

        writer.write(combined)

        frame_count += 1

        if frame_count % 100 == 0:
            print(f"Processed {frame_count} frames")

    cap.release()
    writer.release()

    print("\nAnalysis completed!")
    print("Total frames:", frame_count)
    print("Output:", OUTPUT_PATH)


if __name__ == "__main__":
    main()
