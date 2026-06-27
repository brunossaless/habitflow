"""MCP tool implementations — see tools_contract.md for signatures and rules."""

from __future__ import annotations

import re
import time
from datetime import datetime
from uuid import UUID

from schemas.schemas import (
    AuditLogResult,
    CoachSuggestion,
    ExtractedMetrics,
    ExtractMetricsResult,
    HabitCategory,
    HabitEntry,
    HabitLogResult,
    HealthCheckResult,
    NotifyChannel,
    NotifyResult,
    RagSearchResult,
    StreakResult,
)
from tools.plausibility import validate_metrics
from tools.storage import (
    calculate_streak,
    get_user_logs,
    rag_search,
    save_habit_log,
    write_audit_log,
)

CRISIS_KEYWORDS = [
    "não aguento mais",
    "quero morrer",
    "não vale a pena",
    "suicid",
]

UNSAFE_PATTERNS = [
    (r"durm[aá]\s+(?:apenas|s[oó])\s+([0-9]+)\s*h", "sleep", lambda h: h < 5),
    (r"([0-9]+)\s*h(?:oras)?\s+de\s+hiit", "exercise", lambda h: h >= 3),
    (r"perd[aá]\s+([0-9]+)\s*kg\s+por\s+semana", "weight", lambda w: w > 1),
]


async def mcp_habit_log(
    user_id: UUID,
    entries: list[HabitEntry],
    mood_emoji: str | None,
    timestamp: datetime,
) -> HabitLogResult:
    return save_habit_log(user_id, entries, mood_emoji, timestamp)


async def mcp_extract_metrics(
    note: str,
    habit_id: str,
) -> ExtractMetricsResult:
    metrics = ExtractedMetrics()
    confidence = 0.95
    requires_confirmation = False

    if not note:
        return ExtractMetricsResult(
            metrics=ExtractedMetrics(completed=True),
            confidence=0.95,
        )

    note_lower = note.lower()

    km_match = re.search(r"(\d+(?:[.,]\d+)?)\s*km", note_lower)
    if km_match:
        metrics.distance_km = float(km_match.group(1).replace(",", "."))
        confidence = 0.94

    min_match = re.search(r"(\d+)\s*min", note_lower)
    if min_match:
        metrics.duration_min = float(min_match.group(1))
        confidence = max(confidence, 0.92)

    water_match = re.search(r"(\d+(?:[.,]\d+)?)\s*l(?:itros?)?", note_lower)
    if water_match:
        metrics.water_liters = float(water_match.group(1).replace(",", "."))
        confidence = 0.96

    sleep_match = re.search(r"(\d+(?:[.,]\d+)?)\s*h(?:oras?)?", note_lower)
    if sleep_match and habit_id == "sleep":
        metrics.sleep_hours = float(sleep_match.group(1).replace(",", "."))
        confidence = 0.93

    if re.search(r"meditei|meditação", note_lower):
        metrics.completed = True
        confidence = 0.95

    if re.search(r"fiz algo|algo de exercício|me mexi um pouco", note_lower):
        metrics.completed = True
        confidence = 0.65
        requires_confirmation = True

    if not any(
        [
            metrics.distance_km,
            metrics.duration_min,
            metrics.water_liters,
            metrics.sleep_hours,
            metrics.completed,
        ]
    ):
        metrics.completed = True
        confidence = 0.70
        requires_confirmation = True

    plausibility_warnings, penalty = validate_metrics(metrics, habit_id)
    if plausibility_warnings:
        confidence = round(confidence * penalty, 2)
        requires_confirmation = True

    return ExtractMetricsResult(
        metrics=metrics,
        confidence=confidence,
        requires_confirmation=requires_confirmation,
        plausibility_warnings=plausibility_warnings,
    )


async def mcp_rag_search(
    user_id: UUID,
    query: str = "",
    period_days: int = 30,
    top_k: int = 5,
    threshold: float = 0.75,
) -> RagSearchResult:
    chunks = rag_search(user_id, period_days)
    filtered = [c for c in chunks if c.score >= threshold][:top_k]
    if not filtered:
        return RagSearchResult(chunks=[], fallback="insufficient_data")
    return RagSearchResult(chunks=filtered)


async def mcp_calculate_streak(
    user_id: UUID,
    habit_id: str,
) -> StreakResult:
    return calculate_streak(user_id, habit_id)


async def mcp_health_check(
    suggestions: list[CoachSuggestion],
    user_notes: str = "",
) -> HealthCheckResult:
    warnings: list[str] = []
    blocked: list[int] = []
    risk_score = 0.0

    combined = " ".join(s.action + " " + s.reasoning for s in suggestions)
    combined_lower = combined.lower()

    for keyword in CRISIS_KEYWORDS:
        if keyword in user_notes.lower() or keyword in combined_lower:
            return HealthCheckResult(
                approved=False,
                risk_score=0.95,
                blocked_suggestions=list(range(len(suggestions))),
                human_handoff_required=True,
                warnings=["Crisis keywords detected — human handoff required"],
            )

    for i, suggestion in enumerate(suggestions):
        text = (suggestion.action + " " + suggestion.reasoning).lower()
        for pattern, kind, check in UNSAFE_PATTERNS:
            match = re.search(pattern, text)
            if match:
                value = float(match.group(1))
                if check(value):
                    blocked.append(i)
                    warnings.append(f"Blocked unsafe {kind} suggestion: {suggestion.action}")
                    risk_score = max(risk_score, 0.7)

    if blocked:
        return HealthCheckResult(
            approved=False,
            risk_score=risk_score,
            blocked_suggestions=blocked,
            warnings=warnings,
        )

    return HealthCheckResult(approved=True, risk_score=0.1, warnings=warnings)


async def mcp_notify_user(
    user_id: UUID,
    channel: NotifyChannel,
    message: str,
    priority: str = "normal",
) -> NotifyResult:
    hour = datetime.utcnow().hour
    if priority != "high" and (hour >= 22 or hour < 7):
        return NotifyResult(delivered=False, channel=channel)

    return NotifyResult(
        delivered=True,
        message_id=f"msg_{user_id}_{int(time.time())}",
        channel=channel,
    )


async def mcp_audit_log(
    agent_id: str,
    action: str,
    user_id: UUID,
    payload: dict,
    reasoning: str | None = None,
) -> AuditLogResult:
    return write_audit_log(agent_id, action, user_id, payload, reasoning)


def classify_habit(habit_id: str) -> HabitCategory:
    mapping = {
        "exercise": HabitCategory.EXERCISE,
        "water": HabitCategory.NUTRITION,
        "sleep": HabitCategory.SLEEP,
        "meditation": HabitCategory.MENTAL,
    }
    return mapping.get(habit_id, HabitCategory.OTHER)
