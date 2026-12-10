"""Multi-object person tracking wrapper maintaining stable track IDs."""

from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

import numpy as np

from core.person_detector import PersonDetection, PersonDetector


@dataclass
class TrackedPerson:
    """Tracked person state for a single video frame."""

    track_id: int
    bbox: Tuple[float, float, float, float]
    confidence: float
    keypoints: Optional[np.ndarray]
    center: Tuple[float, float]
    frames_seen: int
    last_seen_frame: int


class PersonTracker:
    """Maintains stable person IDs across frames and deduplicates detections."""

    def __init__(self, detector: PersonDetector) -> None:
        self._detector = detector
        self._frames_seen: Dict[int, int] = {}
        self._last_seen_frame: Dict[int, int] = {}
        self._fallback_id_counter: int = -1

    @property
    def total_unique_ids(self) -> int:
        """Return count of unique positive track IDs observed so far."""
        return sum(1 for tid in self._frames_seen if tid >= 0)

    def reset(self) -> None:
        """Reset tracking state for a new video or stream restart."""
        self._frames_seen.clear()
        self._last_seen_frame.clear()
        self._fallback_id_counter = -1
        self._detector.reset_tracker()

    def update(self, frame: np.ndarray, frame_index: int) -> List[TrackedPerson]:
        """Detect and track people in the given frame, returning deduplicated tracks."""
        raw_detections = self._detector.detect_and_track(frame, persist=True)
        deduped = self._deduplicate_by_track_id(raw_detections)

        tracked: List[TrackedPerson] = []
        for det in deduped:
            tid = det.track_id
            if tid is None:
                tid = self._fallback_id_counter
                self._fallback_id_counter -= 1

            self._frames_seen[tid] = self._frames_seen.get(tid, 0) + 1
            self._last_seen_frame[tid] = frame_index

            x1, y1, x2, y2 = det.bbox
            cx = (x1 + x2) / 2.0
            cy = (y1 + y2) / 2.0

            tracked.append(
                TrackedPerson(
                    track_id=tid,
                    bbox=det.bbox,
                    confidence=det.confidence,
                    keypoints=det.keypoints,
                    center=(cx, cy),
                    frames_seen=self._frames_seen[tid],
                    last_seen_frame=frame_index,
                )
            )
        return tracked

    @staticmethod
    def _deduplicate_by_track_id(detections: List[PersonDetection]) -> List[PersonDetection]:
        """Keep only the highest-confidence detection if a track_id appears twice."""
        by_id: Dict[int, PersonDetection] = {}
        untracked: List[PersonDetection] = []

        for det in detections:
            if det.track_id is None:
                untracked.append(det)
                continue
            existing = by_id.get(det.track_id)
            if existing is None or det.confidence > existing.confidence:
                by_id[det.track_id] = det

        return list(by_id.values()) + untracked
