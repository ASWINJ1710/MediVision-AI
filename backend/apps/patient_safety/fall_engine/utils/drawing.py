"""OpenCV annotation utilities for zones, person boxes, pose skeletons, and alerts."""

from typing import Dict, List, Optional, Tuple

import cv2
import numpy as np

from core.bed_zone import ZoneProfile
from core.fall_analyzer import AlertState, TrackFallAssessment
from core.person_tracker import TrackedPerson

# BGR color palette
_ALERT_COLORS: Dict[AlertState, Tuple[int, int, int]] = {
    AlertState.NORMAL: (80, 200, 120),        # Emerald green
    AlertState.MONITORING: (230, 180, 50),    # Cyan-blue
    AlertState.POSSIBLE_FALL: (0, 165, 255),  # Amber-orange
    AlertState.FALL_DETECTED: (60, 60, 240),  # Red
}

_ZONE_COLORS: Dict[str, Tuple[int, int, int]] = {
    "bed": (210, 140, 40),    # Steel blue
    "floor": (140, 140, 60),  # Muted teal
}

# Standard COCO 17-keypoint skeleton edges
_SKELETON_EDGES: Tuple[Tuple[int, int], ...] = (
    (5, 6), (5, 7), (7, 9), (6, 8), (8, 10),
    (5, 11), (6, 12), (11, 12),
    (11, 13), (13, 15), (12, 14), (14, 16),
)


def draw_zones(frame: np.ndarray, zone_profile: ZoneProfile) -> np.ndarray:
    """Overlay bed and floor zone polygons onto the frame."""
    h, w = frame.shape[:2]
    if not zone_profile.zones:
        return frame

    overlay = frame.copy()
    for zone in zone_profile.zones:
        poly = zone.to_pixel_polygon(w, h)
        color = _ZONE_COLORS.get(zone.zone_type, (180, 180, 180))
        cv2.fillPoly(overlay, [poly], color)
        cv2.polylines(frame, [poly], isClosed=True, color=color, thickness=2)

        lx, ly = int(poly[0][0]) + 6, max(20, int(poly[0][1]) + 20)
        label = f"{zone.zone_type.upper()}: {zone.name}"
        cv2.putText(frame, label, (lx, ly), cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 2)

    return cv2.addWeighted(overlay, 0.16, frame, 0.84, 0)


def draw_pose_skeleton(
    frame: np.ndarray,
    keypoints: Optional[np.ndarray],
    conf_threshold: float = 0.3,
) -> None:
    """Draw COCO pose keypoints and limb connections on the frame."""
    if keypoints is None or keypoints.shape[0] < 17:
        return

    for idx_a, idx_b in _SKELETON_EDGES:
        pa, pb = keypoints[idx_a], keypoints[idx_b]
        if pa[2] >= conf_threshold and pb[2] >= conf_threshold:
            cv2.line(
                frame,
                (int(pa[0]), int(pa[1])),
                (int(pb[0]), int(pb[1])),
                (220, 220, 220),
                2,
            )

    for pt in keypoints:
        if pt[2] >= conf_threshold:
            cv2.circle(frame, (int(pt[0]), int(pt[1])), 3, (0, 230, 230), -1)


def annotate_frame(
    frame: np.ndarray,
    people: List[TrackedPerson],
    assessments: List[TrackFallAssessment],
    zone_profile: ZoneProfile,
    overall_alert: str,
    timestamp_sec: float,
    processing_fps: float,
    keypoint_conf_threshold: float = 0.3,
) -> np.ndarray:
    """Render zones, bounding boxes, track IDs, pose skeletons, and HUD status."""
    canvas = frame.copy()
    canvas = draw_zones(canvas, zone_profile)

    by_id: Dict[int, TrackFallAssessment] = {a.track_id: a for a in assessments}

    for person in people:
        assessment = by_id.get(person.track_id)
        alert_state = assessment.alert_state if assessment else AlertState.NORMAL
        color = _ALERT_COLORS.get(alert_state, (80, 200, 120))

        draw_pose_skeleton(canvas, person.keypoints, conf_threshold=keypoint_conf_threshold)

        x1, y1, x2, y2 = [int(round(v)) for v in person.bbox]
        cv2.rectangle(canvas, (x1, y1), (x2, y2), color, 2)

        primary_label = f"PERSON | ID:{person.track_id} | {alert_state.value}"
        if assessment is not None:
            sub_label = (
                f"{assessment.posture.value.upper()} | "
                f"Risk:{assessment.fall_risk_score:.2f} | "
                f"Det:{assessment.detection_confidence:.2f}"
            )
        else:
            sub_label = f"Det:{person.confidence:.2f}"

        ty = max(24, y1 - 8)
        cv2.rectangle(
            canvas,
            (x1, max(0, ty - 20)),
            (min(canvas.shape[1], x1 + max(len(primary_label) * 8, 220)), ty + 4),
            color,
            -1,
        )
        cv2.putText(
            canvas,
            primary_label,
            (x1 + 4, ty - 4),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.48,
            (15, 15, 15),
            2,
        )
        cv2.putText(
            canvas,
            sub_label,
            (x1 + 4, min(canvas.shape[0] - 8, y2 + 16)),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.45,
            color,
            1,
        )

    # Top status bar
    hud_color = (60, 60, 240) if overall_alert == AlertState.FALL_DETECTED.value else (30, 35, 45)
    cv2.rectangle(canvas, (0, 0), (canvas.shape[1], 32), hud_color, -1)
    hud_text = (
        f"MEDIVISION-AI FALL MONITOR | STATUS: {overall_alert} | "
        f"T: {timestamp_sec:.2f}s | FPS: {processing_fps:.1f}"
    )
    cv2.putText(
        canvas,
        hud_text,
        (10, 22),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.55,
        (245, 245, 245),
        2,
    )
    return canvas
