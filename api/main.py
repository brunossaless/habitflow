"""FastAPI entrypoint — contract-oriented agent endpoints."""

from __future__ import annotations

from pathlib import Path
from uuid import UUID, uuid4

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import ValidationError

from grafo.graph import run_coach_flow, run_collect_flow
from api.chat import handle_chat
from schemas.schemas import (
    AgentStatus,
    AnalyzeInput,
    AnalyzeOutput,
    ChatInput,
    ChatOutput,
    CollectInput,
    CollectOutput,
    ErrorCode,
    ErrorSchema,
    HabitCategory,
    HabitState,
    StatusOutput,
)
from tools.storage import seed_demo_data

FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"

app = FastAPI(
    title="HabitFlow Coach",
    description="Contract-oriented multi-agent habit coaching system",
    version="1.0.0",
)

_contracts: dict[str, HabitState] = {}


@app.get("/")
async def index():
    return FileResponse(FRONTEND_DIR / "index.html")


app.mount("/static", StaticFiles(directory=FRONTEND_DIR), name="static")


@app.get("/health")
async def health():
    return {"status": "ok", "version": "1.0.0"}


@app.post("/agents/habit/collect", response_model=CollectOutput)
async def collect_habit(body: CollectInput):
    try:
        state = HabitState(
            user_id=body.user_id,
            entries=body.entries,
            mood_emoji=body.mood_emoji,
            timestamp=body.timestamp,
        )
        result = await run_collect_flow(state)
        _contracts[result.contract_id] = result

        status = "saved"
        if (
            result.status == AgentStatus.AWAITING_USER
            or result.requires_confirmation
            or result.plausibility_warnings
        ):
            status = "partial"

        return CollectOutput(
            status=status,
            log_id=result.log_id or uuid4(),
            extracted_metrics=result.extracted_metrics,
            classification=result.classification or HabitCategory.OTHER,
            confidence=result.extraction_confidence,
            requires_confirmation=result.requires_confirmation,
            plausibility_warnings=result.plausibility_warnings,
            processing_time_ms=result.processing_time_ms,
        )
    except ValidationError as e:
        raise HTTPException(
            status_code=400,
            detail=ErrorSchema(
                error_code=ErrorCode.INVALID_INPUT,
                message=str(e),
                retryable=False,
            ).model_dump(),
        )


@app.post("/agents/coach/analyze", response_model=AnalyzeOutput)
async def analyze_habits(body: AnalyzeInput):
    seed_demo_data(body.user_id)

    state = HabitState(
        user_id=body.user_id,
        period_days=body.period_days,
        categories=body.categories,
    )
    result = await run_coach_flow(state)
    _contracts[result.contract_id] = result

    return AnalyzeOutput(
        insights=result.insights,
        suggestions=result.suggestions,
        risk_flags=result.risk_flags,
        risk_score=result.risk_score,
        guardian_approved=result.guardian_approved,
        processing_time_ms=result.processing_time_ms,
    )


@app.get("/agents/coach/status/{contract_id}", response_model=StatusOutput)
async def get_status(contract_id: str):
    state = _contracts.get(contract_id)
    if not state:
        raise HTTPException(status_code=404, detail="Contract not found")
    return StatusOutput(
        contract_id=contract_id,
        status=state.status,
        current_node=state.current_node,
        error=state.error,
    )


@app.post("/demo/seed/{user_id}")
async def seed_user(user_id: UUID):
    seed_demo_data(user_id)
    return {"seeded": True, "user_id": str(user_id)}


@app.post("/agents/chat", response_model=ChatOutput)
async def chat(body: ChatInput):
    reply, intent, agents, elapsed = await handle_chat(body.user_id, body.message)
    return ChatOutput(
        reply=reply,
        intent=intent,
        agents=agents,
        processing_time_ms=elapsed,
    )
