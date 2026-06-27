"""Pydantic schemas for HabitFlow Coach agents — inputs, outputs, and shared state."""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Annotated, Literal
from uuid import UUID

from pydantic import BaseModel, Field, field_validator


# ---------------------------------------------------------------------------
# Enums
# ---------------------------------------------------------------------------


class HabitCategory(str, Enum):
    HEALTH = "health"
    EXERCISE = "exercise"
    NUTRITION = "nutrition"
    SLEEP = "sleep"
    PRODUCTIVITY = "productivity"
    SOCIAL = "social"
    MENTAL = "mental"
    OTHER = "other"


class AgentStatus(str, Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    DONE = "done"
    ERROR = "error"
    AWAITING_USER = "awaiting_user"
    AWAITING_HUMAN = "awaiting_human"


class ErrorCode(str, Enum):
    INVALID_INPUT = "INVALID_INPUT"
    CONSENT_REQUIRED = "CONSENT_REQUIRED"
    STORAGE_ERROR = "STORAGE_ERROR"
    EXTRACTION_LOW_CONFIDENCE = "EXTRACTION_LOW_CONFIDENCE"
    HEALTH_BLOCKED = "HEALTH_BLOCKED"
    RATE_LIMIT = "RATE_LIMIT"
    NOTIFY_FAILED = "NOTIFY_FAILED"
    CLASSIFIER_TIMEOUT = "CLASSIFIER_TIMEOUT"


class NotifyChannel(str, Enum):
    PUSH = "push"
    EMAIL = "email"
    WHATSAPP = "whatsapp"


class SuggestionPriority(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


# ---------------------------------------------------------------------------
# Shared primitives
# ---------------------------------------------------------------------------


class HabitEntry(BaseModel):
    habit_id: str = Field(..., min_length=1, max_length=64)
    value: bool | int | float | str
    note: str | None = Field(default=None, max_length=1024)
    scale: str | None = Field(default=None, pattern=r"^\d+-\d+$")


class ExtractedMetrics(BaseModel):
    distance_km: float | None = None
    duration_min: float | None = None
    water_liters: float | None = None
    sleep_hours: float | None = None
    count: int | None = None
    completed: bool | None = None
    custom: dict[str, float | int | str] = Field(default_factory=dict)


class CoachInsight(BaseModel):
    pattern: str = Field(..., max_length=512)
    confidence: float = Field(..., ge=0.0, le=1.0)
    category: HabitCategory


class CoachSuggestion(BaseModel):
    action: str = Field(..., max_length=512)
    reasoning: str = Field(..., max_length=512)
    priority: SuggestionPriority = SuggestionPriority.MEDIUM


class ErrorSchema(BaseModel):
    error_code: ErrorCode
    message: str
    retryable: bool
    timestamp: datetime = Field(default_factory=datetime.utcnow)


# ---------------------------------------------------------------------------
# Flow 1: Collect
# ---------------------------------------------------------------------------


class CollectInput(BaseModel):
    user_id: UUID
    entries: list[HabitEntry] = Field(..., min_length=1, max_length=20)
    mood_emoji: str | None = Field(default=None, max_length=8)
    timestamp: datetime
    consent_data_storage: bool = True

    @field_validator("consent_data_storage")
    @classmethod
    def require_consent(cls, v: bool) -> bool:
        if not v:
            raise ValueError("consent_data_storage must be true")
        return v


class CollectOutput(BaseModel):
    status: Literal["saved", "partial", "error"]
    log_id: UUID
    extracted_metrics: dict[str, ExtractedMetrics]
    classification: HabitCategory
    confidence: float = Field(..., ge=0.0, le=1.0)
    requires_confirmation: bool = False
    plausibility_warnings: list[str] = Field(default_factory=list)
    processing_time_ms: int


# ---------------------------------------------------------------------------
# Flow 2: Coach analysis
# ---------------------------------------------------------------------------


class AnalyzeInput(BaseModel):
    user_id: UUID
    period_days: int = Field(default=7, ge=1, le=90)
    categories: list[HabitCategory] = Field(default_factory=list)
    consent_automated_processing: bool = True

    @field_validator("consent_automated_processing")
    @classmethod
    def require_automation_consent(cls, v: bool) -> bool:
        if not v:
            raise ValueError("consent_automated_processing must be true")
        return v


class AnalyzeOutput(BaseModel):
    insights: list[CoachInsight]
    suggestions: list[CoachSuggestion]
    risk_flags: list[str] = Field(default_factory=list)
    risk_score: float = Field(default=0.0, ge=0.0, le=1.0)
    guardian_approved: bool
    processing_time_ms: int


# ---------------------------------------------------------------------------
# Tool I/O schemas
# ---------------------------------------------------------------------------


class HabitLogResult(BaseModel):
    log_id: UUID
    entries_saved: int


class ExtractMetricsResult(BaseModel):
    metrics: ExtractedMetrics
    confidence: float = Field(..., ge=0.0, le=1.0)
    requires_confirmation: bool = False
    plausibility_warnings: list[str] = Field(default_factory=list)


class RagChunk(BaseModel):
    text: str
    score: float
    date: datetime
    category: HabitCategory


class RagSearchResult(BaseModel):
    chunks: list[RagChunk]
    fallback: str | None = None


class StreakResult(BaseModel):
    habit_id: str
    current_streak: int
    longest_streak: int
    adherence_pct: float = Field(..., ge=0.0, le=100.0)


class HealthCheckResult(BaseModel):
    approved: bool
    risk_score: float = Field(..., ge=0.0, le=1.0)
    blocked_suggestions: list[int] = Field(default_factory=list)
    human_handoff_required: bool = False
    warnings: list[str] = Field(default_factory=list)


class NotifyResult(BaseModel):
    delivered: bool
    message_id: str | None = None
    channel: NotifyChannel


class AuditLogResult(BaseModel):
    audit_id: UUID
    recorded_at: datetime


# ---------------------------------------------------------------------------
# Orchestration state (LangGraph)
# ---------------------------------------------------------------------------


class HabitState(BaseModel):
    """Shared state persisted between graph nodes."""

    user_id: UUID
    contract_id: str | None = None
    status: AgentStatus = AgentStatus.PENDING
    current_node: str = "collector"

    # Flow 1
    entries: list[HabitEntry] = Field(default_factory=list)
    mood_emoji: str | None = None
    timestamp: datetime | None = None
    log_id: UUID | None = None
    extracted_metrics: dict[str, ExtractedMetrics] = Field(default_factory=dict)
    classification: HabitCategory | None = None
    extraction_confidence: float = 0.0
    requires_confirmation: bool = False
    plausibility_warnings: list[str] = Field(default_factory=list)

    # Flow 2
    period_days: int = 7
    categories: list[HabitCategory] = Field(default_factory=list)
    rag_chunks: list[RagChunk] = Field(default_factory=list)
    streaks: dict[str, StreakResult] = Field(default_factory=dict)
    insights: list[CoachInsight] = Field(default_factory=list)
    suggestions: list[CoachSuggestion] = Field(default_factory=list)

    # Guardian
    risk_score: float = 0.0
    risk_flags: list[str] = Field(default_factory=list)
    guardian_approved: bool = False
    human_handoff_required: bool = False
    coach_retry_count: int = 0

    # Output
    final_message: str | None = None
    error: ErrorSchema | None = None
    processing_time_ms: int = 0
    execution_logs: Annotated[list[str], Field(default_factory=list)]

    model_config = {"arbitrary_types_allowed": True}


class StatusOutput(BaseModel):
    contract_id: str
    status: AgentStatus
    current_node: str
    result: CollectOutput | AnalyzeOutput | None = None
    error: ErrorSchema | None = None


# ---------------------------------------------------------------------------
# Chat
# ---------------------------------------------------------------------------


class ChatInput(BaseModel):
    user_id: UUID
    message: str = Field(..., min_length=1, max_length=2000)
    consent: bool = True

    @field_validator("consent")
    @classmethod
    def require_consent(cls, v: bool) -> bool:
        if not v:
            raise ValueError("consent must be true")
        return v


class ChatOutput(BaseModel):
    reply: str
    intent: Literal["checkin", "analyze", "help", "demo", "unknown"]
    agents: list[str] = Field(default_factory=list)
    processing_time_ms: int
