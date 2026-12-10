
import cv2
import math
import numpy as np
from pathlib import Path
from collections import defaultdict, deque
from ultralytics import YOLO

# --------------------------------------------------
# PATHS AND SETTINGS
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent

MODEL_PATH = BASE_DIR / "yolo26n-pose.pt"
VIDEO_PATH = BASE_DIR / "videos" / "input.mp4"
OUTPUT_PATH = BASE_DIR / "videos" / "activity_output.mp4"

CONFIDENCE = 0.35
KEYPOINT_CONFIDENCE = 0.30

# Load pose estimation model
model = YOLO(str(MODEL_PATH))


# --------------------------------------------------
# BODY KEYPOINT UTILITIES
# --------------------------------------------------

def get_keypoint(keypoints, index):
    point = keypoints[index]

    x = float(point[0])
    y = float(point[1])
    confidence = float(point[2])

    if confidence < KEYPOINT_CONFIDENCE:
        return None

    return np.array([x, y])


def calculate_angle(a, b, c):
    if a is None or b is None or c is None:
        return None

    ba = a - b
    bc = c - b

    denominator = np.linalg.norm(ba) * np.linalg.norm(bc)

    if denominator == 0:
        return None

    cosine = np.dot(ba, bc) / denominator
    cosine = np.clip(cosine, -1.0, 1.0)

    return math.degrees(math.acos(cosine))


# --------------------------------------------------
# ACTIVITY CLASSIFICATION
# --------------------------------------------------

def classify_activity(box, keypoints, motion_score=0):
    x1, y1, x2, y2 = box

    width = max(1, x2 - x1)
    height = max(1, y2 - y1)

    aspect_ratio = width / height

    left_shoulder = get_keypoint(keypoints, 5)
    right_shoulder = get_keypoint(keypoints, 6)

    left_hip = get_keypoint(keypoints, 11)
    right_hip = get_keypoint(keypoints, 12)

    left_knee = get_keypoint(keypoints, 13)
    right_knee = get_keypoint(keypoints, 14)

    left_ankle = get_keypoint(keypoints, 15)
    right_ankle = get_keypoint(keypoints, 16)

    # Calculate shoulder and hip centres
    shoulders = [
        p for p in [left_shoulder, right_shoulder] if p is not None
    ]

    hips = [
        p for p in [left_hip, right_hip] if p is not None
    ]

    if not shoulders or not hips:
        return "Unknown"

    shoulder_center = np.mean(shoulders, axis=0)
    hip_center = np.mean(hips, axis=0)

    # Torso angle relative to vertical
    dx = abs(shoulder_center[0] - hip_center[0])
    dy = abs(shoulder_center[1] - hip_center[1])

    torso_angle = math.degrees(math.atan2(dx, max(dy, 1)))

    # Lying down
    if aspect_ratio > 1.15 or torso_angle > 55:
        return "Lying Down"

    # Calculate knee angles
    left_angle = calculate_angle(
        left_hip, left_knee, left_ankle
    )

    right_angle = calculate_angle(
        right_hip, right_knee, right_ankle
    )

    valid_angles = [
        angle for angle in [left_angle, right_angle]
        if angle is not None
    ]

    average_knee_angle = (
        np.mean(valid_angles) if valid_angles else None
    )

    # Sitting
    if average_knee_angle is not None and average_knee_angle < 130:
        return "Sitting"

    # Walking or standing
    if motion_score > 0.012:
        return "Walking"

    return "Standing"


# --------------------------------------------------
# VIDEO PROCESSING
# --------------------------------------------------

def process_video(input_path=VIDEO_PATH, output_path=OUTPUT_PATH):

    input_path = Path(input_path)
    output_path = Path(output_path)

    if not input_path.exists():
        raise FileNotFoundError(
            f"Input video not found: {input_path}"
        )

    cap = cv2.VideoCapture(str(input_path))

    if not cap.isOpened():
        raise RuntimeError("Could not open input video.")

    fps = cap.get(cv2.CAP_PROP_FPS)
    fps = fps if fps > 0 else 25

    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

    output_path.parent.mkdir(parents=True, exist_ok=True)

    fourcc = cv2.VideoWriter_fourcc(*"mp4v")

    writer = cv2.VideoWriter(
        str(output_path),
        fourcc,
        fps,
        (width, height)
    )

    if not writer.isOpened():
        cap.release()
        raise RuntimeError("Could not create output video.")

    # Simple centroid-based motion history
    motion_history = defaultdict(lambda: deque(maxlen=10))
    previous_centres = {}

    frame_number = 0
    activity_counts = defaultdict(int)

    print("Patient Activity Monitoring started...")

    while True:
        success, frame = cap.read()

        if not success:
            break

        frame_number += 1

        results = model.predict(
            frame,
            conf=CONFIDENCE,
            classes=[0],
            verbose=False
        )

        current_centres = {}
        frame_counts = defaultdict(int)

        result = results[0]

        if result.boxes is not None and result.keypoints is not None:

            boxes = result.boxes.xyxy.cpu().numpy()
            keypoints = result.keypoints.data.cpu().numpy()

            for index, box in enumerate(boxes):

                x1, y1, x2, y2 = map(int, box)

                centre = (
                    (x1 + x2) // 2,
                    (y1 + y2) // 2
                )

                # Match to the nearest previous person
                track_id = None
                minimum_distance = float("inf")

                for old_id, old_centre in previous_centres.items():

                    distance = math.dist(centre, old_centre)

                    if distance < minimum_distance and distance < 100:
                        minimum_distance = distance
                        track_id = old_id

                if track_id is None:
                    track_id = frame_number * 1000 + index

                current_centres[track_id] = centre

                motion_history[track_id].append(centre)

                # Calculate movement over recent frames
                history = motion_history[track_id]

                motion_score = 0

                if len(history) >= 5:
                    start = np.array(history[0])
                    end = np.array(history[-1])

                    displacement = np.linalg.norm(end - start)

                    frame_diagonal = math.sqrt(
                        width ** 2 + height ** 2
                    )

                    motion_score = displacement / frame_diagonal

                activity = classify_activity(
                    box,
                    keypoints[index],
                    motion_score
                )

                frame_counts[activity] += 1

                # Draw person bounding box
                cv2.rectangle(
                    frame,
                    (x1, y1),
                    (x2, y2),
                    (0, 220, 120),
                    2
                )

                label = f"Person {track_id}: {activity}"

                cv2.putText(
                    frame,
                    label,
                    (x1, max(25, y1 - 10)),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.55,
                    (0, 220, 120),
                    2
                )

                # Draw body keypoints
                points = keypoints[index]

                for point in points:
                    px, py, confidence = point

                    if confidence >= KEYPOINT_CONFIDENCE:
                        cv2.circle(
                            frame,
                            (int(px), int(py)),
                            3,
                            (255, 180, 0),
                            -1
                        )

        previous_centres = current_centres

        # Activity summary panel
        panel_x = 10
        panel_y = 30

        cv2.putText(
            frame,
            "PATIENT ACTIVITY MONITORING",
            (panel_x, panel_y),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.65,
            (255, 255, 255),
            2
        )

        for activity in [
            "Walking",
            "Sitting",
            "Standing",
            "Lying Down"
        ]:
            count = frame_counts[activity]
            activity_counts[activity] += count

            panel_y += 28

            cv2.putText(
                frame,
                f"{activity}: {count}",
                (panel_x, panel_y),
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

    print("\nActivity Monitoring completed!")
    print(f"Total frames: {frame_number}")
    print(f"Output video: {output_path}")

    print("\nActivity observations:")
    for activity, count in activity_counts.items():
        print(f"{activity}: {count} frame observations")

    return output_path


# --------------------------------------------------
# MAIN
# --------------------------------------------------

if __name__ == "__main__":
    process_video()
