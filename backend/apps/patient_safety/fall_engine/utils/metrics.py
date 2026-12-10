"""Real-time processing FPS measurement utilities."""

from collections import deque
import time
from typing import Deque


class FPSMeter:
    """Measures actual wall-clock processing FPS over a rolling frame window."""

    def __init__(self, window_size: int = 30) -> None:
        self._durations: Deque[float] = deque(maxlen=max(1, window_size))
        self._frame_start: float | None = None

    def start_frame(self) -> None:
        """Mark the beginning of processing for a single frame."""
        self._frame_start = time.perf_counter()

    def end_frame(self) -> float:
        """Mark the end of frame processing and return current rolling FPS."""
        if self._frame_start is None:
            return self.fps
        elapsed = time.perf_counter() - self._frame_start
        self._frame_start = None
        if elapsed > 0:
            self._durations.append(elapsed)
        return self.fps

    @property
    def fps(self) -> float:
        """Return rolling average processing FPS, or 0.0 if no frames measured."""
        if not self._durations:
            return 0.0
        avg_dt = sum(self._durations) / len(self._durations)
        return round(1.0 / avg_dt, 2) if avg_dt > 0 else 0.0

    def reset(self) -> None:
        """Clear recorded frame timings."""
        self._durations.clear()
        self._frame_start = None
