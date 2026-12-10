"""Temporal patient fall detection analyzer."""

from collections import deque
from dataclasses import dataclass, field
from enum import Enum
from typing import Deque, Dict, Literal, Optional, Tuple

from fall_config import DEFAULT_CONFIG, FallConfig
from core.bed_zone import ZoneProfile
from core.person_tracker import TrackedPerson
from core.pose_estimator import PoseAnalysis, PostureLabel


class AlertState(str, Enum):
    """Alert severity levels for patient fall monitoring."""

    NORMAL = "NORMAL"
    MONITORING = "MONITORING"
    POSSIBLE_FALL = "POSSIBLE FALL"
    FALL_DETECTED = "FALL DETECTED"


ActivityState = Literal[
    "lying_on_bed",
    "sitting_on_bed",
    "standing_beside_bed",
    "getting_out_of_bed",
    "possible_fall",
    "confirmed_fall",
    "lying_on_floor",
    "monitoring",
]


@dataclass
class TrackFallAssessment:
    """Per-person fall analysis result for the current frame."""

    track_id: int
    alert_state: AlertState
    activity: ActivityState
    posture: PostureLabel
    zone_location: Literal["bed", "floor", "outside"]
    fall_risk_score: float  # 0.0 to 1.0 (distinct from YOLO detection confidence)
    detection_confidence: float
    torso_angle_deg: Optional[float]
    downward_velocity_norm: float
    abnormal_frames: int
    abnormal_duration_sec: float
    reason: str


@dataclass
class _MotionSample:
    timestamp_sec: float
    anchor_y_norm: float
    posture: PostureLabel
    zone_location: Literal["bed", "floor", "outside"]


@dataclass
class _TrackTemporalState:
    history: Deque[_MotionSample] = field(default_factory=lambda: deque(maxlen=30))
    last_bed_timestamp: Optional[float] = None
    abnormal_frames: int = 0
    abnormal_start_time: Optional[float] = None
    recovery_frames: int = 0
    confirmed_fall: bool = False


class FallAnalyzer:
    """Evaluates tracked people over time to distinguish normal bed behavior from falls."""

    def __init__(self, config: FallConfig = DEFAULT_CONFIG.fall) -> None:
        self._config = config
        self._tracks: Dict[int, _TrackTemporalState] = {}

    def reset(self) -> None:
        """Clear all per-track temporal state."""
        self._tracks.clear()

    def analyze_person(
        self,
        person: TrackedPerson,
        pose: PoseAnalysis,
        zone_profile: ZoneProfile,
        frame_width: int,
        frame_height: int,
        timestamp_sec: float,
    ) -> TrackFallAssessment:
        """Evaluate a tracked person's posture, zone, velocity, and temporal persistence."""
        state = self._tracks.setdefault(person.track_id, _TrackTemporalState())
        h = max(1.0, float(frame_height))

        anchor_px = pose.hip_mid if pose.hip_mid is not None else person.center
        anchor_y_norm = anchor_px[1] / h
        zone_loc = zone_profile.classify_bbox(
            bbox=person.bbox,
            frame_width=frame_width,
            frame_height=frame_height,
            anchor_point=anchor_px,
        )

        downward_vel = self._compute_downward_velocity(state.history, timestamp_sec, anchor_y_norm)
        state.history.append(
            _MotionSample(
                timestamp_sec=timestamp_sec,
                anchor_y_norm=anchor_y_norm,
                posture=pose.posture,
                zone_location=zone_loc,
            )
        )

        if zone_loc == "bed":
            state.last_bed_timestamp = timestamp_sec

        recently_in_bed = (
            state.last_bed_timestamp is not None
            and (timestamp_sec - state.last_bed_timestamp) <= self._config.bed_exit_memory_sec
        )
        sudden_drop = downward_vel >= self._config.sudden_drop_velocity_norm
        is_horizontal = (
            pose.posture == PostureLabel.LYING
            or (
                pose.torso_angle_deg is not None
                and pose.torso_angle_deg >= self._config.torso_lying_angle_deg
            )
        )

        # Case 1: Person is inside the bed zone — lying/sitting on bed is normal, never a fall.
        if zone_loc == "bed":
            self._apply_recovery(state)
            if pose.posture == PostureLabel.LYING:
                return self._build_assessment(
                    person, pose, zone_loc, downward_vel, state,
                    AlertState.NORMAL, "lying_on_bed", 0.05,
                    "Patient lying normally in bed zone",
                )
            if pose.posture == PostureLabel.SITTING:
                leaning = (
                    pose.torso_angle_deg is not None
                    and pose.torso_angle_deg >= self._config.torso_leaning_angle_deg
                )
                return self._build_assessment(
                    person, pose, zone_loc, downward_vel, state,
                    AlertState.MONITORING if leaning else AlertState.NORMAL,
                    "sitting_on_bed",
                    0.22 if leaning else 0.10,
                    "Patient sitting on bed" + (" (leaning forward)" if leaning else ""),
                )
            return self._build_assessment(
                person, pose, zone_loc, downward_vel, state,
                AlertState.MONITORING if recently_in_bed else AlertState.NORMAL,
                "getting_out_of_bed" if recently_in_bed else "standing_beside_bed",
                0.20,
                "Patient upright in/near bed zone",
            )

        # Case 2: Outside bed zone (floor or outside) and horizontal/lying -> fall candidate.
        if is_horizontal:
            state.recovery_frames = 0
            state.abnormal_frames += 1
            if state.abnormal_start_time is None:
                state.abnormal_start_time = timestamp_sec

            abnormal_dur = max(0.0, timestamp_sec - state.abnormal_start_time)
            risk = self._compute_fall_risk(
                is_horizontal=True,
                zone_loc=zone_loc,
                sudden_drop=sudden_drop,
                recently_in_bed=recently_in_bed,
                abnormal_frames=state.abnormal_frames,
            )

            confirmed_by_frames = state.abnormal_frames >= self._config.confirm_min_frames
            confirmed_by_time = abnormal_dur >= self._config.confirm_min_duration_sec

            if state.confirmed_fall or (confirmed_by_frames and confirmed_by_time):
                state.confirmed_fall = True
                return self._build_assessment(
                    person, pose, zone_loc, downward_vel, state,
                    AlertState.FALL_DETECTED, "confirmed_fall", risk,
                    f"Confirmed horizontal posture in {zone_loc} zone ({state.abnormal_frames} frames)",
                )

            if state.abnormal_frames >= self._config.possible_fall_min_frames or sudden_drop:
                return self._build_assessment(
                    person, pose, zone_loc, downward_vel, state,
                    AlertState.POSSIBLE_FALL, "possible_fall", risk,
                    f"Possible fall: horizontal in {zone_loc} zone",
                )

            return self._build_assessment(
                person, pose, zone_loc, downward_vel, state,
                AlertState.MONITORING, "lying_on_floor", risk,
                "Monitoring low/horizontal posture outside bed",
            )

        # Case 3: Upright/sitting outside bed, but sudden downward drop occurred.
        if sudden_drop and (zone_loc == "floor" or recently_in_bed):
            state.recovery_frames = 0
            state.abnormal_frames += 1
            if state.abnormal_start_time is None:
                state.abnormal_start_time = timestamp_sec
            return self._build_assessment(
                person, pose, zone_loc, downward_vel, state,
                AlertState.POSSIBLE_FALL, "possible_fall", 0.58,
                f"Sudden downward movement detected (v={downward_vel:.2f}/s)",
            )

        # Case 4: Standing or sitting upright outside bed without sudden drop.
        self._apply_recovery(state)
        if state.confirmed_fall:
            return self._build_assessment(
                person, pose, zone_loc, downward_vel, state,
                AlertState.FALL_DETECTED, "confirmed_fall", 0.85,
                "Fall alert active pending recovery confirmation",
            )

        if recently_in_bed and pose.posture == PostureLabel.STANDING:
            return self._build_assessment(
                person, pose, zone_loc, downward_vel, state,
                AlertState.MONITORING, "getting_out_of_bed", 0.20,
                "Patient exited bed and is standing",
            )

        if pose.posture == PostureLabel.SITTING and zone_loc == "floor":
            return self._build_assessment(
                person, pose, zone_loc, downward_vel, state,
                AlertState.MONITORING, "monitoring", 0.35,
                "Patient sitting in floor zone",
            )

        return self._build_assessment(
            person, pose, zone_loc, downward_vel, state,
            AlertState.NORMAL, "standing_beside_bed", 0.05,
            "Patient standing normally",
        )

    def _apply_recovery(self, state: _TrackTemporalState) -> None:
        """Gradually clear abnormal/fall state after consecutive normal frames."""
        state.recovery_frames += 1
        if state.recovery_frames >= self._config.recovery_min_frames:
            state.abnormal_frames = 0
            state.abnormal_start_time = None
            state.confirmed_fall = False

    @staticmethod
    def _compute_downward_velocity(
        history: Deque[_MotionSample],
        now_sec: float,
        current_y_norm: float,
    ) -> float:
        """Compute downward vertical velocity (positive = moving down in image)."""
        if not history:
            return 0.0
        # Compare against sample ~0.25s to 0.5s ago when available, else oldest sample.
        ref = history[0]
        for sample in reversed(history):
            if now_sec - sample.timestamp_sec >= 0.2:
                ref = sample
                break
        dt = now_sec - ref.timestamp_sec
        if dt <= 1e-3:
            return 0.0
        return round((current_y_norm - ref.anchor_y_norm) / dt, 3)

    def _compute_fall_risk(
        self,
        is_horizontal: bool,
        zone_loc: Literal["bed", "floor", "outside"],
        sudden_drop: bool,
        recently_in_bed: bool,
        abnormal_frames: int,
    ) -> float:
        """Compute heuristic fall risk score in [0.0, 1.0] (not model confidence)."""
        score = 0.0
        if is_horizontal:
            score += 0.40
        if zone_loc == "floor":
            score += 0.25
        elif zone_loc == "outside":
            score += 0.15
        if sudden_drop:
            score += 0.15
        if recently_in_bed:
            score += 0.10
        temporal_boost = min(0.10, 0.02 * abnormal_frames)
        return round(min(1.0, score + temporal_boost), 3)

    @staticmethod
    def _build_assessment(
        person: TrackedPerson,
        pose: PoseAnalysis,
        zone_loc: Literal["bed", "floor", "outside"],
        downward_vel: float,
        state: _TrackTemporalState,
        alert_state: AlertState,
        activity: ActivityState,
        risk: float,
        reason: str,
    ) -> TrackFallAssessment:
        dur = (
            max(0.0, (state.history[-1].timestamp_sec - state.abnormal_start_time))
            if (state.abnormal_start_time is not None and state.history)
            else 0.0
        )
        return TrackFallAssessment(
            track_id=person.track_id,
            alert_state=alert_state,
            activity=activity,
            posture=pose.posture,
            zone_location=zone_loc,
            fall_risk_score=risk,
            detection_confidence=round(person.confidence, 3),
            torso_angle_deg=pose.torso_angle_deg,
            downward_velocity_norm=downward_vel,
            abnormal_frames=state.abnormal_frames,
            abnormal_duration_sec=round(dur, 3),
            reason=reason,
        )
