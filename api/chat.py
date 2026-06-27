"""Chat orchestrator — routes natural language to agent pipelines."""

from __future__ import annotations

import re
import time
from datetime import datetime
from typing import Literal
from uuid import UUID

from grafo.graph import run_coach_flow, run_collect_flow
from schemas.schemas import AgentStatus, HabitEntry, HabitState
from tools.storage import seed_demo_data

Intent = Literal["checkin", "analyze", "help", "demo", "unknown"]

EXERCISE_KW = ("corri", "corrida", "exerc", "academia", "caminh", "trein", " km", "km ")
WATER_KW = ("bebi", "água", "agua", " litro", "2l", "1l", "3l")
SLEEP_KW = ("dormi", "sono", " horas", "h de", "hrs")
ANALYZE_KW = (
    "análise", "analise", "analis", "coach", "semana", "como estou", "como estão",
    "como estao", "meus hábitos", "meus habitos", "hábitos", "habitos",
    "feedback", "insights", "relatório", "relatorio", "progresso",
)
DEMO_KW = ("demo", "carregar histórico", "dados demo", "histórico demo")
HELP_KW = ("ajuda", "help", "o que você", "como funciona", "olá", "oi", "bom dia")


def detect_intent(message: str) -> Intent:
    lower = message.lower().strip()
    if any(k in lower for k in HELP_KW) and len(lower) < 40:
        return "help"
    if any(k in lower for k in DEMO_KW):
        return "demo"
    if any(k in lower for k in ANALYZE_KW):
        return "analyze"
    if any(k in lower for k in EXERCISE_KW + WATER_KW + SLEEP_KW):
        return "checkin"
    if any(k in lower for k in ("check-in", "checkin", "registrar", "hoje fiz")):
        return "checkin"
    return "unknown"


def _detect_mood(message: str) -> str:
    if any(e in message for e in ("😴", "cansad", "sonol")):
        return "😴"
    if any(e in message for e in ("🔥", "arras", "top")):
        return "🔥"
    if any(e in message for e in ("😊", "bem", "ótimo", "otimo")):
        return "😊"
    return "💪"


def parse_checkin_message(message: str) -> list[HabitEntry]:
    lower = message.lower()
    parts = re.split(r"\s+e\s+", message, flags=re.IGNORECASE)
    entries: list[HabitEntry] = []

    def classify(part: str) -> str | None:
        pl = part.lower()
        if any(k in pl for k in EXERCISE_KW):
            return "exercise"
        if any(k in pl for k in WATER_KW):
            return "water"
        if any(k in pl for k in SLEEP_KW):
            return "sleep"
        return None

    if len(parts) > 1:
        for part in parts:
            habit = classify(part)
            if habit:
                entries.append(HabitEntry(habit_id=habit, value=True, note=part.strip()))
    else:
        for habit in ("exercise", "water", "sleep"):
            kw = EXERCISE_KW if habit == "exercise" else WATER_KW if habit == "water" else SLEEP_KW
            if any(k in lower for k in kw):
                entries.append(HabitEntry(habit_id=habit, value=True, note=message))

    if not entries:
        entries.append(HabitEntry(habit_id="other", value=True, note=message))
    return entries


def _format_metric_line(habit_id: str, metrics: dict) -> str:
    parts: list[str] = []
    if metrics.get("distance_km"):
        parts.append(f"{metrics['distance_km']} km")
    if metrics.get("duration_min"):
        parts.append(f"{metrics['duration_min']} min")
    if metrics.get("water_liters"):
        parts.append(f"{metrics['water_liters']} L")
    if metrics.get("sleep_hours"):
        parts.append(f"{metrics['sleep_hours']} h")
    label = {"exercise": "Exercício", "water": "Água", "sleep": "Sono"}.get(habit_id, habit_id)
    return f"• **{label}**: {', '.join(parts) if parts else 'registrado'}"


def _extract_agents(logs: list[str]) -> list[str]:
    agents: list[str] = []
    for log in logs:
        agent = log.split(":")[0].strip()
        if agent and agent not in agents and agent not in ("user_review", "coach_retry", "human_handoff"):
            agents.append(agent)
    return agents


def _help_reply() -> str:
    return (
        "Olá! Sou o **HabitFlow Coach**, seu assistente de hábitos.\n\n"
        "Você pode falar comigo naturalmente:\n"
        "• *\"Corri 5km e bebi 2L de água\"* — registro seu check-in\n"
        "• *\"Como estão meus hábitos esta semana?\"* — análise do coach\n"
        "• *\"Carregar demo\"* — histórico de 14 dias para testar\n\n"
        "Por trás, agentes especializados processam cada pedido: "
        "collector, analyzer, coach, guardian e notifier."
    )


async def handle_chat(user_id: UUID, message: str) -> tuple[str, Intent, list[str], int]:
    start = time.time()
    intent = detect_intent(message)

    if intent == "help":
        return _help_reply(), intent, [], int((time.time() - start) * 1000)

    if intent == "demo":
        from tools import storage as _storage

        _storage._habit_logs.pop(user_id, None)
        seed_demo_data(user_id)
        return (
            "Pronto! Carreguei **14 dias de histórico demo** para você.\n\n"
            "Agora peça uma análise, por exemplo: *\"Como estão meus hábitos?\"*",
            intent,
            ["collector"],
            int((time.time() - start) * 1000),
        )

    if intent == "checkin":
        entries = parse_checkin_message(message)
        state = HabitState(
            user_id=user_id,
            entries=entries,
            mood_emoji=_detect_mood(message),
            timestamp=datetime.utcnow(),
        )
        result = await run_collect_flow(state)
        agents = _extract_agents(result.execution_logs)

        lines = ["Check-in registrado! ✅\n"]
        for habit_id, metrics in result.extracted_metrics.items():
            m = metrics.model_dump() if hasattr(metrics, "model_dump") else metrics
            lines.append(_format_metric_line(habit_id, m))

        conf = result.extraction_confidence
        lines.append(f"\n_Confiança da extração: {conf:.0%}_")

        warnings = result.plausibility_warnings or []
        if warnings:
            lines.append("\n⚠️ **Dados improváveis detectados:**")
            for w in warnings:
                lines.append(f"• {w}")
            lines.append("\nPor favor, confirme ou corrija os valores.")
        elif result.requires_confirmation or result.status == AgentStatus.AWAITING_USER:
            lines.append("\n⚠️ Alguns dados ficaram ambíguos — pode confirmar ou reformular?")
        else:
            lines.append("\nContinue registrando! Peça uma análise quando quiser.")

        return "\n".join(lines), intent, agents, result.processing_time_ms

    if intent == "analyze":
        seed_demo_data(user_id)
        period = 7
        days_match = re.search(r"(\d+)\s*dias?", message.lower())
        if days_match:
            period = min(int(days_match.group(1)), 90)

        state = HabitState(user_id=user_id, period_days=period)
        result = await run_coach_flow(state)
        agents = _extract_agents(result.execution_logs)

        if result.final_message:
            reply = result.final_message.replace("**", "*")
        else:
            lines = [f"Análise dos últimos **{period} dias**:\n"]
            for insight in result.insights:
                i = insight.model_dump() if hasattr(insight, "model_dump") else insight
                lines.append(f"📊 {i['pattern']}")
            if result.suggestions:
                lines.append("\n💡 Sugestões:")
                for s in result.suggestions:
                    sd = s.model_dump() if hasattr(s, "model_dump") else s
                    lines.append(f"• {sd['action']}")
                    lines.append(f"  _{sd['reasoning']}_")
            reply = "\n".join(lines)

        if result.guardian_approved:
            reply += "\n\n_✓ Aprovado pelo guardian_"
        elif result.human_handoff_required:
            reply += "\n\n_⚠️ Escalado para revisão humana_"
        else:
            reply += "\n\n_⚠️ Guardian solicitou ajustes_"

        return reply, intent, agents, result.processing_time_ms

    return (
        "Não entendi bem. Tente algo como:\n"
        "• *\"Corri 5km em 32 minutos\"*\n"
        "• *\"Como estão meus hábitos?\"*\n"
        "• *\"Ajuda\"*",
        intent,
        [],
        int((time.time() - start) * 1000),
    )
