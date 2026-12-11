
from pathlib import Path
import cv2
import json


BASE_DIR = Path(__file__).resolve().parent
VIDEO_DIR = BASE_DIR / "videos"
CONFIG_DIR = BASE_DIR / "config"

CONFIG_DIR.mkdir(exist_ok=True)

MAX_DISPLAY_WIDTH = 1280
MAX_DISPLAY_HEIGHT = 720


class QueuePathMarker:

    def __init__(self, frame, video_name, half_width):
        self.frame = frame
        self.video_name = video_name
        self.half_width = half_width
        self.height, self.width = frame.shape[:2]

        self.scale = min(
            MAX_DISPLAY_WIDTH / self.width,
            MAX_DISPLAY_HEIGHT / self.height,
            1.0
        )

        self.display_width = int(self.width * self.scale)
        self.display_height = int(self.height * self.scale)

        self.points = []
        self.window_name = "MediVision AI - Queue Path Marker"

    def mouse_callback(self, event, x, y, flags, param):
        if event == cv2.EVENT_LBUTTONDOWN:
            original_x = int(x / self.scale)
            original_y = int(y / self.scale)

            original_x = max(0, min(original_x, self.width - 1))
            original_y = max(0, min(original_y, self.height - 1))

            self.points.append([original_x, original_y])

            print(
                f"Point {len(self.points)} added: "
                f"({original_x}, {original_y})"
            )

        elif event == cv2.EVENT_RBUTTONDOWN:
            if self.points:
                removed = self.points.pop()
                print(f"Removed point: {removed}")

    def draw_preview(self):
        output = self.frame.copy()

        if len(self.points) >= 2:
            # Show the queue corridor
            corridor = output.copy()

            cv2.polylines(
                corridor,
                [self._points_array()],
                False,
                (50, 180, 50),
                thickness=self.half_width * 2,
                lineType=cv2.LINE_AA
            )

            output = cv2.addWeighted(
                corridor, 0.20,
                output, 0.80,
                0
            )

            # Draw the queue centerline
            cv2.polylines(
                output,
                [self._points_array()],
                False,
                (0, 255, 255),
                3,
                cv2.LINE_AA
            )

        for index, point in enumerate(self.points):
            x, y = point

            cv2.circle(
                output,
                (x, y),
                6,
                (0, 0, 255),
                -1
            )

            cv2.putText(
                output,
                str(index + 1),
                (x + 8, y - 8),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.6,
                (255, 255, 255),
                2,
                cv2.LINE_AA
            )

        instructions = [
            "LEFT CLICK: Add queue path point",
            "RIGHT CLICK: Undo last point",
            "U: Undo | C: Clear | ENTER: Save | Q: Exit"
        ]

        for index, text in enumerate(instructions):
            cv2.putText(
                output,
                text,
                (15, 25 + index * 27),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.6,
                (255, 255, 255),
                2,
                cv2.LINE_AA
            )

        return cv2.resize(
            output,
            (self.display_width, self.display_height)
        )

    def _points_array(self):
        import numpy as np
        return np.array(self.points, dtype="int32").reshape((-1, 1, 2))

    def save(self):
        if len(self.points) < 2:
            print("Add at least two points before saving.")
            return False

        configuration = {
            "video_filename": self.video_name,
            "frame_width": self.width,
            "frame_height": self.height,
            "queue_path_points": self.points,
            "corridor_half_width_px": self.half_width
        }

        output_file = CONFIG_DIR / "queue_path.json"

        with open(output_file, "w", encoding="utf-8") as file:
            json.dump(configuration, file, indent=4)

        print(f"\nQueue path saved successfully: {output_file}")
        print(f"Path points: {len(self.points)}")
        print(f"Corridor total width: {self.half_width * 2} pixels")

        return True

    def run(self):
        cv2.namedWindow(self.window_name)
        cv2.setMouseCallback(
            self.window_name,
            self.mouse_callback
        )

        print("\nQUEUE PATH MARKING")
        print("Left click to add connected path points.")
        print("Right click to undo the last point.")
        print("Press ENTER to save.")

        while True:
            cv2.imshow(
                self.window_name,
                self.draw_preview()
            )

            key = cv2.waitKey(20) & 0xFF

            if key == ord("u"):
                if self.points:
                    self.points.pop()
                    print("Last point undone.")

            elif key == ord("c"):
                self.points.clear()
                print("Queue path cleared.")

            elif key in (10, 13):
                if self.save():
                    break

            elif key == ord("q") or key == 27:
                print("Queue marking cancelled.")
                break

        cv2.destroyAllWindows()


def main():

    videos = [
        file for file in VIDEO_DIR.iterdir()
        if file.suffix.lower() in [
            ".mp4", ".avi", ".mov", ".mkv"
        ]
    ]

    if not videos:
        print("No video found in the videos folder.")
        return

    print("\nAvailable CCTV videos:")

    for index, video in enumerate(videos, start=1):
        print(f"{index}. {video.name}")

    try:
        choice = int(input("\nSelect video number: "))
        video_path = videos[choice - 1]
    except (ValueError, IndexError):
        print("Invalid selection.")
        return

    width_input = input(
        "Enter corridor half-width in pixels [80]: "
    ).strip()

    try:
        half_width = int(width_input) if width_input else 80
        if half_width < 5:
            raise ValueError
    except ValueError:
        print("Invalid width. Use a number of at least 5.")
        return

    capture = cv2.VideoCapture(str(video_path))

    if not capture.isOpened():
        print("Unable to open selected video.")
        return

    success, first_frame = capture.read()
    capture.release()

    if not success:
        print("Unable to read the first video frame.")
        return

    marker = QueuePathMarker(
        first_frame,
        video_path.name,
        half_width
    )

    marker.run()


if __name__ == "__main__":
    main()
