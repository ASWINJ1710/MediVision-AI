
from pathlib import Path
import numpy as np
from ultralytics import YOLO


class PersonDetector:

    def __init__(self):
        self.base_dir = Path(__file__).resolve().parent
        self.model_path = self.base_dir / "yolo26n.pt"

        self.model = YOLO(str(self.model_path))

        self.confidence = 0.35
        self.iou_threshold = 0.30
        self.max_age = 30

        self.tracks = {}
        self.next_id = 1

        print("YOLO26n loaded successfully.")
        print("Pure Python IoU tracker ready.")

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

        return intersection / union if union > 0 else 0.0

    def detect_and_track(self, frame):

        results = self.model.predict(
            source=frame,
            classes=[0],
            conf=self.confidence,
            verbose=False
        )

        detections = []

        if results and results[0].boxes is not None:
            boxes = results[0].boxes

            coordinates = boxes.xyxy.cpu().numpy()
            confidences = boxes.conf.cpu().numpy()

            for box, confidence in zip(coordinates, confidences):
                detections.append({
                    "bbox": [int(value) for value in box],
                    "confidence": float(confidence)
                })

        # Age existing tracks
        for track in self.tracks.values():
            track["age"] += 1

        # Build possible detection-to-track matches
        candidates = []

        for detection_index, detection in enumerate(detections):
            for track_id, track in self.tracks.items():
                overlap = self.calculate_iou(
                    detection["bbox"],
                    track["bbox"]
                )

                if overlap >= self.iou_threshold:
                    candidates.append(
                        (overlap, detection_index, track_id)
                    )

        # Greedy matching: highest IoU first
        candidates.sort(reverse=True)

        matched_detections = set()
        matched_tracks = set()
        assigned = {}

        for overlap, detection_index, track_id in candidates:
            if detection_index in matched_detections:
                continue

            if track_id in matched_tracks:
                continue

            matched_detections.add(detection_index)
            matched_tracks.add(track_id)

            assigned[detection_index] = track_id

        # Update matched tracks and create new tracks
        output = []

        for index, detection in enumerate(detections):

            if index in assigned:
                track_id = assigned[index]

                self.tracks[track_id]["bbox"] = detection["bbox"]
                self.tracks[track_id]["age"] = 0

            else:
                track_id = self.next_id
                self.next_id += 1

                self.tracks[track_id] = {
                    "bbox": detection["bbox"],
                    "age": 0
                }

            output.append({
                "track_id": track_id,
                "person_id": f"PERSON-{track_id:03d}",
                "bbox": detection["bbox"],
                "confidence": round(detection["confidence"], 3)
            })

        # Remove tracks missing for too long
        expired = [
            track_id
            for track_id, track in self.tracks.items()
            if track["age"] > self.max_age
        ]

        for track_id in expired:
            del self.tracks[track_id]

        return output
