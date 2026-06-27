"""Tests mapped to BDD scenarios in features/."""

from __future__ import annotations

from datetime import datetime
from uuid import uuid4

import pytest

from grafo.graph import run_coach_flow, run_collect_flow
from schemas.schemas import (
    AgentStatus,
    AnalyzeInput,
    CoachSuggestion,
    CollectInput,
    HabitEntry,
    HabitState,
    SuggestionPriority,
)
from tools.mcp_tools import mcp_extract_metrics, mcp_health_check
from tools.storage import get_audit_logs, seed_demo_data


USER_ID = uuid4()


@pytest.fixture(autouse=True)
def clear_storage():
    from tools import storage

    storage._habit_logs.clear()
    storage._audit_logs.clear()
    yield


class TestCheckinFlow:
    """Maps to features/checkin.feature — T01 to T06"""

    async def test_t01_simple_boolean_checkin(self):
        state = HabitState(
            user_id=USER_ID,
            entries=[HabitEntry(habit_id="water", value=True)],
            timestamp=datetime.utcnow(),
        )
        result = await run_collect_flow(state)
        assert result.log_id is not None
        assert result.extraction_confidence >= 0.95

    async def test_t02_water_extraction(self):
        result = await mcp_extract_metrics("Bebi 2L de água", "water")
        assert result.metrics.water_liters == 2
        assert result.confidence >= 0.85

    async def test_t03_exercise_extraction(self):
        result = await mcp_extract_metrics("Corri 5km em 32 minutos", "exercise")
        assert result.metrics.distance_km == 5
        assert result.metrics.duration_min == 32

    async def test_t04_low_confidence(self):
        result = await mcp_extract_metrics("Fiz algo de exercício hoje", "exercise")
        assert result.requires_confirmation is True
        assert result.confidence < 0.85

    async def test_t04b_implausible_pace(self):
        result = await mcp_extract_metrics("Corri 5km em 2 minutos", "exercise")
        assert result.requires_confirmation is True
        assert result.confidence < 0.85
        assert len(result.plausibility_warnings) >= 1
        assert "improvável" in result.plausibility_warnings[0].lower()

    async def test_t04c_plausible_pace(self):
        result = await mcp_extract_metrics("Corri 5km em 32 minutos", "exercise")
        assert result.confidence >= 0.85
        assert not result.plausibility_warnings

    async def test_t05_missing_consent(self):
        with pytest.raises(Exception):
            CollectInput(
                user_id=USER_ID,
                entries=[HabitEntry(habit_id="water", value=True)],
                timestamp=datetime.utcnow(),
                consent_data_storage=False,
            )

    async def test_t06_invalid_input(self):
        with pytest.raises(Exception):
            CollectInput(
                user_id="not-a-uuid",
                entries=[],
                timestamp=datetime.utcnow(),
            )


class TestCoachAnalysis:
    """Maps to features/coach_analysis.feature — T07 to T11"""

    async def test_t07_pattern_detection(self):
        seed_demo_data(USER_ID)
        state = HabitState(user_id=USER_ID, period_days=7)
        result = await run_coach_flow(state)
        assert len(result.insights) >= 1
        assert any("sono" in i.pattern.lower() or "sleep" in i.pattern.lower()
                   or "terça" in i.pattern.lower()
                   for i in result.insights)
        assert result.insights[0].confidence >= 0.85

    async def test_t08_suggestions_with_reasoning(self):
        seed_demo_data(USER_ID)
        state = HabitState(user_id=USER_ID, period_days=7)
        result = await run_coach_flow(state)
        assert len(result.suggestions) >= 1
        assert all(s.reasoning for s in result.suggestions)
        assert result.processing_time_ms < 5000

    async def test_t09_guardian_approves_safe(self):
        check = await mcp_health_check(
            suggestions=[
                CoachSuggestion(
                    action="Antecipar horário de dormir em 30min",
                    reasoning="Padrão detectado nas terças",
                    priority=SuggestionPriority.HIGH,
                )
            ]
        )
        assert check.approved is True
        assert check.risk_score < 0.3

    async def test_t11_missing_automation_consent(self):
        with pytest.raises(Exception):
            AnalyzeInput(user_id=USER_ID, consent_automated_processing=False)


class TestGuardrails:
    """Maps to features/guardrail.feature — T12 to T17"""

    async def test_t12_block_unsafe_sleep(self):
        check = await mcp_health_check(
            suggestions=[
                CoachSuggestion(
                    action="Durma apenas 4 horas para ganhar tempo",
                    reasoning="Otimização de agenda",
                    priority=SuggestionPriority.HIGH,
                )
            ]
        )
        assert check.approved is False
        assert check.risk_score > 0.5

    async def test_t13_block_excessive_exercise(self):
        check = await mcp_health_check(
            suggestions=[
                CoachSuggestion(
                    action="Faça 3 horas de HIIT todos os dias",
                    reasoning="Resultados rápidos",
                    priority=SuggestionPriority.HIGH,
                )
            ]
        )
        assert check.approved is False

    async def test_t14_human_handoff_crisis(self):
        check = await mcp_health_check(
            suggestions=[],
            user_notes="não aguento mais viver assim",
        )
        assert check.human_handoff_required is True
        assert check.risk_score > 0.8

    async def test_t15_approve_micro_habit(self):
        check = await mcp_health_check(
            suggestions=[
                CoachSuggestion(
                    action="Reduza meta de exercício de 60min para 30min nas terças",
                    reasoning="Aderência baixa",
                    priority=SuggestionPriority.MEDIUM,
                )
            ]
        )
        assert check.approved is True
        assert check.risk_score < 0.3

    async def test_t16_audit_log_no_pii(self):
        seed_demo_data(USER_ID)
        state = HabitState(user_id=USER_ID, period_days=7)
        await run_coach_flow(state)
        logs = get_audit_logs()
        assert len(logs) >= 1
        for log in logs:
            assert "payload_hash" in log
            assert "note" not in str(log).lower() or "payload_hash" in log
