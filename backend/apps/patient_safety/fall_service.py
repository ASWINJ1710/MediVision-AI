"""Django service wrapper around the standalone Patient Fall Detection engine."""

from dataclasses import asdict
from pathlib import Path
import sys
import threading
import time
from typing import Optional

import cv2

FALL_ENGINE_DIR = Path(__file__).resolve().parent / "fall_engine"
if str(FALL_ENGINE_DIR) not in sys.path:
    sys.path.insert(0, str(FALL_ENGINE_DIR))

from fall_config import DEFAULT_CONFIG  # noqa: E402
from core.video_stream import PlaybackState  # noqa: E402
from services.alert_service import AlertService  # noqa: E402
from utils.drawing import annotate_frame  # noqa: E402

from .models import PatientSafetyAnalysis  # noqa: E402


class DjangoFallRuntime:
    """Thread-safe singleton managing VideoProcessor and DB result persistence."""

    def __init__(self) -> None:
        self.lock = threading.Lock()
        self._processor = None
        self.alert_service = AlertService()
        self.latest_jpeg: Optional[bytes] = None
        self.latest_assessments: list[dict] = []
        self.latest_alert: dict = self.alert_service.evaluate_frame_alert([])
        self.latest_timestamp_sec: float = 0.0
        self.latest_frame_index: int = 0
        self.current_analysis_id: Optional[int] = None
        self._stop_event = threading.Event()
        self._worker: Optional[threading.Thread] = None

    def get_processor(self):
        """Lazily initialize VideoProcessor so Django startup/checks do not load YOLO weights."""
        if self._processor is None:
            from services.video_processor import VideoProcessor  # noqa: E402

            self._processor = VideoProcessor(DEFAULT_CONFIG)
        return self._processor

    @property
    def has_processor(self) -> bool:
        return self._processor is not None

    def ensure_worker_started(self) -> None:
        """Start the background virtual-camera loop once."""
        if self._worker is not None and self._worker.is_alive():
            return
        self._stop_event.clear()
        self._worker = threading.Thread(target=self._run_loop, daemon=True)
        self._worker.start()

    def _run_loop(self) -> None:
        while not self._stop_event.is_set():
            with self.lock:
                if self._processor is not None and self._processor.stream.state == PlaybackState.PLAYING:
                    res = self._processor.step_frame(respect_timing=True)
                    if res is not None:
                        self._encode_and_store(
                            res.annotated_frame,
                            res.frame_index,
                            res.timestamp_sec,
                            [asdict(a) for a in res.assessments],
                            res.alert_summary,
                        )
                    if self._processor.stream.state == PlaybackState.ENDED:
                        self.sync_analysis_to_db(completed=True)
                    continue
            time.sleep(0.03)

    def sync_analysis_to_db(self, completed: bool = False) -> None:
        """Persist current analytics and fall events into PatientSafetyAnalysis.result."""
        if self.current_analysis_id is None or self._processor is None:
            return
        try:
            analysis = PatientSafetyAnalysis.objects.get(pk=self.current_analysis_id)
            analysis.status = (
                PatientSafetyAnalysis.Status.COMPLETED
                if completed
                else PatientSafetyAnalysis.Status.PROCESSING
            )
            analysis.result = {
                "analytics": self._processor.get_analytics(),
                "events": [asdict(e) for e in self._processor.event_manager.events[-50:]],
            }
            analysis.save(update_fields=["status", "result", "updated_at"])
        except PatientSafetyAnalysis.DoesNotExist:
            pass

    def render_preview_frame(self) -> None:
        """Render current frame with configured bed/floor zones."""
        if self._processor is None:
            return
        meta = self._processor.stream.metadata
        if meta is None:
            return
        cap = cv2.VideoCapture(str(meta.path))
        try:
            cap.set(cv2.CAP_PROP_POS_FRAMES, self._processor.stream.current_frame_index)
            ok, frame = cap.read()
            if ok and frame is not None:
                annotated = annotate_frame(
                    frame=frame,
                    people=[],
                    assessments=[],
                    zone_profile=self._processor.zone_manager.profile,
                    overall_alert=str(self.latest_alert.get("alert_state", "NORMAL")),
                    timestamp_sec=self.latest_timestamp_sec,
                    processing_fps=self._processor.fps_meter.fps,
                )
                self._encode_and_store(
                    annotated,
                    self._processor.stream.current_frame_index,
                    self.latest_timestamp_sec,
                    [],
                    self.latest_alert,
                )
        finally:
            cap.release()

    def _encode_and_store(
        self,
        frame,
        frame_index: int,
        timestamp_sec: float,
        assessments: list[dict],
        alert_summary: dict,
    ) -> None:
        ok, buf = cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, 85])
        if ok:
            self.latest_jpeg = buf.tobytes()
        self.latest_frame_index = frame_index
        self.latest_timestamp_sec = timestamp_sec
        self.latest_assessments = assessments
        self.latest_alert = alert_summary


fall_runtime = DjangoFallRuntime()
