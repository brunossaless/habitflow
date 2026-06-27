"""In-memory storage for MVP — replace with PostgreSQL in production."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timedelta
from uuid import UUID, uuid4

from schemas.schemas import (
    AuditLogResult,
    ExtractedMetrics,
    HabitCategory,
    HabitEntry,
    HabitLogResult,
    RagChunk,
    StreakResult,
)

_habit_logs: dict[UUID, list[dict]] = {}
_audit_logs: list[dict] = []


def _naive_utc(dt: datetime) -> datetime:
    """Normalize aware/naive datetimes for consistent comparisons."""
    if dt.tzinfo is not None:
        return dt.replace(tzinfo=None)
    return dt


def save_habit_log(
    user_id: UUID,
    entries: list[HabitEntry],
    mood_emoji: str | None,
    timestamp: datetime,
) -> HabitLogResult:
    log_id = uuid4()
    record = {
        "log_id": str(log_id),
        "user_id": str(user_id),
        "entries": [e.model_dump() for e in entries],
        "mood_emoji": mood_emoji,
        "timestamp": timestamp.isoformat(),
    }
    _habit_logs.setdefault(user_id, []).append(record)
    return HabitLogResult(log_id=log_id, entries_saved=len(entries))


def get_user_logs(user_id: UUID, period_days: int = 30) -> list[dict]:
    cutoff = datetime.utcnow() - timedelta(days=period_days)
    logs = _habit_logs.get(user_id, [])
    return [
        log
        for log in logs
        if _naive_utc(datetime.fromisoformat(log["timestamp"])) >= cutoff
    ]


def seed_demo_data(user_id: UUID) -> None:
    """Seed 14 days of demo history for testing."""
    if _habit_logs.get(user_id):
        return

    base = datetime.utcnow() - timedelta(days=14)
    for day in range(14):
        ts = base + timedelta(days=day)
        is_tuesday = ts.weekday() == 1
        sleep_hours = 5.0 if is_tuesday and day > 7 else 7.5
        exercised = not (is_tuesday and day > 7)

        entries = [
            HabitEntry(habit_id="sleep", value=int(sleep_hours), note=f"Dormi {sleep_hours}h"),
            HabitEntry(
                habit_id="exercise",
                value=exercised,
                note="Corri 3km" if exercised else "Não exercitei, cansado",
            ),
            HabitEntry(habit_id="water", value=True, note="Bebi 2L de água"),
        ]
        save_habit_log(user_id, entries, "😴" if not exercised else "💪", ts)


def calculate_streak(user_id: UUID, habit_id: str) -> StreakResult:
    logs = get_user_logs(user_id, period_days=90)
    if not logs:
        return StreakResult(
            habit_id=habit_id,
            current_streak=0,
            longest_streak=0,
            adherence_pct=0.0,
        )

    sorted_logs = sorted(logs, key=lambda x: x["timestamp"])
    dates_with_habit: set[str] = set()
    for log in sorted_logs:
        for entry in log["entries"]:
            if entry["habit_id"] == habit_id and entry["value"]:
                dates_with_habit.add(log["timestamp"][:10])

    if not dates_with_habit:
        return StreakResult(
            habit_id=habit_id,
            current_streak=0,
            longest_streak=0,
            adherence_pct=0.0,
        )

    sorted_dates = sorted(dates_with_habit)
    current = 1
    longest = 1
    for i in range(1, len(sorted_dates)):
        d1 = datetime.fromisoformat(sorted_dates[i - 1])
        d2 = datetime.fromisoformat(sorted_dates[i])
        if (d2 - d1).days == 1:
            current += 1
            longest = max(longest, current)
        else:
            current = 1

    adherence = len(dates_with_habit) / max(len(sorted_logs), 1) * 100
    return StreakResult(
        habit_id=habit_id,
        current_streak=current,
        longest_streak=longest,
        adherence_pct=round(adherence, 1),
    )


def rag_search(user_id: UUID, period_days: int = 30) -> list[RagChunk]:
    logs = get_user_logs(user_id, period_days)
    chunks: list[RagChunk] = []
    for log in logs:
        for entry in log["entries"]:
            if entry.get("note"):
                category = _habit_to_category(entry["habit_id"])
                chunks.append(
                    RagChunk(
                        text=entry["note"],
                        score=0.85,
                        date=datetime.fromisoformat(log["timestamp"]),
                        category=category,
                    )
                )
    return chunks


def write_audit_log(
    agent_id: str,
    action: str,
    user_id: UUID,
    payload: dict,
    reasoning: str | None = None,
) -> AuditLogResult:
    payload_hash = hashlib.sha256(
        json.dumps(payload, sort_keys=True, default=str).encode()
    ).hexdigest()
    audit_id = uuid4()
    _audit_logs.append(
        {
            "audit_id": str(audit_id),
            "agent_id": agent_id,
            "action": action,
            "user_id": str(user_id),
            "payload_hash": payload_hash,
            "reasoning": reasoning,
            "recorded_at": datetime.utcnow().isoformat(),
        }
    )
    return AuditLogResult(audit_id=audit_id, recorded_at=datetime.utcnow())


def get_audit_logs() -> list[dict]:
    return list(_audit_logs)


def _habit_to_category(habit_id: str) -> HabitCategory:
    mapping = {
        "exercise": HabitCategory.EXERCISE,
        "water": HabitCategory.NUTRITION,
        "sleep": HabitCategory.SLEEP,
        "meditation": HabitCategory.MENTAL,
    }
    return mapping.get(habit_id, HabitCategory.OTHER)
