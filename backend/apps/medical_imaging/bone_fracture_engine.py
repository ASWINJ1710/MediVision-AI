from pathlib import Path
from threading import Lock

from ultralytics import YOLO
from PIL import Image


MODEL_PATH = (
    Path(__file__).resolve().parent
    / "models"
    / "bone_fracture"
    / "best.pt"
)

_model = None
_model_lock = Lock()


class BoneFractureEngine:

    def __init__(self):
        if not MODEL_PATH.exists():
            raise FileNotFoundError(
                f"Bone fracture model not found: {MODEL_PATH}"
            )

        self.model = YOLO(str(MODEL_PATH))

        if self.model.task != "detect":
            raise ValueError("Expected a YOLO detection model.")

    def predict(self, image_path, confidence=0.25):

        results = self.model.predict(
            source=image_path,
            conf=confidence,
            verbose=False,
        )

        result = results[0]
        detections = []

        if result.boxes is not None:
            for box in result.boxes:
                coordinates = box.xyxy[0].cpu().tolist()

                detections.append({
                    "class_id": int(box.cls[0].item()),
                    "class_name": self.model.names[
                        int(box.cls[0].item())
                    ],
                    "confidence": round(
                        float(box.conf[0].item()), 4
                    ),
                    "bounding_box": {
                        "x1": round(coordinates[0], 2),
                        "y1": round(coordinates[1], 2),
                        "x2": round(coordinates[2], 2),
                        "y2": round(coordinates[3], 2),
                    },
                })

        annotated_array = result.plot()[:, :, ::-1]
        annotated_image = Image.fromarray(annotated_array)

        return {
            "fracture_detected": len(detections) > 0,
            "total_detections": len(detections),
            "detections": detections,
            "annotated_image": annotated_image,
            "model": "YOLO Bone Fracture Detection",
            "confidence_threshold": confidence,
            "disclaimer": (
                "AI-assisted research output only. "
                "Not a medical diagnosis. "
                "Clinical interpretation by a qualified "
                "radiologist is required."
            ),
        }


def get_bone_fracture_engine():

    global _model

    if _model is None:
        with _model_lock:
            if _model is None:
                _model = BoneFractureEngine()

    return _model
