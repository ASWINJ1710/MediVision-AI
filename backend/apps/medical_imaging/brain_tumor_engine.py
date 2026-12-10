
import json
from pathlib import Path

import numpy as np
import torch
import segmentation_models_pytorch as smp

from PIL import Image
from torchvision import transforms


MODEL_DIR = (
    Path(__file__).resolve().parents[3]
    / "ml_models"
    / "medical_imaging"
    / "brain_tumor_segmentation"
)

MODEL_PATH = MODEL_DIR / "best_model.pth"
CONFIG_PATH = MODEL_DIR / "config.json"

DEVICE = torch.device("cuda" if torch.cuda.is_available() else "cpu")


class BrainTumorEngine:

    def __init__(self):

        if not MODEL_PATH.exists():
            raise FileNotFoundError(
                f"Brain Tumor model not found: {MODEL_PATH}"
            )

        if not CONFIG_PATH.exists():
            raise FileNotFoundError(
                f"Brain Tumor config not found: {CONFIG_PATH}"
            )

        with open(CONFIG_PATH, "r", encoding="utf-8") as file:
            self.config = json.load(file)

        self.model = smp.Unet(
            encoder_name="resnet34",
            encoder_weights=None,
            in_channels=3,
            classes=1,
            activation=None,
        )

        checkpoint = torch.load(
            MODEL_PATH,
            map_location=DEVICE,
            weights_only=False,
        )

        self.model.load_state_dict(
            checkpoint["model_state_dict"]
        )

        self.model.to(DEVICE)
        self.model.eval()

        self.threshold = float(
            self.config.get("threshold", 0.5)
        )

        self.transform = transforms.Compose([
            transforms.Resize((256, 256)),
            transforms.ToTensor(),
            transforms.Normalize(
                mean=[0.485, 0.456, 0.406],
                std=[0.229, 0.224, 0.225],
            ),
        ])

    def predict(self, image_file):

        image = Image.open(image_file).convert("RGB")

        original_size = image.size

        image_tensor = (
            self.transform(image)
            .unsqueeze(0)
            .to(DEVICE)
        )

        with torch.inference_mode():

            logits = self.model(image_tensor)

            probability = torch.sigmoid(logits)[0, 0]

            prediction = (
                probability > self.threshold
            ).float()

        probability_map = (
            probability.cpu().numpy() * 255
        ).astype(np.uint8)

        mask = (
            prediction.cpu().numpy() * 255
        ).astype(np.uint8)

        mask_image = Image.fromarray(mask)
        probability_image = Image.fromarray(probability_map)

        mask_image = mask_image.resize(
            original_size,
            Image.Resampling.NEAREST,
        )

        probability_image = probability_image.resize(
            original_size,
            Image.Resampling.BILINEAR,
        )

        tumor_pixels = int(np.count_nonzero(mask))

        return {
            "prediction": (
                "Tumor Region Detected"
                if tumor_pixels > 0
                else "No Tumor Region Detected"
            ),
            "tumor_detected": tumor_pixels > 0,
            "tumor_area_pixels": tumor_pixels,
            "segmentation_mask": mask_image,
            "probability_map": probability_image,
            "model": "U-Net with ResNet34 Encoder",
            "input_size": "256x256",
            "device": str(DEVICE),
            "disclaimer": (
                "Research prototype only. Not intended "
                "for clinical diagnosis."
            ),
        }


_engine = None


def get_brain_tumor_engine():

    global _engine

    if _engine is None:
        _engine = BrainTumorEngine()

    return _engine
