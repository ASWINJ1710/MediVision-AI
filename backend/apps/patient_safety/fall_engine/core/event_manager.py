"""Event recording and snapshot capture decoupled from AI inference."""

from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional, Tuple
import uuid

import cv2
import numpy as np

from fall_config import DEFAULT_CONFIG
from core.fall_analyzer import AlertState, TrackFallAssessment

CLINICAL_DISCLAIMER = (
    "Decision-support notification only; not a substitute for clinical assessment."
)


@dataclass
class FallEvent:
    """Recorded fall or possible-fall event with timestamp and snapshot."""

    event_id: str
    video_name: str
    track_id: int
    alert_state: str
    activity: str
    video_timestamp_sec: float
    frame_index: int
    fall_risk_score: float
    detection_confidence: float
    zone_location: str
    snapshot_path: Optional[str]
    recorded_at_iso: str
    advisory_note: str = CLINICAL_DISCLAIMER


class EventManager:
    """Records fall events with cooldown deduplication and saves event snapshots."""

    def __init__(
        self,
        snapshots_dir: Path = DEFAULT_CONFIG.paths.output_snapshots_dir,
        cooldown_sec: float = 5.0,
    ) -> None:
        self._snapshots_dir = Path(snapshots_dir)
        self._snapshots_dir.mkdir(parents=True, exist_ok=True)
        self._cooldown_sec = cooldown_sec
        self._events: List[FallEvent] = []
        self._last_recorded_at: Dict[Tuple[int, str], float] = {}

    @property
    def events(self) -> List[FallEvent]:
        """Return all recorded events in chronological order."""
        return list(self._events)

    @property
    def total_possible_falls(self) -> int:
        """Return count of recorded POSSIBLE FALL events."""
        return sum(1 for e in self._events if e.alert_state == AlertState.POSSIBLE_FALL.value)

    @property
    def total_confirmed_falls(self) -> int:
        """Return count of recorded FALL DETECTED events."""
        return sum(1 for e in self._events if e.alert_state == AlertState.FALL_DETECTED.value)

    def clear_history(self) -> None:
        """Clear recorded events and cooldowns."""
        self._events.clear()
        self._last_recorded_at.clear()

    def reset_video_cooldowns(self) -> None:
        """Reset per-track cooldowns when loading or restarting a video."""
        self._last_recorded_at.clear()

    def process_assessments(
        self,
        assessments: List[TrackFallAssessment],
        annotated_frame: np.ndarray,
        video_name: str,
        frame_index: int,
        timestamp_sec: float,
    ) -> List[FallEvent]:
        """Record new POSSIBLE FALL or FALL DETECTED events respecting cooldowns."""
        newly_recorded: List[FallEvent] = []

        for item in assessments:
            if item.alert_state not in (AlertState.POSSIBLE_FALL, AlertState.FALL_DETECTED):
                continue

            key = (item.track_id, item.alert_state.value)
            last_ts = self._last_recorded_at.get(key)
            if last_ts is not None and (timestamp_sec - last_ts) < self._cooldown_sec:
                continue

            self._last_recorded_at[key] = timestamp_sec
            snapshot_path = self._save_snapshot(
                annotated_frame=annotated_frame,
                video_name=video_name,
                track_id=item.track_id,
                frame_index=frame_index,
                alert_state=item.alert_state,
            )

            event = FallEvent(
                event_id=uuid.uuid4().hex[:10],
                video_name=video_name,
                track_id=item.track_id,
                alert_state=item.alert_state.value,
                activity=item.activity,
                video_timestamp_sec=round(timestamp_sec, 3),
                frame_index=frame_index,
                fall_risk_score=item.fall_risk_score,
                detection_confidence=item.detection_confidence,
                zone_location=item.zone_location,
                snapshot_path=str(snapshot_path) if snapshot_path else None,
                recorded_at_iso=datetime.now(timezone.utc).isoformat(),
            )
            self._events.append(event)
            newly_recorded.append(event)

        return newly_recorded

    def _save_snapshot(
        self,
        annotated_frame: np.ndarray,
        video_name: str,
        track_id: int,
        frame_index: int,
        alert_state: AlertState,
    ) -> Optional[Path]:
        """Save an annotated JPEG snapshot for a fall event."""
        stem = "".join(ch if (ch.isalnum() or ch in ("-", "_")) else "_" for ch in Path(video_name).stem)
        tag = "fall" if alert_state == AlertState.FALL_DETECTED else "possible"
        filename = f"{stem}_id{track_id}_f{frame_index}_{tag}_{uuid.uuid4().hex[:6]}.jpg"
        out_path = self._snapshots_dir / filename
        ok = cv2.imwrite(str(out_path), annotated_frame)
        return out_path if ok else None
