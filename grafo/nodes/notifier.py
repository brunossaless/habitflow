"""Notifier agent node."""

from __future__ import annotations

from uuid import UUID

from grafo.state import GraphState
from schemas.schemas import AgentStatus, CoachInsight, CoachSuggestion, NotifyChannel, SuggestionPriority
from tools.mcp_tools import mcp_audit_log, mcp_notify_user

_PRIORITY_LABEL = {
    SuggestionPriority.HIGH: "🔴 Alta",
    SuggestionPriority.MEDIUM: "🟡 Média",
    SuggestionPriority.LOW: "🟢 Baixa",
}


async def notifier_node(state: GraphState) -> dict:
    user_id = UUID(state["user_id"])
    period_days = state.get("period_days", 7)
    insights = [CoachInsight.model_validate(i) for i in state.get("insights", [])]
    suggestions = [CoachSuggestion.model_validate(s) for s in state.get("suggestions", [])]
    streaks = state.get("streaks", {})

    lines = [f"📊 Análise dos últimos {period_days} dias\n"]

    if insights:
        lines.append("**Insights:**")
        for insight in insights:
            pct = int(insight.confidence * 100)
            lines.append(f"• {insight.pattern} ({pct}% confiança)")

    if streaks:
        ex = streaks.get("exercise", {})
        if ex.get("current_streak", 0) > 0:
            lines.append(
                f"\n🔥 Sequência exercício: {ex['current_streak']} dias "
                f"(aderência {ex.get('adherence_pct', 0):.0f}%)"
            )

    if suggestions:
        lines.append("\n**Sugestões:**")
        for s in suggestions:
            label = _PRIORITY_LABEL.get(s.priority, "")
            lines.append(f"• [{label}] {s.action}")
            lines.append(f"  _{s.reasoning}_")

    if not insights and not suggestions:
        lines.append("Continue registrando — em breve terei padrões para analisar.")

    message = "\n".join(lines)

    result = await mcp_notify_user(
        user_id=user_id,
        channel=NotifyChannel.PUSH,
        message=message,
        priority="normal",
    )

    await mcp_audit_log(
        agent_id="notifier",
        action="notification_sent",
        user_id=user_id,
        payload={"delivered": result.delivered, "channel": result.channel.value},
    )

    logs = list(state.get("execution_logs", []))
    logs.append(f"notifier: delivered={result.delivered}")

    return {
        "final_message": message,
        "status": AgentStatus.DONE.value,
        "current_node": "notifier",
        "execution_logs": logs,
    }
