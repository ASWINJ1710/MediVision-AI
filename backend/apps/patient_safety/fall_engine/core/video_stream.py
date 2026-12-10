"""Virtual-camera video stream reader with playback controls and error handling."""

from dataclasses import dataclass
from enum import Enum
from pathlib import Path
import time
from typing import Optional

import cv2
import numpy as np

from fall_config import DEFAULT_CONFIG, VideoConfig
from utils.video_utils import VideoMetadata, extract_video_metadata


class PlaybackState(str, Enum):
    """Virtual camera playback states."""

    STOPPED = "stopped"
    PLAYING = "playing"
    PAUSED = "paused"
    ENDED = "ended"


@dataclass
class FramePacket:
    """Single decoded video frame with stream timing metadata."""

    frame_index: int
    timestamp_sec: float
    frame: np.ndarray
    skipped_bad_frames: int = 0


class VirtualCameraStream:
    """Reads an MP4 file sequentially like a live camera feed with playback controls."""

    def __init__(self, config: VideoConfig = DEFAULT_CONFIG.video) -> None:
        self._config = config
        self._cap: Optional[cv2.VideoCapture] = None
        self._metadata: Optional[VideoMetadata] = None
        self._state: PlaybackState = PlaybackState.STOPPED
        self._speed: float = config.default_speed
        self._current_frame_index: int = 0
        self._last_frame_emit_time: Optional[float] = None
        self._total_bad_frames_skipped: int = 0

    @property
    def metadata(self) -> Optional[VideoMetadata]:
        """Return metadata for the currently loaded video, if any."""
        return self._metadata

    @property
    def state(self) -> PlaybackState:
        """Return current playback state."""
        return self._state

    @property
    def speed(self) -> float:
        """Return current playback speed multiplier."""
        return self._speed

    @property
    def current_frame_index(self) -> int:
        """Return the index of the next frame to be read."""
        return self._current_frame_index

    @property
    def total_bad_frames_skipped(self) -> int:
        """Return total number of unreadable frames skipped during playback."""
        return self._total_bad_frames_skipped

    def load(self, video_path: str | Path) -> VideoMetadata:
        """Validate, inspect, and open a video file as a virtual camera stream."""
        self.release()
        metadata = extract_video_metadata(video_path, default_fps=self._config.default_fps)

        cap = cv2.VideoCapture(str(metadata.path))
        if not cap.isOpened():
            raise RuntimeError(f"Failed to open video stream: {metadata.path}")

        self._cap = cap
        self._metadata = metadata
        self._state = PlaybackState.STOPPED
        self._current_frame_index = 0
        self._last_frame_emit_time = None
        self._total_bad_frames_skipped = 0
        return metadata

    def play(self) -> None:
        """Start or resume playback. Restarts from frame 0 if the stream ended."""
        self._ensure_loaded()
        if self._state == PlaybackState.ENDED:
            self.seek(0)
        self._state = PlaybackState.PLAYING
        self._last_frame_emit_time = None

    def pause(self) -> None:
        """Pause playback while preserving the current frame position."""
        self._ensure_loaded()
        if self._state == PlaybackState.PLAYING:
            self._state = PlaybackState.PAUSED
            self._last_frame_emit_time = None

    def stop(self) -> None:
        """Stop playback and rewind to the beginning of the video."""
        self._ensure_loaded()
        self.seek(0)
        self._state = PlaybackState.STOPPED
        self._last_frame_emit_time = None

    def restart(self) -> None:
        """Rewind to frame 0 and immediately begin playing."""
        self._ensure_loaded()
        self.seek(0)
        self._state = PlaybackState.PLAYING
        self._last_frame_emit_time = None

    def set_speed(self, speed: float) -> float:
        """Set playback speed multiplier, clamped to configured bounds."""
        clamped = max(self._config.min_speed, min(self._config.max_speed, float(speed)))
        self._speed = round(clamped, 2)
        return self._speed

    def seek(self, frame_index: int) -> int:
        """Seek to a specific frame index within the loaded video."""
        self._ensure_loaded()
        assert self._cap is not None and self._metadata is not None

        max_idx = max(0, self._metadata.frame_count - 1) if self._metadata.frame_count > 0 else 0
        target = max(0, min(int(frame_index), max_idx)) if self._metadata.frame_count > 0 else 0
        self._cap.set(cv2.CAP_PROP_POS_FRAMES, target)
        self._current_frame_index = target
        return target

    def read_next_frame(self, respect_timing: bool = False) -> Optional[FramePacket]:
        """Read the next frame when playing; return None if paused, stopped, or ended."""
        if self._state != PlaybackState.PLAYING or self._cap is None or self._metadata is None:
            return None

        if respect_timing:
            self._pace_frame()

        bad_in_a_row = 0
        while bad_in_a_row <= self._config.max_consecutive_bad_frames:
            ok, frame = self._cap.read()
            if ok and frame is not None and frame.size > 0:
                idx = self._current_frame_index
                timestamp_sec = round(idx / self._metadata.fps, 3)
                self._current_frame_index += 1
                self._last_frame_emit_time = time.monotonic()
                return FramePacket(
                    frame_index=idx,
                    timestamp_sec=timestamp_sec,
                    frame=frame,
                    skipped_bad_frames=bad_in_a_row,
                )

            # Check if we reached end-of-file vs encountering a corrupted mid-stream frame.
            if (
                self._metadata.frame_count > 0
                and self._current_frame_index >= self._metadata.frame_count
            ):
                self._state = PlaybackState.ENDED
                return None

            bad_in_a_row += 1
            self._total_bad_frames_skipped += 1
            self._current_frame_index += 1

            # If frame_count is unknown (0), a read failure indicates EOF.
            if self._metadata.frame_count == 0:
                self._state = PlaybackState.ENDED
                return None

        self._state = PlaybackState.ENDED
        return None

    def _pace_frame(self) -> None:
        """Sleep as needed so frame emission matches (fps * speed)."""
        if self._last_frame_emit_time is None or self._metadata is None:
            return
        target_interval = 1.0 / (self._metadata.fps * self._speed)
        elapsed = time.monotonic() - self._last_frame_emit_time
        remaining = target_interval - elapsed
        if remaining > 0:
            time.sleep(remaining)

    def _ensure_loaded(self) -> None:
        """Raise an error if a control method is called before load()."""
        if self._cap is None or self._metadata is None:
            raise RuntimeError("No video loaded. Call load(video_path) first.")

    def release(self) -> None:
        """Release underlying OpenCV VideoCapture resources."""
        if self._cap is not None:
            self._cap.release()
            self._cap = None
        self._metadata = None
        self._state = PlaybackState.STOPPED
        self._current_frame_index = 0
        self._last_frame_emit_time = None

    def __enter__(self) -> "VirtualCameraStream":
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        self.release()
