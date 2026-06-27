"""TypedDict state for LangGraph (Python 3.9 compatible)."""

from __future__ import annotations

from typing import Any, Dict, List, Optional, TypedDict


class GraphState(TypedDict, total=False):
    user_id: str
    contract_id: Optional[str]
    status: str
    current_node: str
    entries: List[Any]
    mood_emoji: Optional[str]
    timestamp: Optional[str]
    log_id: Optional[str]
    extracted_metrics: Dict[str, Any]
    classification: Optional[str]
    extraction_confidence: float
    requires_confirmation: bool
    plausibility_warnings: List[str]
    period_days: int
    categories: List[str]
    rag_chunks: List[Any]
    streaks: Dict[str, Any]
    insights: List[Any]
    suggestions: List[Any]
    risk_score: float
    risk_flags: List[str]
    guardian_approved: bool
    human_handoff_required: bool
    coach_retry_count: int
    final_message: Optional[str]
    error: Optional[Any]
    processing_time_ms: int
    execution_logs: List[str]
