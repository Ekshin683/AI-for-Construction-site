from __future__ import annotations

from dataclasses import dataclass
from math import hypot
from typing import Iterable


@dataclass(frozen=True)
class Detection:
    class_name: str
    confidence: float
    left: float
    top: float
    right: float
    bottom: float

    @property
    def width(self) -> float:
        return self.right - self.left

    @property
    def height(self) -> float:
        return self.bottom - self.top

    @property
    def center(self) -> tuple[float, float]:
        return (self.left + self.right) / 2, (self.top + self.bottom) / 2


def _is_inside(point: tuple[float, float], box: Detection) -> bool:
    x, y = point
    return box.left <= x <= box.right and box.top <= y <= box.bottom


def _distance(box_a: Detection, box_b: Detection) -> float:
    ax, ay = box_a.center
    bx, by = box_b.center
    return hypot(ax - bx, ay - by)


def _as_alert(rule_name: str, message: str, severity: str = "medium") -> dict:
    return {"rule": rule_name, "message": message, "severity": severity}


def detect_violations(detections: Iterable[Detection]) -> list[dict]:
    items = list(detections)
    alerts: list[dict] = []

    if any(d.class_name == "No_Helmet" for d in items):
        alerts.append(_as_alert("helmet", "Worker detected without a helmet", "high"))
    if any(d.class_name == "No_Safety_Vest" for d in items):
        alerts.append(_as_alert("vest", "Worker detected without a safety vest", "high"))

    restricted_zones = [d for d in items if d.class_name == "Restricted_Zone"]
    for zone in restricted_zones:
        for detection in items:
            if detection is zone:
                continue
            if _is_inside(detection.center, zone):
                alerts.append(_as_alert("restricted_zone", f"{detection.class_name} entered a restricted zone", "critical"))
                break

    machinery = [d for d in items if d.class_name == "Machinery_Proximity"]
    for machine in machinery:
        nearest = min((_distance(machine, detection) for detection in items if detection is not machine), default=10_000)
        if nearest < 140:
            alerts.append(_as_alert("machinery_proximity", "Worker is too close to machinery", "critical"))

    for detection in items:
        if detection.class_name == "Fall_Risk" and detection.height > 0 and (detection.width / detection.height) > 1.5:
            alerts.append(_as_alert("fall_risk", "Possible fall-risk posture detected", "high"))

    unique_alerts = []
    seen = set()
    for alert in alerts:
        key = (alert["rule"], alert["message"])
        if key not in seen:
            seen.add(key)
            unique_alerts.append(alert)
    return unique_alerts
