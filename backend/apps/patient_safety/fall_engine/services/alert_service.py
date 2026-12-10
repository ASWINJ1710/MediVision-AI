"""Alert state aggregation and decision-support status formatting."""

from typing import Dict, List

from core.event_manager import CLINICAL_DISCLAIMER
from core.fall_analyzer import AlertState, TrackFallAssessment

_SEVERITY_ORDER: Dict[AlertState, int] = {
    AlertState.NORMAL: 0,
    AlertState.MONITORING: 1,
    AlertState.POSSIBLE_FALL: 2,
    AlertState.FALL_DETECTED: 3,
}


class AlertService:
    """Computes the overall frame alert state from per-person assessments."""

    def evaluate_frame_alert(self, assessments: List[TrackFallAssessment]) -> Dict[str, object]:
        """Return highest-severity alert state and clinical advisory metadata."""
        highest = AlertState.NORMAL
        highest_risk = 0.0
        flagged_ids: List[int] = []

        for item in assessments:
            if _SEVERITY_ORDER[item.alert_state] > _SEVERITY_ORDER[highest]:
                highest = item.alert_state
            if item.fall_risk_score > highest_risk:
                highest_risk = item.fall_risk_score
            if item.alert_state in (AlertState.POSSIBLE_FALL, AlertState.FALL_DETECTED):
                flagged_ids.append(item.track_id)

        return {
            "alert_state": highest.value,
            "highest_risk_score": round(highest_risk, 3),
            "flagged_track_ids": flagged_ids,
            "advisory_note": CLINICAL_DISCLAIMER,
        }
