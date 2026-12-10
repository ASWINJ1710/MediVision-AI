
import cv2
import math
import numpy as np
from pathlib import Path
from ultralytics import YOLO


# ==================================================
# CONFIGURATION
# ==================================================

BASE_DIR = Path(__file__).resolve().parent

MODEL_PATH = (
    BASE_DIR.parent
    / "bed_occupancy"
    / "yolo26n.pt"
)

VIDEO_PATH = BASE_DIR / "videos" / "input.mp4"
OUTPUT_PATH = BASE_DIR / "outputs" / "wandering_output.mp4"

CONFIDENCE = 0.25

TRACK_DISTANCE = 120
TRACK_MAX_MISSED = 20

# Require consecutive outside-zone frames before alerting.
ALERT_CONFIRMATION_FRAMES = 5

# Normalized safe-zone coordinates.
# These currently define a demonstration zone covering 80% of the frame.
SAFE_ZONE = [
    (0.10, 0.10),
    (0.90, 0.10),
    (0.90, 0.90),
    (0.10, 0.90),
]

# Independent tracking state for this module.
tracks = {}
next_track_id = 1


# ==================================================
# MODEL
# ==================================================

print("Patient Wandering Detection")
print("-" * 45)

if not MODEL_PATH.exists():
    raise FileNotFoundError(f"Model not found: {MODEL_PATH}")

model = YOLO(str(MODEL_PATH))

print("YOLO26 model loaded successfully.")


# ==================================================
# CUSTOM TRACKER - NO BYTE TRACK / LAP REQUIRED
# ==================================================

def calculate_iou(box1, box2):

    x1 = max(box1[0], box2[0])
    y1 = max(box1[1], box2[1])
    x2 = min(box1[2], box2[2])
    y2 = min(box1[3], box2[3])

    intersection = max(0, x2 - x1) * max(0, y2 - y1)

    area1 = max(0, box1[2] - box1[0]) * max(
        0, box1[3] - box1[1]
    )

    area2 = max(0, box2[2] - box2[0]) * max(
        0, box2[3] - box2[1]
    )

    union = area1 + area2 - intersection

    return intersection / union if union > 0 else 0


def update_tracks(detections):

    global tracks, next_track_id

    assigned_tracks = set()

    for detection in detections:

        cx, cy = detection["center"]

        best_id = None
        best_score = 0

        for track_id, track in tracks.items():

            if track_id in assigned_tracks:
                continue

            old_cx, old_cy = track["center"]

            distance = math.dist(
                (cx, cy),
                (old_cx, old_cy)
            )

            iou = calculate_iou(
                detection["box"],
                track["box"]
            )

            if distance < TRACK_DISTANCE and (
                iou > 0.05 or distance < 55
            ):

                score = iou + (
                    1 - distance / TRACK_DISTANCE
                ) * 0.4

                if score > best_score:
                    best_score = score
                    best_id = track_id

        if best_id is None:

            best_id = next_track_id
            next_track_id += 1

            tracks[best_id] = {
                "box": detection["box"],
                "center": detection["center"],
                "missed": 0,
                "outside_frames": 0,
                "alerted": False,
            }

        track = tracks[best_id]

        track["box"] = detection["box"]
        track["center"] = detection["center"]
        track["missed"] = 0

        detection["track_id"] = best_id

        assigned_tracks.add(best_id)

    # Remove tracks that have disappeared.
    for track_id in list(tracks.keys()):

        if track_id not in assigned_tracks:
            tracks[track_id]["missed"] += 1

        if tracks[track_id]["missed"] > TRACK_MAX_MISSED:
            del tracks[track_id]

    return detections


# ==================================================
# SAFE ZONE
# ==================================================

def get_safe_zone(width, height):

    points = [
        (int(x * width), int(y * height))
        for x, y in SAFE_ZONE
    ]

    return np.array(points, dtype=np.int32)


def is_inside_safe_zone(point, polygon):

    result = cv2.pointPolygonTest(
        polygon,
        (float(point[0]), float(point[1])),
        False
    )

    return result >= 0


# ==================================================
# DETECTION
# ==================================================

def detect_people(frame):

    results = model.predict(
        frame,
        classes=[0],
        conf=CONFIDENCE,
        verbose=False
    )

    detections = []

    for result in results:

        if result.boxes is None:
            continue

        for box in result.boxes:

            coordinates = box.xyxy[0].cpu().numpy()

            x1, y1, x2, y2 = map(
                int,
                coordinates
            )

            confidence = float(
                box.conf[0].cpu().item()
            )

            # Bottom-center point is more useful for
            # checking whether a person crossed a zone.
            foot_x = (x1 + x2) // 2
            foot_y = y2

            detections.append({
                "box": (x1, y1, x2, y2),
                "center": (foot_x, foot_y),
                "confidence": confidence,
            })

    return detections


# ==================================================
# VIDEO PROCESSING
# ==================================================

def process_video(input_path=VIDEO_PATH, output_path=OUTPUT_PATH):

    global tracks, next_track_id

    tracks = {}
    next_track_id = 1

    input_path = Path(input_path)
    output_path = Path(output_path)

    if not input_path.exists():
        raise FileNotFoundError(
            f"Input video not found: {input_path}"
        )

    output_path.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    cap = cv2.VideoCapture(str(input_path))

    if not cap.isOpened():
        raise RuntimeError("Unable to open input video.")

    fps = cap.get(cv2.CAP_PROP_FPS)

    if fps <= 0:
        fps = 25.0

    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

    total_frames = int(
        cap.get(cv2.CAP_PROP_FRAME_COUNT)
    )

    writer = cv2.VideoWriter(
        str(output_path),
        cv2.VideoWriter_fourcc(*"mp4v"),
        fps,
        (width, height)
    )

    if not writer.isOpened():
        cap.release()
        raise RuntimeError("Unable to create output video.")

    polygon = get_safe_zone(width, height)

    frame_count = 0
    alert_frames = 0
    unique_alerted_ids = set()

    print(f"Input: {input_path}")
    print(f"Resolution: {width} x {height}")
    print(f"Total frames: {total_frames}")
    print("Custom tracking initialized.")
    print("Processing started...")

    try:

        while True:

            success, frame = cap.read()

            if not success:
                break

            frame_count += 1

            detections = detect_people(frame)

            detections = update_tracks(detections)

            cv2.polylines(
                frame,
                [polygon],
                True,
                (0, 255, 0),
                2
            )

            cv2.putText(
                frame,
                "DESIGNATED SAFE ZONE",
                (polygon[0][0] + 10, polygon[0][1] + 25),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.6,
                (0, 255, 0),
                2
            )

            outside_count = 0

            for detection in detections:

                x1, y1, x2, y2 = detection["box"]

                track_id = detection["track_id"]

                foot_x, foot_y = detection["center"]

                track = tracks[track_id]

                inside = is_inside_safe_zone(
                    (foot_x, foot_y),
                    polygon
                )

                if inside:

                    track["outside_frames"] = 0
                    track["alerted"] = False

                    color = (0, 255, 0)
                    label = f"Patient {track_id}"

                else:

                    track["outside_frames"] += 1

                    if (
                        track["outside_frames"]
                        >= ALERT_CONFIRMATION_FRAMES
                    ):

                        track["alerted"] = True

                    if track["alerted"]:

                        color = (0, 0, 255)
                        label = f"WANDERING ALERT - ID {track_id}"

                        outside_count += 1
                        unique_alerted_ids.add(track_id)

                    else:

                        color = (0, 165, 255)
                        label = f"Outside zone - ID {track_id}"

                cv2.rectangle(
                    frame,
                    (x1, y1),
                    (x2, y2),
                    color,
                    2
                )

                cv2.circle(
                    frame,
                    (foot_x, foot_y),
                    5,
                    color,
                    -1
                )

                cv2.putText(
                    frame,
                    label,
                    (x1, max(25, y1 - 10)),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.55,
                    color,
                    2
                )

            # Status banner.
            if outside_count > 0:

                alert_frames += 1

                banner_color = (0, 0, 180)

                banner_text = (
                    f"WARNING: {outside_count} WANDERING ALERT(S)"
                )

            else:

                banner_color = (0, 100, 0)

                banner_text = "SAFE ZONE MONITORING ACTIVE"

            cv2.rectangle(
                frame,
                (0, 0),
                (width, 45),
                banner_color,
                -1
            )

            cv2.putText(
                frame,
                banner_text,
                (12, 30),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7,
                (255, 255, 255),
                2
            )

            writer.write(frame)

            if frame_count % 100 == 0:

                print(
                    f"Processed {frame_count}/{total_frames} frames"
                )

    finally:

        cap.release()
        writer.release()

    print("\nProcessing completed.")
    print(f"Frames processed: {frame_count}")
    print(f"Frames with confirmed alerts: {alert_frames}")
    print(f"Unique alerted track IDs: {len(unique_alerted_ids)}")
    print(f"Output saved: {output_path}")

    return {
        "total_frames": frame_count,
        "fps": fps,
        "width": width,
        "height": height,
        "alert_frames": alert_frames,
        "unique_alerted_ids": len(unique_alerted_ids),
        "output_video": str(output_path),
    }


# ==================================================
# RUN
# ==================================================

if __name__ == "__main__":

    result = process_video()

    print("\nAnalysis Summary:")

    for key, value in result.items():
        print(f"{key}: {value}")
