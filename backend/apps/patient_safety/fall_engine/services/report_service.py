"""CSV report export and analytics aggregation service."""

import csv
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List

from fall_config import DEFAULT_CONFIG
from core.event_manager import FallEvent


class ReportService:
    """Generates CSV event reports and summary analytics."""

    CSV_FIELDS = [
        "event_id",
        "video_name",
        "track_id",
        "alert_state",
        "activity",
        "video_timestamp_sec",
        "frame_index",
        "fall_risk_score",
        "detection_confidence",
        "zone_location",
        "snapshot_path",
        "recorded_at_iso",
        "advisory_note",
    ]

    def __init__(self, reports_dir: Path = DEFAULT_CONFIG.paths.output_reports_dir) -> None:
        self._reports_dir = Path(reports_dir)
        self._reports_dir.mkdir(parents=True, exist_ok=True)

    def export_events_csv(
        self,
        events: List[FallEvent],
        filename: str | None = None,
    ) -> Path:
        """Export recorded fall events to a CSV file and return its path."""
        if not filename:
            stamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
            filename = f"fall_events_{stamp}.csv"

        out_path = self._reports_dir / filename
        with out_path.open("w", newline="", encoding="utf-8") as fh:
            writer = csv.DictWriter(fh, fieldnames=self.CSV_FIELDS)
            writer.writeheader()
            for event in events:
                writer.writerow(asdict(event))
        return out_path

    @staticmethod
    def build_analytics_summary(
        total_videos_processed: int,
        total_people_detected: int,
        events: List[FallEvent],
        processing_fps: float,
    ) -> Dict[str, object]:
        """Build analytics dictionary for UI display and API responses."""
        possible_falls = sum(1 for e in events if e.alert_state == "POSSIBLE FALL")
        confirmed_falls = sum(1 for e in events if e.alert_state == "FALL DETECTED")
        return {
            "total_videos_processed": total_videos_processed,
            "total_people_detected": total_people_detected,
            "total_possible_falls": possible_falls,
            "total_confirmed_falls": confirmed_falls,
            "processing_fps": round(processing_fps, 2),
            "event_timestamps": [e.video_timestamp_sec for e in events],
        }
