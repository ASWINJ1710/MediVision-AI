"""End-to-end virtual-camera video processing pipeline."""

from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional

import cv2
import numpy as np

from fall_config import AppConfig, DEFAULT_CONFIG
from core.bed_zone import BedZoneManager
from core.event_manager import EventManager, FallEvent
from core.fall_analyzer import FallAnalyzer, TrackFallAssessment
from core.person_detector import PersonDetector
from core.person_tracker import PersonTracker
from core.pose_estimator import PoseEstimator
from core.video_stream import PlaybackState, VirtualCameraStream
from services.alert_service import AlertService
from services.report_service import ReportService
from utils.drawing import annotate_frame
from utils.metrics import FPSMeter
from utils.video_utils import VideoMetadata


@dataclass
class ProcessedFrameResult:
    """Output of processing a single frame from the virtual camera."""

    frame_index: int
    timestamp_sec: float
    annotated_frame: np.ndarray
    assessments: List[TrackFallAssessment]
    alert_summary: Dict[str, object]
    processing_fps: float
    new_events: List[FallEvent]


class VideoProcessor:
    """Orchestrates virtual-camera reading, YOLO Pose + ByteTrack, fall analysis, and exports."""

    def __init__(self, config: AppConfig = DEFAULT_CONFIG) -> None:
        self._config = config
        self._config.paths.ensure_dirs()

        self.stream = VirtualCameraStream(config.video)
        self.detector = PersonDetector(config.detection)
        self.tracker = PersonTracker(self.detector)
        self.pose_estimator = PoseEstimator(config.detection.keypoint_conf_threshold)
        self.zone_manager = BedZoneManager(config.paths.zones_dir)
        self.fall_analyzer = FallAnalyzer(config.fall)
        self.event_manager = EventManager(config.paths.output_snapshots_dir)
        self.alert_service = AlertService()
        self.report_service = ReportService(config.paths.output_reports_dir)
        self.fps_meter = FPSMeter()

        self._writer: Optional[cv2.VideoWriter] = None
        self._output_video_path: Optional[Path] = None
        self._videos_processed_count: int = 0
        self._video_counted: bool = False

    @property
    def output_video_path(self) -> Optional[Path]:
        """Return path of the most recently created annotated MP4, if any."""
        return self._output_video_path

    def load_video(self, video_path: str | Path, save_annotated_video: bool = True) -> VideoMetadata:
        """Load an MP4 video, reset per-video state, and optionally open MP4 writer."""
        self._close_writer()
        metadata = self.stream.load(video_path)
        self.tracker.reset()
        self.fall_analyzer.reset()
        self.event_manager.reset_video_cooldowns()
        self.fps_meter.reset()
        self._video_counted = False

        if save_annotated_video:
            out_name = f"{metadata.path.stem}_annotated.mp4"
            out_path = self._config.paths.output_videos_dir / out_name
            fourcc = cv2.VideoWriter_fourcc(*"mp4v")
            self._writer = cv2.VideoWriter(
                str(out_path),
                fourcc,
                metadata.fps,
                (metadata.width, metadata.height),
            )
            self._output_video_path = out_path if self._writer.isOpened() else None
        else:
            self._output_video_path = None

        return metadata

    def play(self) -> None:
        self.stream.play()

    def pause(self) -> None:
        self.stream.pause()

    def stop(self) -> None:
        self.stream.stop()
        self.tracker.reset()
        self.fall_analyzer.reset()
        self.event_manager.reset_video_cooldowns()

    def restart(self) -> None:
        self.tracker.reset()
        self.fall_analyzer.reset()
        self.event_manager.reset_video_cooldowns()
        self.stream.restart()

    def set_speed(self, speed: float) -> float:
        return self.stream.set_speed(speed)

    def step_frame(self, respect_timing: bool = False) -> Optional[ProcessedFrameResult]:
        """Read and process the next frame from the virtual camera if playing."""
        packet = self.stream.read_next_frame(respect_timing=respect_timing)
        if packet is None:
            if self.stream.state == PlaybackState.ENDED:
                self._close_writer()
            return None

        if not self._video_counted:
            self._videos_processed_count += 1
            self._video_counted = True

        meta = self.stream.metadata
        assert meta is not None

        self.fps_meter.start_frame()
        tracked_people = self.tracker.update(packet.frame, packet.frame_index)

        assessments: List[TrackFallAssessment] = []
        for person in tracked_people:
            pose = self.pose_estimator.analyze(person.keypoints, person.bbox)
            assessment = self.fall_analyzer.analyze_person(
                person=person,
                pose=pose,
                zone_profile=self.zone_manager.profile,
                frame_width=meta.width,
                frame_height=meta.height,
                timestamp_sec=packet.timestamp_sec,
            )
            assessments.append(assessment)

        alert_summary = self.alert_service.evaluate_frame_alert(assessments)
        current_fps = self.fps_meter.end_frame()

        annotated = annotate_frame(
            frame=packet.frame,
            people=tracked_people,
            assessments=assessments,
            zone_profile=self.zone_manager.profile,
            overall_alert=str(alert_summary["alert_state"]),
            timestamp_sec=packet.timestamp_sec,
            processing_fps=current_fps,
            keypoint_conf_threshold=self._config.detection.keypoint_conf_threshold,
        )

        new_events = self.event_manager.process_assessments(
            assessments=assessments,
            annotated_frame=annotated,
            video_name=meta.path.name,
            frame_index=packet.frame_index,
            timestamp_sec=packet.timestamp_sec,
        )

        if self._writer is not None and self._writer.isOpened():
            self._writer.write(annotated)

        return ProcessedFrameResult(
            frame_index=packet.frame_index,
            timestamp_sec=packet.timestamp_sec,
            annotated_frame=annotated,
            assessments=assessments,
            alert_summary=alert_summary,
            processing_fps=current_fps,
            new_events=new_events,
        )

    def process_all(self) -> List[ProcessedFrameResult]:
        """Play and process the entire loaded video sequentially."""
        results: List[ProcessedFrameResult] = []
        self.play()
        while True:
            res = self.step_frame(respect_timing=False)
            if res is None:
                break
            results.append(res)
        self._close_writer()
        return results

    def export_csv(self, filename: str | None = None) -> Path:
        """Export recorded fall event history to CSV."""
        return self.report_service.export_events_csv(self.event_manager.events, filename=filename)

    def get_analytics(self) -> Dict[str, object]:
        """Return live analytics summary."""
        return self.report_service.build_analytics_summary(
            total_videos_processed=self._videos_processed_count,
            total_people_detected=self.tracker.total_unique_ids,
            events=self.event_manager.events,
            processing_fps=self.fps_meter.fps,
        )

    def _close_writer(self) -> None:
        if self._writer is not None:
            self._writer.release()
            self._writer = None

    def release(self) -> None:
        """Release stream and writer resources."""
        self._close_writer()
        self.stream.release()
