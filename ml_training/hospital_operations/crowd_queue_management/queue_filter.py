
from pathlib import Path
from collections import deque
import json
import cv2
import numpy as np


BASE_DIR = Path(__file__).resolve().parent
CONFIG_FILE = BASE_DIR / "config" / "queue_path.json"


class QueueFilter:

    def __init__(
        self,
        dwell_seconds=2.0,
        movement_threshold=45
    ):
        if not CONFIG_FILE.exists():
            raise FileNotFoundError(
                f"Queue configuration not found: {CONFIG_FILE}"
            )

        with open(CONFIG_FILE, "r", encoding="utf-8") as file:
            config = json.load(file)

        self.video_filename = config["video_filename"]
        self.frame_width = config["frame_width"]
        self.frame_height = config["frame_height"]

        points = np.array(
            config["queue_path_points"],
            dtype=np.int32
        )

        if len(points) < 3:
            raise ValueError(
                "Queue boundary needs at least 3 points."
            )

        # Close the marked queue boundary.
        self.polygon = points.reshape((-1, 1, 2))

        self.dwell_seconds = dwell_seconds
        self.movement_threshold = movement_threshold

        # Tracking history for each person ID.
        self.history = {}

        print("Queue boundary loaded successfully.")
        print(f"Boundary points: {len(points)}")
        print(f"Standing time required: {dwell_seconds} seconds")

    def is_inside_queue(self, detection):
        x1, y1, x2, y2 = detection["bbox"]

        # Approximate foot position.
        foot_x = int((x1 + x2) / 2)
        foot_y = int(y2)

        result = cv2.pointPolygonTest(
            self.polygon,
            (foot_x, foot_y),
            False
        )

        return result >= 0, (foot_x, foot_y)

    def update(self, detections, frame_number, fps):

        dwell_frames = max(
            1,
            int(self.dwell_seconds * fps)
        )

        active_ids = set()
        queue_people = []

        for detection in detections:

            track_id = detection["track_id"]

            inside, foot_position = self.is_inside_queue(
                detection
            )

            if not inside:
                self.history.pop(track_id, None)
                continue

            active_ids.add(track_id)

            if track_id not in self.history:
                self.history[track_id] = deque()

            person_history = self.history[track_id]

            person_history.append(
                (frame_number, foot_position)
            )

            # Keep only recent position history.
            while (
                person_history
                and frame_number - person_history[0][0]
                > dwell_frames
            ):
                person_history.popleft()

            # Wait until enough time has passed.
            if len(person_history) < dwell_frames:
                continue

            positions = np.array(
                [item[1] for item in person_history],
                dtype=np.float32
            )

            center = positions.mean(axis=0)

            distances = np.linalg.norm(
                positions - center,
                axis=1
            )

            maximum_movement = float(distances.max())

            # Only accept relatively stationary people.
            if maximum_movement <= self.movement_threshold:
                queue_people.append(detection)

        # Remove old histories for disappeared people.
        expired = [
            track_id
            for track_id, history in self.history.items()
            if not history
            or frame_number - history[-1][0] > int(fps * 2)
        ]

        for track_id in expired:
            self.history.pop(track_id, None)

        return queue_people
