from pathlib import Path

import torch
import torch.nn as nn
from PIL import Image
from torchvision import models, transforms


MODEL_PATH = (
    Path(__file__).resolve().parents[2]
    / "ml_models"
    / "chest_xray"
    / "medivision_chest_xray_model.pth"
)

CLASSES = ["NORMAL", "PNEUMONIA", "TUBERCULOSIS"]

DEVICE = torch.device("cuda" if torch.cuda.is_available() else "cpu")


class ChestXrayEngine:

    def __init__(self):
        if not MODEL_PATH.exists():
            raise FileNotFoundError(
                f"Chest X-ray model not found: {MODEL_PATH}"
            )

        checkpoint = torch.load(
            MODEL_PATH,
            map_location=DEVICE,
            weights_only=True,
        )

        self.model = models.resnet50(weights=None)
        self.model.fc = nn.Sequential(
            nn.Dropout(0.4),
            nn.Linear(self.model.fc.in_features, 3),
        )

        self.model.load_state_dict(checkpoint["model_state_dict"])
        self.model.to(DEVICE)
        self.model.eval()

        self.transform = transforms.Compose([
            transforms.Resize((224, 224)),
            transforms.ToTensor(),
            transforms.Normalize(
                mean=checkpoint["mean"],
                std=checkpoint["std"],
            ),
        ])

    def predict(self, image_file):

        image = Image.open(image_file).convert("RGB")
        image_tensor = self.transform(image).unsqueeze(0).to(DEVICE)

        with torch.inference_mode():
            outputs = self.model(image_tensor)
            probabilities = torch.softmax(outputs, dim=1)[0]

        predicted_index = int(probabilities.argmax().item())

        return {
            "prediction": CLASSES[predicted_index],
            "confidence": round(
                float(probabilities[predicted_index].item()) * 100,
                2,
            ),
            "probabilities": {
                class_name: round(float(probability.item()) * 100, 2)
                for class_name, probability in zip(CLASSES, probabilities)
            },
            "model": "ResNet50",
            "device": str(DEVICE),
            "disclaimer": (
                "Research prototype only. Not intended for clinical diagnosis."
            ),
        }


_engine = None


def get_chest_xray_engine():
    global _engine

    if _engine is None:
        _engine = ChestXrayEngine()

    return _engine