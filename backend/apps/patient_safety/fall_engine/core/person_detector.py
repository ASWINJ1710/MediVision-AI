"""YOLO Pose person detection wrapper."""

from dataclasses import dataclass
import os
from pathlib import Path
import sys
import tempfile
import types
from typing import List, Optional, Tuple

import numpy as np

from fall_config import DEFAULT_CONFIG, DetectionConfig


def _ensure_lap_available() -> None:
    """Provide a pure-Python lapjv fallback if the compiled _lapjv DLL is blocked."""
    try:
        import lap  # noqa: F401
        return
    except (ImportError, OSError):
        pass

    from ultralytics.utils.ops import linear_sum_assignment

    shim = types.ModuleType("lap")
    shim.__version__ = "0.5.14"

    def _lapjv(cost_matrix, extend_cost=True, cost_limit=np.inf, return_cost=False):
        n_rows, n_cols = cost_matrix.shape
        x = np.full(n_rows, -1, dtype=int)
        y = np.full(n_cols, -1, dtype=int)
        if n_rows > 0 and n_cols > 0:
            capped = np.minimum(cost_matrix, cost_limit) if np.isfinite(cost_limit) else cost_matrix
            row_ind, col_ind = linear_sum_assignment(capped)
            for r, c in zip(row_ind, col_ind):
                if cost_matrix[r, c] <= cost_limit:
                    x[r] = c
                    y[c] = r
        return (0.0, x, y) if return_cost else (x, y)

    shim.lapjv = _lapjv  # type: ignore[attr-defined]
    sys.modules["lap"] = shim


def _ensure_ultralytics_config_dir() -> None:
    """Point YOLO_CONFIG_DIR to a writable temp folder if not already set."""
    if "YOLO_CONFIG_DIR" not in os.environ:
        cfg_dir = Path(tempfile.gettempdir()) / "ultralytics_cfg"
        cfg_dir.mkdir(parents=True, exist_ok=True)
        os.environ["YOLO_CONFIG_DIR"] = str(cfg_dir)


@dataclass
class PersonDetection:
    """Single detected person with bounding box, optional track ID, and keypoints."""

    bbox: Tuple[float, float, float, float]  # (x1, y1, x2, y2)
    confidence: float
    track_id: Optional[int] = None
    keypoints: Optional[np.ndarray] = None  # Shape (17, 3): x, y, conf


class PersonDetector:
    """Detects people and body keypoints using Ultralytics YOLO Pose."""

    PERSON_CLASS_ID = 0

    def __init__(self, config: DetectionConfig = DEFAULT_CONFIG.detection) -> None:
        _ensure_ultralytics_config_dir()
        _ensure_lap_available()
        from ultralytics import YOLO

        self._config = config
        model_path = Path(config.model_path)
        if not model_path.exists():
            raise FileNotFoundError(
                f"YOLO Pose weights not found at {model_path}. "
                "Place yolo26n-pose.pt in the models/ directory."
            )
        self._model = YOLO(str(model_path))

    def detect(self, frame: np.ndarray) -> List[PersonDetection]:
        """Run single-frame person + pose detection without tracking."""
        results = self._model.predict(
            source=frame,
            classes=[self.PERSON_CLASS_ID],
            conf=self._config.conf_threshold,
            iou=self._config.iou_threshold,
            imgsz=self._config.imgsz,
            device=self._config.device or None,
            verbose=False,
        )
        return self._parse_results(results)

    def detect_and_track(
        self,
        frame: np.ndarray,
        persist: bool = True,
    ) -> List[PersonDetection]:
        """Run person + pose detection with ByteTrack multi-object tracking."""
        results = self._model.track(
            source=frame,
            classes=[self.PERSON_CLASS_ID],
            conf=self._config.conf_threshold,
            iou=self._config.iou_threshold,
            imgsz=self._config.imgsz,
            tracker=self._config.tracker_config,
            persist=persist,
            device=self._config.device or None,
            verbose=False,
        )
        return self._parse_results(results)

    def reset_tracker(self) -> None:
        """Reset Ultralytics internal predictor/tracker state for a new video."""
        if hasattr(self._model, "predictor") and self._model.predictor is not None:
            if hasattr(self._model.predictor, "trackers"):
                self._model.predictor.trackers = []

    @staticmethod
    def _parse_results(results) -> List[PersonDetection]:
        """Convert Ultralytics Results into a list of PersonDetection objects."""
        detections: List[PersonDetection] = []
        if not results:
            return detections

        res = results[0]
        if res.boxes is None or len(res.boxes) == 0:
            return detections

        boxes_xyxy = res.boxes.xyxy.cpu().numpy()
        confs = res.boxes.conf.cpu().numpy()
        ids = (
            res.boxes.id.int().cpu().tolist()
            if res.boxes.id is not None
            else [None] * len(boxes_xyxy)
        )

        kpts_data: Optional[np.ndarray] = None
        if res.keypoints is not None and res.keypoints.data is not None:
            kpts_data = res.keypoints.data.cpu().numpy()

        for idx, (box, conf, track_id) in enumerate(zip(boxes_xyxy, confs, ids)):
            x1, y1, x2, y2 = (float(box[0]), float(box[1]), float(box[2]), float(box[3]))
            kpts = kpts_data[idx] if (kpts_data is not None and idx < len(kpts_data)) else None
            detections.append(
                PersonDetection(
                    bbox=(x1, y1, x2, y2),
                    confidence=float(conf),
                    track_id=int(track_id) if track_id is not None else None,
                    keypoints=kpts,
                )
            )
        return detections
