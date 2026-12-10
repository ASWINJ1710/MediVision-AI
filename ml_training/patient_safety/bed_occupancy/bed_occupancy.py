
from ultralytics import YOLO
from pathlib import Path
import math

BASE_DIR = Path(__file__).resolve().parent
model = YOLO(str(BASE_DIR / "yolo26n.pt"))

# Separate tracking storage for people and beds
tracks = {
    0: {},
    59: {}
}

next_ids = {
    0: 1,
    59: 1
}

MAX_AGE = 45
MAX_DISTANCE = {
    0: 110,   # Person
    59: 80    # Bed
}


def calculate_iou(a, b):
    x1 = max(a["x1"], b["x1"])
    y1 = max(a["y1"], b["y1"])
    x2 = min(a["x2"], b["x2"])
    y2 = min(a["y2"], b["y2"])

    if x2 <= x1 or y2 <= y1:
        return 0.0

    intersection = (x2 - x1) * (y2 - y1)

    area_a = (a["x2"] - a["x1"]) * (a["y2"] - a["y1"])
    area_b = (b["x2"] - b["x1"]) * (b["y2"] - b["y1"])

    union = area_a + area_b - intersection

    return intersection / max(union, 1)


def center_distance(a, b):
    ax = (a["x1"] + a["x2"]) / 2
    ay = (a["y1"] + a["y2"]) / 2

    bx = (b["x1"] + b["x2"]) / 2
    by = (b["y1"] + b["y2"]) / 2

    return math.hypot(ax - bx, ay - by)


def detect_objects(frame):
    global tracks, next_ids

    results = model.predict(
        source=frame,
        classes=[0, 59],
        conf=0.15,
        verbose=False
    )

    objects = []

    for result in results:
        for box in result.boxes:
            class_id = int(box.cls[0])
            x1, y1, x2, y2 = map(
                int, box.xyxy[0].tolist()
            )

            objects.append({
                "label": "Person" if class_id == 0 else "Bed",
                "class_id": class_id,
                "x1": x1,
                "y1": y1,
                "x2": x2,
                "y2": y2,
                "confidence": float(box.conf[0]),
                "track_id": None
            })

    # Age existing tracks
    for class_id in tracks:
        for track in tracks[class_id].values():
            track["age"] += 1

    # Match detections separately for each class
    for class_id in [0, 59]:

        detections = [
            obj for obj in objects
            if obj["class_id"] == class_id
        ]

        candidates = []
        max_distance = MAX_DISTANCE[class_id]

        for index, obj in enumerate(detections):
            for track_id, old in tracks[class_id].items():

                distance = center_distance(obj, old["box"])
                overlap = calculate_iou(obj, old["box"])

                if overlap >= 0.15 or distance <= max_distance:
                    proximity = max(
                        0,
                        1 - distance / max_distance
                    )

                    score = overlap + (0.35 * proximity)

                    candidates.append(
                        (score, index, track_id)
                    )

        # Best matches first
        candidates.sort(reverse=True)

        matched_detections = set()
        matched_tracks = set()

        for score, index, track_id in candidates:

            if index in matched_detections:
                continue

            if track_id in matched_tracks:
                continue

            obj = detections[index]

            obj["track_id"] = track_id

            tracks[class_id][track_id] = {
                "box": obj.copy(),
                "age": 0
            }

            matched_detections.add(index)
            matched_tracks.add(track_id)

        # Create IDs for unmatched detections
        for index, obj in enumerate(detections):

            if index in matched_detections:
                continue

            track_id = next_ids[class_id]
            next_ids[class_id] += 1

            obj["track_id"] = track_id

            tracks[class_id][track_id] = {
                "box": obj.copy(),
                "age": 0
            }

    # Remove tracks not detected for too long
    for class_id in tracks:
        expired = [
            track_id
            for track_id, track in tracks[class_id].items()
            if track["age"] > MAX_AGE
        ]

        for track_id in expired:
            del tracks[class_id][track_id]

    return objects


if __name__ == "__main__":
    print("YOLO26 detection with separate Person and Bed tracking ready!")
