
import cv2
import math
import numpy as np
from pathlib import Path
from collections import deque, Counter
from ultralytics import YOLO

# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent

MODEL_PATH = BASE_DIR / "yolo26n-pose.pt"
VIDEO_PATH = BASE_DIR / "videos" / "input.mp4"
OUTPUT_PATH = BASE_DIR / "videos" / "activity_output.mp4"

CONFIDENCE = 0.35
KEYPOINT_CONFIDENCE = 0.25

TRACK_DISTANCE = 120
TRACK_MAX_MISSED = 12

model = YOLO(str(MODEL_PATH))

# --------------------------------------------------
# PERSON TRACKING
# --------------------------------------------------

tracks = {}
next_track_id = 1


def calculate_iou(box1, box2):

    x1 = max(box1[0], box2[0])
    y1 = max(box1[1], box2[1])
    x2 = min(box1[2], box2[2])
    y2 = min(box1[3], box2[3])

    intersection = max(0, x2 - x1) * max(0, y2 - y1)

    area1 = max(0, box1[2] - box1[0]) * max(0, box1[3] - box1[1])
    area2 = max(0, box2[2] - box2[0]) * max(0, box2[3] - box2[1])

    union = area1 + area2 - intersection

    return intersection / union if union > 0 else 0


def update_tracks(detections):

    global tracks, next_track_id

    assigned = set()

    for detection in detections:

        best_id = None
        best_score = 0

        cx, cy = detection["center"]

        for track_id, track in tracks.items():

            if track_id in assigned:
                continue

            old_cx, old_cy = track["centers"][-1]

            distance = math.dist((cx, cy), (old_cx, old_cy))
            iou = calculate_iou(detection["box"], track["box"])

            if distance < TRACK_DISTANCE and (iou > 0.05 or distance < 55):

                score = iou + (1 - distance / TRACK_DISTANCE) * 0.4

                if score > best_score:
                    best_score = score
                    best_id = track_id

        if best_id is None:

            best_id = next_track_id
            next_track_id += 1

            tracks[best_id] = {
                "centers": deque(maxlen=30),
                "ankles": deque(maxlen=30),
                "labels": deque(maxlen=7),
                "box": detection["box"],
                "missed": 0
            }

        track = tracks[best_id]

        track["centers"].append(detection["center"])
        track["ankles"].append(detection["ankles"])
        track["box"] = detection["box"]
        track["missed"] = 0

        assigned.add(best_id)
        detection["track_id"] = best_id

    for track_id in list(tracks.keys()):

        if track_id not in assigned:
            tracks[track_id]["missed"] += 1

        if tracks[track_id]["missed"] > TRACK_MAX_MISSED:
            del tracks[track_id]

    return detections


# --------------------------------------------------
# KEYPOINT UTILITIES
# --------------------------------------------------

def get_point(keypoints, index):

    x, y, confidence = keypoints[index]

    if confidence < KEYPOINT_CONFIDENCE:
        return None

    return np.array([x, y], dtype=float)


def calculate_angle(a, b, c):

    if a is None or b is None or c is None:
        return None

    ba = a - b
    bc = c - b

    denominator = np.linalg.norm(ba) * np.linalg.norm(bc)

    if denominator == 0:
        return None

    cosine = np.dot(ba, bc) / denominator
    cosine = np.clip(cosine, -1, 1)

    return math.degrees(math.acos(cosine))


# --------------------------------------------------
# ACTIVITY CLASSIFICATION
# --------------------------------------------------

def classify_activity(box, keypoints, track):

    x1, y1, x2, y2 = box

    width = max(1, x2 - x1)
    height = max(1, y2 - y1)

    aspect_ratio = width / height

    left_shoulder = get_point(keypoints, 5)
    right_shoulder = get_point(keypoints, 6)

    left_hip = get_point(keypoints, 11)
    right_hip = get_point(keypoints, 12)

    left_knee = get_point(keypoints, 13)
    right_knee = get_point(keypoints, 14)

    left_ankle = get_point(keypoints, 15)
    right_ankle = get_point(keypoints, 16)

    shoulders = [
        p for p in [left_shoulder, right_shoulder]
        if p is not None
    ]

    hips = [
        p for p in [left_hip, right_hip]
        if p is not None
    ]

    if not shoulders or not hips:
        return "Unknown"

    shoulder_center = np.mean(shoulders, axis=0)
    hip_center = np.mean(hips, axis=0)

    dx = abs(shoulder_center[0] - hip_center[0])
    dy = abs(shoulder_center[1] - hip_center[1])

    torso_angle = math.degrees(math.atan2(dx, max(dy, 1)))

    # 1. LYING DOWN

    if aspect_ratio > 1.15 or torso_angle > 55:
        return "Lying Down"

    # 2. SITTING

    knee_angles = []

    for hip, knee, ankle in [
        (left_hip, left_knee, left_ankle),
        (right_hip, right_knee, right_ankle)
    ]:

        angle = calculate_angle(hip, knee, ankle)

        if angle is not None:
            knee_angles.append(angle)

    if knee_angles:

        average_knee_angle = np.mean(knee_angles)

        if average_knee_angle < 145 and torso_angle < 45:
            return "Sitting"

    # Sitting fallback when legs are partly hidden

    if aspect_ratio > 0.55 and torso_angle < 45:
        return "Sitting"

    # 3. WALKING - IMPROVED MOVEMENT ANALYSIS

    centers = list(track["centers"])
    ankle_history = list(track["ankles"])

    if len(centers) >= 15:

        center_points = np.array(centers, dtype=float)

        person_height = max(1, height)

        # Total body movement across consecutive frames

        movements = np.diff(center_points, axis=0)

        step_distances = np.linalg.norm(movements, axis=1)

        total_movement = (
            np.sum(step_distances) / person_height
        )

        # Overall movement from first to last frame

        net_movement = (
            np.linalg.norm(center_points[-1] - center_points[0])
            / person_height
        )

        # Analyse left and right ankle movement

        ankle_ranges = []

        for side in [0, 1]:

            side_points = [
                pair[side]
                for pair in ankle_history
                if pair[side] is not None
            ]

            if len(side_points) >= 8:

                side_points = np.array(side_points)

                horizontal_range = (
                    np.ptp(side_points[:, 0]) / person_height
                )

                vertical_range = (
                    np.ptp(side_points[:, 1]) / person_height
                )

                ankle_ranges.append(
                    horizontal_range + vertical_range
                )

        ankle_movement = (
            np.mean(ankle_ranges) if ankle_ranges else 0
        )

        # Walking decision

        if (
            total_movement > 0.12
            and (
                net_movement > 0.025
                or ankle_movement > 0.06
            )
        ):
            return "Walking"

    # 4. STANDING

    return "Standing"


# --------------------------------------------------
# VIDEO PROCESSING
# --------------------------------------------------

def process_video(input_path=VIDEO_PATH, output_path=OUTPUT_PATH):

    global tracks, next_track_id

    tracks = {}
    next_track_id = 1

    input_path = Path(input_path)
    output_path = Path(output_path)

    if not input_path.exists():
        raise FileNotFoundError(
            f"Video not found: {input_path}"
        )

    cap = cv2.VideoCapture(str(input_path))

    if not cap.isOpened():
        raise RuntimeError("Could not open input video")

    fps = cap.get(cv2.CAP_PROP_FPS)
    fps = fps if fps > 0 else 25

    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

    output_path.parent.mkdir(parents=True, exist_ok=True)

    writer = cv2.VideoWriter(
        str(output_path),
        cv2.VideoWriter_fourcc(*"mp4v"),
        fps,
        (width, height)
    )

    if not writer.isOpened():
        cap.release()
        raise RuntimeError("Could not create output video")

    frame_number = 0

    print("Patient Activity Monitoring V3 started...")

    while True:

        success, frame = cap.read()

        if not success:
            break

        frame_number += 1

        result = model.predict(
            frame,
            conf=CONFIDENCE,
            classes=[0],
            verbose=False
        )[0]

        detections = []

        if result.boxes is not None and result.keypoints is not None:

            boxes = result.boxes.xyxy.cpu().numpy()
            keypoints = result.keypoints.data.cpu().numpy()

            for index, box in enumerate(boxes):

                x1, y1, x2, y2 = map(int, box)

                center = (
                    (x1 + x2) // 2,
                    (y1 + y2) // 2
                )

                points = keypoints[index]

                left_ankle = get_point(points, 15)
                right_ankle = get_point(points, 16)

                detections.append({
                    "box": (x1, y1, x2, y2),
                    "center": center,
                    "keypoints": points,
                    "ankles": (left_ankle, right_ankle)
                })

        detections = update_tracks(detections)

        counts = Counter()

        for detection in detections:

            box = detection["box"]
            points = detection["keypoints"]

            track = tracks[detection["track_id"]]

            activity = classify_activity(
                box,
                points,
                track
            )

            track["labels"].append(activity)

            # Smooth activity predictions

            stable_activity = Counter(
                track["labels"]
            ).most_common(1)[0][0]

            counts[stable_activity] += 1

            x1, y1, x2, y2 = box

            cv2.rectangle(
                frame,
                (x1, y1),
                (x2, y2),
                (0, 220, 120),
                2
            )

            cv2.putText(
                frame,
                f"Person {detection['track_id']}: {stable_activity}",
                (x1, max(25, y1 - 10)),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.55,
                (0, 220, 120),
                2
            )

            # Draw body keypoints

            for px, py, confidence in points:

                if confidence >= KEYPOINT_CONFIDENCE:

                    cv2.circle(
                        frame,
                        (int(px), int(py)),
                        3,
                        (255, 180, 0),
                        -1
                    )

        # ACTIVITY SUMMARY PANEL

        cv2.rectangle(
            frame,
            (0, 0),
            (330, 160),
            (25, 25, 25),
            -1
        )

        cv2.putText(
            frame,
            "PATIENT ACTIVITY MONITORING",
            (10, 25),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.55,
            (255, 255, 255),
            2
        )

        for index, activity in enumerate([
            "Walking",
            "Sitting",
            "Standing",
            "Lying Down"
        ]):

            cv2.putText(
                frame,
                f"{activity}: {counts[activity]}",
                (10, 55 + index * 27),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.55,
                (0, 255, 200),
                2
            )

        writer.write(frame)

        if frame_number % 30 == 0:
            print(f"Processed {frame_number} frames")

    cap.release()
    writer.release()

    print("\nActivity Monitoring V3 completed!")
    print(f"Total frames: {frame_number}")
    print(f"Output video: {output_path}")

    return output_path


# --------------------------------------------------
# MAIN
# --------------------------------------------------

if __name__ == "__main__":
    process_video()
