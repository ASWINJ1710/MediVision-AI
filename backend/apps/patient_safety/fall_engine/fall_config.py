"""Central configuration for the standalone Patient Fall Detection engine."""

from dataclasses import dataclass, field
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent


@dataclass
class PathConfig:
    """Filesystem paths for models, outputs, and zone configs."""

    base_dir: Path = BASE_DIR
    models_dir: Path = BASE_DIR / "models"
    outputs_dir: Path = BASE_DIR / "outputs"
    output_videos_dir: Path = BASE_DIR / "outputs" / "videos"
    output_snapshots_dir: Path = BASE_DIR / "outputs" / "snapshots"
    output_reports_dir: Path = BASE_DIR / "outputs" / "reports"
    zones_dir: Path = BASE_DIR / "outputs" / "zones"

    def ensure_dirs(self) -> None:
        """Create required directories if they do not exist."""
        for directory in (
            self.models_dir,
            self.outputs_dir,
            self.output_videos_dir,
            self.output_snapshots_dir,
            self.output_reports_dir,
            self.zones_dir,
        ):
            directory.mkdir(parents=True, exist_ok=True)


@dataclass
class VideoConfig:
    """Video input and virtual-camera playback settings."""

    allowed_extensions: tuple[str, ...] = (".mp4",)
    default_fps: float = 30.0
    min_speed: float = 0.25
    max_speed: float = 4.0
    default_speed: float = 1.0
    max_consecutive_bad_frames: int = 10


@dataclass
class DetectionConfig:
    """YOLO Pose detection and ByteTrack tracking settings."""

    model_path: Path = BASE_DIR / "models" / "yolo26n-pose.pt"
    conf_threshold: float = 0.35
    iou_threshold: float = 0.45
    imgsz: int = 640
    tracker_config: str = "bytetrack.yaml"
    keypoint_conf_threshold: float = 0.30
    device: str = ""  # Empty string lets Ultralytics auto-select GPU or CPU


@dataclass
class FallConfig:
    """Temporal fall-detection thresholds and confirmation parameters."""

    torso_lying_angle_deg: float = 55.0
    torso_leaning_angle_deg: float = 35.0
    sudden_drop_velocity_norm: float = 0.25  # normalized image height per second
    bed_exit_memory_sec: float = 5.0
    possible_fall_min_frames: int = 3
    confirm_min_frames: int = 8
    confirm_min_duration_sec: float = 0.5
    recovery_min_frames: int = 5


@dataclass
class AppConfig:
    """Top-level configuration container."""

    paths: PathConfig = field(default_factory=PathConfig)
    video: VideoConfig = field(default_factory=VideoConfig)
    detection: DetectionConfig = field(default_factory=DetectionConfig)
    fall: FallConfig = field(default_factory=FallConfig)


DEFAULT_CONFIG = AppConfig()
