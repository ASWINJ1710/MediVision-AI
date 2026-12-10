"""Hospital bed and floor zone configuration, persistence, and spatial queries."""

from dataclasses import asdict, dataclass, field
import json
from pathlib import Path
from typing import Dict, List, Literal, Optional, Sequence, Tuple

import cv2
import numpy as np

from fall_config import DEFAULT_CONFIG

ZoneType = Literal["bed", "floor"]


@dataclass
class ZoneRegion:
    """Normalized polygon region [0.0, 1.0] representing a bed or floor area."""

    name: str
    zone_type: ZoneType
    polygon_norm: List[Tuple[float, float]]

    @classmethod
    def from_box(
        cls,
        name: str,
        zone_type: ZoneType,
        x1: float,
        y1: float,
        x2: float,
        y2: float,
    ) -> "ZoneRegion":
        """Create a rectangular ZoneRegion from normalized [0..1] box coordinates."""
        lx1, rx2 = min(x1, x2), max(x1, x2)
        ty1, by2 = min(y1, y2), max(y1, y2)
        return cls(
            name=name,
            zone_type=zone_type,
            polygon_norm=[(lx1, ty1), (rx2, ty1), (rx2, by2), (lx1, by2)],
        )

    def to_pixel_polygon(self, frame_width: int, frame_height: int) -> np.ndarray:
        """Convert normalized polygon coordinates to integer pixel coordinates."""
        pts = [
            [int(round(px * frame_width)), int(round(py * frame_height))]
            for px, py in self.polygon_norm
        ]
        return np.array(pts, dtype=np.int32)

    def contains_normalized_point(self, nx: float, ny: float) -> bool:
        """Return True if a normalized point (nx, ny) lies inside or on this polygon."""
        if len(self.polygon_norm) < 3:
            return False
        poly = np.array(self.polygon_norm, dtype=np.float32)
        return cv2.pointPolygonTest(poly, (float(nx), float(ny)), False) >= 0


@dataclass
class ZoneProfile:
    """Collection of bed and floor zones for a specific camera view or video."""

    profile_name: str
    zones: List[ZoneRegion] = field(default_factory=list)

    def get_zones(self, zone_type: Optional[ZoneType] = None) -> List[ZoneRegion]:
        """Return all zones, optionally filtered by 'bed' or 'floor'."""
        if zone_type is None:
            return list(self.zones)
        return [z for z in self.zones if z.zone_type == zone_type]

    def classify_point(self, nx: float, ny: float) -> Literal["bed", "floor", "outside"]:
        """Classify a normalized point as inside a bed zone, floor zone, or outside."""
        for zone in self.zones:
            if zone.zone_type == "bed" and zone.contains_normalized_point(nx, ny):
                return "bed"
        for zone in self.zones:
            if zone.zone_type == "floor" and zone.contains_normalized_point(nx, ny):
                return "floor"
        return "outside"

    def classify_bbox(
        self,
        bbox: Tuple[float, float, float, float],
        frame_width: int,
        frame_height: int,
        anchor_point: Optional[Tuple[float, float]] = None,
    ) -> Literal["bed", "floor", "outside"]:
        """Classify a person's location using hip/anchor point or bbox center."""
        w = max(1.0, float(frame_width))
        h = max(1.0, float(frame_height))

        if anchor_point is not None:
            nx, ny = anchor_point[0] / w, anchor_point[1] / h
        else:
            x1, y1, x2, y2 = bbox
            nx = ((x1 + x2) / 2.0) / w
            ny = (y1 + 0.65 * (y2 - y1)) / h

        return self.classify_point(nx, ny)


class BedZoneManager:
    """Manages bed/floor zone configuration and JSON persistence per camera view."""

    def __init__(self, zones_dir: Path = DEFAULT_CONFIG.paths.zones_dir) -> None:
        self._zones_dir = Path(zones_dir)
        self._zones_dir.mkdir(parents=True, exist_ok=True)
        self._profile = ZoneProfile(profile_name="default")

    @property
    def profile(self) -> ZoneProfile:
        """Return the active ZoneProfile."""
        return self._profile

    def set_profile(self, profile: ZoneProfile) -> None:
        """Replace the active ZoneProfile."""
        self._profile = profile

    def clear(self, profile_name: Optional[str] = None) -> None:
        """Clear all configured zones."""
        name = profile_name or self._profile.profile_name
        self._profile = ZoneProfile(profile_name=name, zones=[])

    def add_box_zone(
        self,
        name: str,
        zone_type: ZoneType,
        x1: float,
        y1: float,
        x2: float,
        y2: float,
    ) -> ZoneRegion:
        """Add or replace a named rectangular zone using normalized [0..1] coordinates."""
        region = ZoneRegion.from_box(name=name, zone_type=zone_type, x1=x1, y1=y1, x2=x2, y2=y2)
        self._profile.zones = [z for z in self._profile.zones if z.name != name]
        self._profile.zones.append(region)
        return region

    def add_polygon_zone(
        self,
        name: str,
        zone_type: ZoneType,
        polygon_norm: Sequence[Tuple[float, float]],
    ) -> ZoneRegion:
        """Add or replace a named polygon zone using normalized [0..1] coordinates."""
        pts = [(float(x), float(y)) for x, y in polygon_norm]
        region = ZoneRegion(name=name, zone_type=zone_type, polygon_norm=pts)
        self._profile.zones = [z for z in self._profile.zones if z.name != name]
        self._profile.zones.append(region)
        return region

    def save_profile(self, profile_name: Optional[str] = None) -> Path:
        """Persist the active zone profile to JSON for reuse on the same camera view."""
        name = profile_name or self._profile.profile_name
        self._profile.profile_name = name
        out_path = self._zones_dir / f"{self._sanitize_name(name)}.json"

        payload: Dict[str, object] = {
            "profile_name": name,
            "zones": [asdict(z) for z in self._profile.zones],
        }
        out_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        return out_path

    def load_profile(self, profile_name: str) -> Optional[ZoneProfile]:
        """Load a saved zone profile from JSON if it exists."""
        in_path = self._zones_dir / f"{self._sanitize_name(profile_name)}.json"
        if not in_path.exists():
            return None

        data = json.loads(in_path.read_text(encoding="utf-8"))
        zones = [
            ZoneRegion(
                name=z["name"],
                zone_type=z["zone_type"],
                polygon_norm=[(float(pt[0]), float(pt[1])) for pt in z["polygon_norm"]],
            )
            for z in data.get("zones", [])
        ]
        self._profile = ZoneProfile(profile_name=data["profile_name"], zones=zones)
        return self._profile

    @staticmethod
    def _sanitize_name(name: str) -> str:
        """Sanitize profile name into a safe filename stem."""
        cleaned = "".join(ch if (ch.isalnum() or ch in ("-", "_")) else "_" for ch in name)
        return cleaned.strip("_") or "default"
