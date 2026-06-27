"""Coach agent node."""

from __future__ import annotations

from uuid import UUID

from grafo.state import GraphState
from schemas.schemas import CoachInsight, CoachSuggestion, HabitCategory, SuggestionPriority
from tools.analytics import _detect_tuesday_sleep_exercise_pattern, compute_period_stats
from tools.mcp_tools import mcp_audit_log, mcp_calculate_streak, mcp_rag_search


async def coach_node(state: GraphState) -> dict:
    user_id = UUID(state["user_id"])
    period_days = state.get("period_days", 7)

    rag = await mcp_rag_search(user_id=user_id, period_days=period_days)
    exercise_streak = await mcp_calculate_streak(user_id, "exercise")
    sleep_streak = await mcp_calculate_streak(user_id, "sleep")
    water_streak = await mcp_calculate_streak(user_id, "water")
    stats = compute_period_stats(user_id, period_days)

    insights: list[CoachInsight] = []
    suggestions: list[CoachSuggestion] = []

    if rag.fallback == "insufficient_data" or stats.total_days < 2:
        suggestions.append(
            CoachSuggestion(
                action="Registre pelo menos 3 dias de hábitos para uma análise confiável",
                reasoning="Ainda não há dados suficientes para detectar padrões.",
                priority=SuggestionPriority.LOW,
            )
        )
    else:
        # Resumo quantitativo
        if stats.total_days > 0:
            ex_pct = round(stats.exercise_days / stats.total_days * 100)
            insights.append(
                CoachInsight(
                    pattern=(
                        f"Exercício em {stats.exercise_days} de {stats.total_days} dias "
                        f"({ex_pct}% de aderência)"
                    ),
                    confidence=0.92,
                    category=HabitCategory.EXERCISE,
                )
            )

            if stats.water_days > 0:
                water_pct = round(stats.water_days / stats.total_days * 100)
                insights.append(
                    CoachInsight(
                        pattern=(
                            f"Hidratação registrada em {stats.water_days}/{stats.total_days} dias "
                            f"({water_pct}%)"
                        ),
                        confidence=0.90,
                        category=HabitCategory.NUTRITION,
                    )
                )

            if stats.avg_sleep_hours is not None:
                insights.append(
                    CoachInsight(
                        pattern=f"Média de sono: {stats.avg_sleep_hours}h por noite",
                        confidence=0.89,
                        category=HabitCategory.SLEEP,
                    )
                )

        # Dados improváveis no histórico
        if stats.implausible_count > 0:
            insights.append(
                CoachInsight(
                    pattern=(
                        f"{stats.implausible_count} registro(s) com dados fisicamente "
                        f"improváveis — podem distorcer a análise"
                    ),
                    confidence=0.95,
                    category=HabitCategory.OTHER,
                )
            )
            suggestions.append(
                CoachSuggestion(
                    action="Revise check-ins com distância/tempo ou volumes inconsistentes",
                    reasoning=(
                        "Registros como '5km em 2 min' ou volumes extremos "
                        "prejudicam insights personalizados"
                    ),
                    priority=SuggestionPriority.HIGH,
                )
            )

        # Padrão terça (sono + exercício)
        if _detect_tuesday_sleep_exercise_pattern(user_id):
            insights.append(
                CoachInsight(
                    pattern=(
                        "Sono < 6h correlaciona com menos exercício no dia seguinte "
                        "(padrão detectado nas terças)"
                    ),
                    confidence=0.91,
                    category=HabitCategory.SLEEP,
                )
            )
            suggestions.append(
                CoachSuggestion(
                    action="Antecipar horário de dormir em 30min nas terças",
                    reasoning="Nas terças recentes, sono curto coincidiu com falta de exercício",
                    priority=SuggestionPriority.HIGH,
                )
            )

        # Aderência baixa em exercício
        if exercise_streak.adherence_pct < 60:
            suggestions.append(
                CoachSuggestion(
                    action="Reduza meta de exercício de 60min para 30min nos dias difíceis",
                    reasoning=(
                        f"Aderência de exercício em {exercise_streak.adherence_pct:.0f}% — "
                        "micro-hábitos funcionam melhor"
                    ),
                    priority=SuggestionPriority.MEDIUM,
                )
            )

        # Sono abaixo do recomendado
        if stats.avg_sleep_hours is not None and stats.avg_sleep_hours < 7:
            suggestions.append(
                CoachSuggestion(
                    action="Tente dormir 30min mais cedo nos próximos 3 dias",
                    reasoning=(
                        f"Média de {stats.avg_sleep_hours}h está abaixo do recomendado (7–9h)"
                    ),
                    priority=SuggestionPriority.MEDIUM,
                )
            )

        # Sequências positivas
        if sleep_streak.current_streak >= 3:
            insights.append(
                CoachInsight(
                    pattern=(
                        f"Sequência de {sleep_streak.current_streak} dias registrando sono — "
                        "consistência em construção"
                    ),
                    confidence=0.88,
                    category=HabitCategory.SLEEP,
                )
            )

        if water_streak.current_streak >= 5:
            insights.append(
                CoachInsight(
                    pattern=(
                        f"Sequência de {water_streak.current_streak} dias com hidratação registrada"
                    ),
                    confidence=0.87,
                    category=HabitCategory.NUTRITION,
                )
            )

    if insights and not suggestions:
        suggestions.append(
            CoachSuggestion(
                action="Mantenha a consistência nos hábitos que já estão funcionando",
                reasoning=insights[0].pattern,
                priority=SuggestionPriority.LOW,
            )
        )

    await mcp_audit_log(
        agent_id="coach",
        action="analysis_complete",
        user_id=user_id,
        payload={
            "insights_count": len(insights),
            "suggestions_count": len(suggestions),
            "period_days": period_days,
        },
        reasoning=insights[0].pattern if insights else "insufficient patterns",
    )

    logs = list(state.get("execution_logs", []))
    logs.append(f"coach: {len(insights)} insights, {len(suggestions)} suggestions")

    return {
        "rag_chunks": [c.model_dump(mode="json") for c in rag.chunks],
        "streaks": {
            "exercise": exercise_streak.model_dump(),
            "sleep": sleep_streak.model_dump(),
            "water": water_streak.model_dump(),
        },
        "insights": [i.model_dump(mode="json") for i in insights],
        "suggestions": [s.model_dump(mode="json") for s in suggestions],
        "status": "processing",
        "current_node": "coach",
        "execution_logs": logs,
    }
