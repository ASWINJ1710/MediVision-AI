
from pathlib import Path
import cv2

from detector import PersonDetector
from visualizer import BoundingBoxVisualizer
from queue_filter import QueueFilter
from congestion_analyzer import CongestionAnalyzer


BASE_DIR = Path(__file__).resolve().parent
VIDEO_DIR = BASE_DIR / "videos"
OUTPUT_DIR = BASE_DIR / "outputs"

OUTPUT_DIR.mkdir(exist_ok=True)


def main():

    print("=" * 55)
    print("MEDIVISION AI - CROWD & CONGESTION MANAGEMENT")
    print("=" * 55)

    videos = [
        file for file in VIDEO_DIR.iterdir()
        if file.suffix.lower() in [".mp4", ".avi", ".mov", ".mkv"]
    ]

    if not videos:
        print("No CCTV video found.")
        return

    print("\nAvailable videos:")

    for index, video in enumerate(videos, start=1):
        print(f"{index}. {video.name}")

    try:
        choice = int(input("\nSelect video number: "))
        video_path = videos[choice - 1]
    except (ValueError, IndexError):
        print("Invalid selection.")
        return

    detector = PersonDetector()
    visualizer = BoundingBoxVisualizer()
    queue_filter = QueueFilter(dwell_seconds=2.0)
    congestion_analyzer = CongestionAnalyzer()

    output_path = OUTPUT_DIR / f"{video_path.stem}_congestion.mp4"

    capture = cv2.VideoCapture(str(video_path))

    if not capture.isOpened():
        print("Unable to open video.")
        return

    fps = capture.get(cv2.CAP_PROP_FPS)
    width = int(capture.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(capture.get(cv2.CAP_PROP_FRAME_HEIGHT))
    total_frames = int(capture.get(cv2.CAP_PROP_FRAME_COUNT))

    if fps <= 0:
        fps = 25.0

    if queue_filter.video_filename != video_path.name:
        capture.release()
        raise ValueError("Selected video does not match queue_path.json.")

    if (
        queue_filter.frame_width != width
        or queue_filter.frame_height != height
    ):
        capture.release()
        raise ValueError("Video dimensions do not match queue_path.json.")

    writer = cv2.VideoWriter(
        str(output_path),
        cv2.VideoWriter_fourcc(*"mp4v"),
        fps,
        (width, height)
    )

    if not writer.isOpened():
        capture.release()
        print("Unable to create output video.")
        return

    frame_number = 0

    print("\nCongestion monitoring started.")
    print("Press Q to stop.")

    try:
        while True:

            success, frame = capture.read()

            if not success:
                break

            frame_number += 1

            # Detect and track all people.
            detections = detector.detect_and_track(frame)

            # Count people inside the marked region.
            congestion = congestion_analyzer.analyze(
                detections,
                queue_filter.polygon
            )

            # Count people waiting inside the queue.
            queue_people = queue_filter.update(
                detections,
                frame_number,
                fps
            )

            # Draw boxes for all people inside the region.
            annotated = visualizer.draw(
                frame,
                congestion["people"]
            )

            # Draw queue boundary.
            cv2.polylines(
                annotated,
                [queue_filter.polygon],
                True,
                (255, 255, 0),
                2,
                cv2.LINE_AA
            )

            level = congestion["level"]
            color = congestion["color"]

            cv2.putText(
                annotated,
                f"PEOPLE IN AREA: {congestion['people_count']}",
                (20, 35),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.75,
                (255, 255, 255),
                2,
                cv2.LINE_AA
            )

            cv2.putText(
                annotated,
                f"QUEUE WAITING: {len(queue_people)}",
                (20, 70),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.65,
                (0, 255, 255),
                2,
                cv2.LINE_AA
            )

            cv2.putText(
                annotated,
                f"CONGESTION: {level}",
                (20, 105),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.75,
                color,
                2,
                cv2.LINE_AA
            )

            cv2.putText(
                annotated,
                f"PEAK PEOPLE: {congestion['peak_count']}",
                (20, 140),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.65,
                (255, 255, 255),
                2,
                cv2.LINE_AA
            )

            writer.write(annotated)

            cv2.imshow(
                "MediVision AI - Congestion Monitoring",
                annotated
            )

            if frame_number % 50 == 0:
                print(
                    f"Frame: {frame_number}/{total_frames} "
                    f"| People: {congestion['people_count']} "
                    f"| Queue: {len(queue_people)} "
                    f"| Level: {level}"
                )

            if cv2.waitKey(1) & 0xFF == ord("q"):
                print("Processing stopped.")
                break

    finally:
        capture.release()
        writer.release()
        cv2.destroyAllWindows()

    print("\nCONGESTION ANALYSIS SUMMARY")
    print(f"Frames processed: {frame_number}")
    print(f"Peak people count: {congestion_analyzer.peak_count}")
    print(f"Output saved: {output_path}")


if __name__ == "__main__":
    main()
