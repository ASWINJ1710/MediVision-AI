import cv2
from pathlib import Path

base = Path(__file__).resolve().parent
video = base / "videos" / "ward_test.mp4"
output = base / "dataset" / "images"

output.mkdir(parents=True, exist_ok=True)

for old_file in output.glob("frame_*.jpg"):
    old_file.unlink()

cap = cv2.VideoCapture(str(video))

if not cap.isOpened():
    raise SystemExit("Cannot open hospital video")

fps = cap.get(cv2.CAP_PROP_FPS)
interval = max(1, int(fps * 0.5))

count = 0
saved = 0

while True:
    ret, frame = cap.read()
    if not ret:
        break

    if count % interval == 0:
        cv2.imwrite(
            str(output / f"frame_{saved:04d}.jpg"),
            frame
        )
        saved += 1

    count += 1

cap.release()

print("Extraction completed!")
print("Images saved:", saved)