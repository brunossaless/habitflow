"""Period analytics for coach insights."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import datetime
from uuid import UUID

from tools.plausibility import validate_metrics
from tools.storage import get_user_logs
from schemas.schemas import ExtractedMetrics


@dataclass
class PeriodStats:
    total_days: int = 0
    exercise_days: int = 0
    water_days: int = 0
    sleep_logged_days: int = 0
    avg_sleep_hours: float | None = None
    implausible_count: int = 0
    implausible_notes: list[str] = field(default_factory=list)


def _parse_note_metrics(note: str, habit_id: str) -> ExtractedMetrics:
    """Lightweight parse for scanning historical notes."""
    metrics = ExtractedMetrics()
    lower = note.lower()

    km = re.search(r"(\d+(?:[.,]\d+)?)\s*km", lower)
    if km:
        metrics.distance_km = float(km.group(1).replace(",", "."))

    mins = re.search(r"(\d+)\s*min", lower)
    if mins:
        metrics.duration_min = float(mins.group(1))

    water = re.search(r"(\d+(?:[.,]\d+)?)\s*l(?:itros?)?", lower)
    if water:
        metrics.water_liters = float(water.group(1).replace(",", "."))

    if habit_id == "sleep":
        sleep = re.search(r"(\d+(?:[.,]\d+)?)\s*h(?:oras?)?", lower)
        if sleep:
            metrics.sleep_hours = float(sleep.group(1).replace(",", "."))

    return metrics


def compute_period_stats(user_id: UUID, period_days: int) -> PeriodStats:
    logs = get_user_logs(user_id, period_days)
    stats = PeriodStats(total_days=len(logs))
    sleep_hours: list[float] = []

    for log in logs:
        day_exercise = False
        day_water = False
        day_sleep = False

        for entry in log["entries"]:
            hid = entry["habit_id"]
            note = entry.get("note") or ""

            if hid == "exercise" and entry.get("value"):
                day_exercise = True
            if hid == "water" and entry.get("value"):
                day_water = True
            if hid == "sleep":
                day_sleep = True
                if entry.get("value"):
                    try:
                        sleep_hours.append(float(entry["value"]))
                    except (TypeError, ValueError):
                        pass

            if note:
                parsed = _parse_note_metrics(note, hid)
                warnings, _ = validate_metrics(parsed, hid)
                if warnings:
                    stats.implausible_count += 1
                    stats.implausible_notes.append(note[:80])

        if day_exercise:
            stats.exercise_days += 1
        if day_water:
            stats.water_days += 1
        if day_sleep:
            stats.sleep_logged_days += 1

    if sleep_hours:
        stats.avg_sleep_hours = round(sum(sleep_hours) / len(sleep_hours), 1)

    return stats


def _detect_tuesday_sleep_exercise_pattern(user_id: UUID) -> bool:
    logs = get_user_logs(user_id, period_days=14)
    tuesday_issues = 0
    for log in logs:
        ts = datetime.fromisoformat(log["timestamp"])
        if ts.weekday() != 1:
            continue
        sleep_h = None
        exercised = False
        for entry in log["entries"]:
            if entry["habit_id"] == "sleep":
                try:
                    sleep_h = float(entry["value"]) if entry["value"] else None
                except (TypeError, ValueError):
                    pass
            if entry["habit_id"] == "exercise":
                exercised = bool(entry["value"])
        if sleep_h and sleep_h < 6 and not exercised:
            tuesday_issues += 1
    return tuesday_issues >= 2
