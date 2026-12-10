"""Body keypoint posture estimation and torso orientation analysis."""

from dataclasses import dataclass
from enum import Enum
import math
from typing import Optional, Tuple

import numpy as np

from fall_config import DEFAULT_CONFIG

# Standard COCO 17-keypoint indices
NOSE = 0
LEFT_SHOULDER = 5
RIGHT_SHOULDER = 6
LEFT_HIP = 11
RIGHT_HIP = 12
LEFT_KNEE = 13
RIGHT_KNEE = 14
LEFT_ANKLE = 15
RIGHT_ANKLE = 16


class PostureLabel(str, Enum):
    """Estimated human posture from keypoints and bounding box."""

    STANDING = "standing"
    SITTING = "sitting"
    LYING = "lying"
    UNKNOWN = "unknown"


@dataclass
class PoseAnalysis:
    """Posture and geometric summary extracted from a person's keypoints."""

    posture: PostureLabel
    torso_angle_deg: Optional[float]  # 0 = upright vertical, 90 = horizontal
    shoulder_mid: Optional[Tuple[float, float]]
    hip_mid: Optional[Tuple[float, float]]
    ankle_mid: Optional[Tuple[float, float]]
    bbox_aspect_ratio: float  # width / height
    visible_keypoints_count: int
    confidence: float


class PoseEstimator:
    """Analyzes COCO 17 keypoints to estimate torso orientation and body posture."""

    def __init__(
        self,
        keypoint_conf_threshold: float = DEFAULT_CONFIG.detection.keypoint_conf_threshold,
    ) -> None:
        self._kp_conf = keypoint_conf_threshold

    def analyze(
        self,
        keypoints: Optional[np.ndarray],
        bbox: Tuple[float, float, float, float],
    ) -> PoseAnalysis:
        """Estimate posture and torso angle, handling partially visible people."""
        x1, y1, x2, y2 = bbox
        width = max(1.0, x2 - x1)
        height = max(1.0, y2 - y1)
        aspect_ratio = round(width / height, 3)

        if keypoints is None or keypoints.shape[0] < 17:
            posture = PostureLabel.LYING if aspect_ratio >= 1.35 else PostureLabel.UNKNOWN
            return PoseAnalysis(
                posture=posture,
                torso_angle_deg=None,
                shoulder_mid=None,
                hip_mid=None,
                ankle_mid=None,
                bbox_aspect_ratio=aspect_ratio,
                visible_keypoints_count=0,
                confidence=0.0,
            )

        visible_mask = keypoints[:, 2] >= self._kp_conf
        visible_count = int(np.sum(visible_mask))
        mean_conf = float(np.mean(keypoints[visible_mask, 2])) if visible_count > 0 else 0.0

        shoulder_mid = self._pair_midpoint(keypoints, LEFT_SHOULDER, RIGHT_SHOULDER)
        hip_mid = self._pair_midpoint(keypoints, LEFT_HIP, RIGHT_HIP)
        knee_mid = self._pair_midpoint(keypoints, LEFT_KNEE, RIGHT_KNEE)
        ankle_mid = self._pair_midpoint(keypoints, LEFT_ANKLE, RIGHT_ANKLE)

        torso_angle: Optional[float] = None
        if shoulder_mid is not None and hip_mid is not None:
            dx = abs(shoulder_mid[0] - hip_mid[0])
            dy = abs(hip_mid[1] - shoulder_mid[1])
            # Angle from vertical axis: 0 deg is upright, 90 deg is horizontal
            torso_angle = round(math.degrees(math.atan2(dx, max(dy, 1e-5))), 1)

        posture = self._classify_posture(
            torso_angle=torso_angle,
            aspect_ratio=aspect_ratio,
            shoulder_mid=shoulder_mid,
            hip_mid=hip_mid,
            knee_mid=knee_mid,
            ankle_mid=ankle_mid,
        )

        return PoseAnalysis(
            posture=posture,
            torso_angle_deg=torso_angle,
            shoulder_mid=shoulder_mid,
            hip_mid=hip_mid,
            ankle_mid=ankle_mid,
            bbox_aspect_ratio=aspect_ratio,
            visible_keypoints_count=visible_count,
            confidence=round(mean_conf, 3),
        )

    def _pair_midpoint(
        self,
        keypoints: np.ndarray,
        idx_a: int,
        idx_b: int,
    ) -> Optional[Tuple[float, float]]:
        """Return midpoint of a left/right pair, falling back to single visible side."""
        pt_a = keypoints[idx_a]
        pt_b = keypoints[idx_b]
        valid_a = float(pt_a[2]) >= self._kp_conf
        valid_b = float(pt_b[2]) >= self._kp_conf

        if valid_a and valid_b:
            return ((float(pt_a[0]) + float(pt_b[0])) / 2.0, (float(pt_a[1]) + float(pt_b[1])) / 2.0)
        if valid_a:
            return (float(pt_a[0]), float(pt_a[1]))
        if valid_b:
            return (float(pt_b[0]), float(pt_b[1]))
        return None

    @staticmethod
    def _classify_posture(
        torso_angle: Optional[float],
        aspect_ratio: float,
        shoulder_mid: Optional[Tuple[float, float]],
        hip_mid: Optional[Tuple[float, float]],
        knee_mid: Optional[Tuple[float, float]],
        ankle_mid: Optional[Tuple[float, float]],
    ) -> PostureLabel:
        """Classify posture using torso angle, leg geometry, and aspect ratio."""
        if torso_angle is not None:
            if torso_angle >= 55.0:
                return PostureLabel.LYING

            # Upright or slightly leaned torso (< 55 deg): distinguish sitting vs standing
            if shoulder_mid is not None and hip_mid is not None:
                torso_len = math.hypot(
                    hip_mid[0] - shoulder_mid[0],
                    hip_mid[1] - shoulder_mid[1],
                )
                if knee_mid is not None and torso_len > 10.0:
                    thigh_dy = knee_mid[1] - hip_mid[1]
                    # When sitting, knees are roughly level with hips (small vertical drop)
                    if thigh_dy < 0.45 * torso_len:
                        return PostureLabel.SITTING

                if ankle_mid is not None and torso_len > 10.0:
                    leg_dy = ankle_mid[1] - hip_mid[1]
                    if leg_dy < 0.75 * torso_len:
                        return PostureLabel.SITTING
                    return PostureLabel.STANDING

            if aspect_ratio >= 0.85:
                return PostureLabel.SITTING
            return PostureLabel.STANDING

        # Partial visibility fallback when torso keypoints are occluded
        if aspect_ratio >= 1.35:
            return PostureLabel.LYING
        if aspect_ratio <= 0.65:
            return PostureLabel.STANDING
        return PostureLabel.UNKNOWN
