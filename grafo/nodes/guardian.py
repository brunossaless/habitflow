"""Guardian agent node — health & privacy auditor."""

from __future__ import annotations

from uuid import UUID

from grafo.state import GraphState
from schemas.schemas import AgentStatus, CoachSuggestion, HabitEntry
from tools.mcp_tools import mcp_audit_log, mcp_health_check


async def guardian_node(state: GraphState) -> dict:
    user_id = UUID(state["user_id"])
    suggestions = [CoachSuggestion.model_validate(s) for s in state.get("suggestions", [])]
    entries = [HabitEntry.model_validate(e) for e in state.get("entries", [])]
    user_notes = " ".join(e.note or "" for e in entries)

    check = await mcp_health_check(suggestions=suggestions, user_notes=user_notes)

    approved_suggestions = [
        s.model_dump(mode="json")
        for i, s in enumerate(suggestions)
        if i not in check.blocked_suggestions
    ]

    await mcp_audit_log(
        agent_id="guardian",
        action="health_check",
        user_id=user_id,
        payload={
            "approved": check.approved,
            "risk_score": check.risk_score,
            "blocked_count": len(check.blocked_suggestions),
        },
        reasoning="; ".join(check.warnings) if check.warnings else "all clear",
    )

    logs = list(state.get("execution_logs", []))
    logs.append(f"guardian: approved={check.approved}, risk={check.risk_score:.2f}")

    return {
        "suggestions": approved_suggestions if check.approved else [s.model_dump(mode="json") for s in suggestions],
        "guardian_approved": check.approved,
        "risk_score": check.risk_score,
        "risk_flags": check.warnings,
        "human_handoff_required": check.human_handoff_required,
        "status": (
            AgentStatus.PROCESSING.value
            if check.approved
            else AgentStatus.AWAITING_HUMAN.value
        ),
        "current_node": "guardian",
        "execution_logs": logs,
    }
