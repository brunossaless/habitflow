"""Analyzer agent node."""

from __future__ import annotations

from uuid import UUID

from grafo.state import GraphState
from schemas.schemas import AgentStatus, HabitEntry
from tools.mcp_tools import classify_habit, mcp_audit_log, mcp_extract_metrics


async def analyzer_node(state: GraphState) -> dict:
    user_id = UUID(state["user_id"])
    entries = [HabitEntry.model_validate(e) for e in state.get("entries", [])]

    all_metrics: dict = {}
    min_confidence = 1.0
    requires_confirmation = False
    plausibility_warnings: list[str] = []
    primary_habit = entries[0].habit_id if entries else "other"

    for entry in entries:
        if entry.note:
            result = await mcp_extract_metrics(entry.note, entry.habit_id)
            all_metrics[entry.habit_id] = result.metrics.model_dump()
            min_confidence = min(min_confidence, result.confidence)
            if result.requires_confirmation:
                requires_confirmation = True
            plausibility_warnings.extend(result.plausibility_warnings)

    classification = classify_habit(primary_habit)

    await mcp_audit_log(
        agent_id="analyzer",
        action="metrics_extracted",
        user_id=user_id,
        payload={"confidence": min_confidence, "habits": list(all_metrics.keys())},
    )

    logs = list(state.get("execution_logs", []))
    warn_note = f", {len(plausibility_warnings)} implausible" if plausibility_warnings else ""
    logs.append(f"analyzer: confidence={min_confidence:.2f}{warn_note}")

    return {
        "extracted_metrics": all_metrics,
        "classification": classification.value,
        "extraction_confidence": min_confidence if all_metrics else 0.95,
        "requires_confirmation": requires_confirmation,
        "plausibility_warnings": plausibility_warnings,
        "status": AgentStatus.PROCESSING.value,
        "current_node": "analyzer",
        "execution_logs": logs,
    }
