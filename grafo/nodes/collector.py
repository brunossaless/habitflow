"""Collector agent node."""

from __future__ import annotations

from datetime import datetime
from uuid import UUID

from grafo.state import GraphState
from schemas.schemas import AgentStatus, HabitEntry
from tools.mcp_tools import mcp_audit_log, mcp_habit_log


async def collector_node(state: GraphState) -> dict:
    user_id = UUID(state["user_id"])
    entries = [HabitEntry.model_validate(e) for e in state.get("entries", [])]
    timestamp = datetime.fromisoformat(state["timestamp"].replace("Z", "+00:00"))

    log_result = await mcp_habit_log(
        user_id=user_id,
        entries=entries,
        mood_emoji=state.get("mood_emoji"),
        timestamp=timestamp,
    )

    await mcp_audit_log(
        agent_id="collector",
        action="habit_log_saved",
        user_id=user_id,
        payload={"log_id": str(log_result.log_id), "entries": len(entries)},
    )

    logs = list(state.get("execution_logs", []))
    logs.append(f"collector: saved {log_result.entries_saved} entries")

    return {
        "log_id": str(log_result.log_id),
        "status": AgentStatus.PROCESSING.value,
        "current_node": "collector",
        "execution_logs": logs,
    }
