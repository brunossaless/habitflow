"""LangGraph orchestration — HabitFlow Coach pipeline."""

from __future__ import annotations

import time
from typing import Literal
from uuid import uuid4

from langgraph.graph import END, StateGraph

from grafo.nodes.analyzer import analyzer_node
from grafo.nodes.coach import coach_node
from grafo.nodes.collector import collector_node
from grafo.nodes.guardian import guardian_node
from grafo.nodes.notifier import notifier_node
from grafo.state import GraphState
from schemas.schemas import AgentStatus, HabitState


def route_after_analyzer(state: GraphState) -> Literal["coach", "user_review"]:
    if state.get("requires_confirmation") or state.get("extraction_confidence", 0) < 0.85:
        return "user_review"
    return "coach"


def route_after_guardian(state: GraphState) -> Literal["notifier", "coach_retry", "human_handoff"]:
    if state.get("human_handoff_required"):
        return "human_handoff"
    if state.get("guardian_approved"):
        return "notifier"
    if state.get("coach_retry_count", 0) < 2:
        return "coach_retry"
    return "human_handoff"


def user_review_node(state: GraphState) -> dict:
    logs = list(state.get("execution_logs", []))
    logs.append("user_review: low confidence — awaiting confirmation")
    return {
        "status": AgentStatus.AWAITING_USER.value,
        "current_node": "user_review",
        "execution_logs": logs,
    }


def coach_retry_node(state: GraphState) -> dict:
    count = state.get("coach_retry_count", 0) + 1
    logs = list(state.get("execution_logs", []))
    logs.append(f"coach_retry: attempt {count}")
    return {
        "coach_retry_count": count,
        "guardian_approved": False,
        "execution_logs": logs,
    }


def human_handoff_node(state: GraphState) -> dict:
    logs = list(state.get("execution_logs", []))
    logs.append("human_handoff: escalated to reviewer")
    return {
        "status": AgentStatus.AWAITING_HUMAN.value,
        "current_node": "human_handoff",
        "execution_logs": logs,
    }


def build_collect_graph():
    graph = StateGraph(GraphState)
    graph.add_node("collector", collector_node)
    graph.add_node("analyzer", analyzer_node)
    graph.add_node("user_review", user_review_node)
    graph.set_entry_point("collector")
    graph.add_edge("collector", "analyzer")
    graph.add_conditional_edges(
        "analyzer",
        route_after_analyzer,
        {"coach": END, "user_review": "user_review"},
    )
    graph.add_edge("user_review", END)
    return graph.compile()


def build_coach_graph():
    graph = StateGraph(GraphState)
    graph.add_node("coach", coach_node)
    graph.add_node("guardian", guardian_node)
    graph.add_node("coach_retry", coach_retry_node)
    graph.add_node("notifier", notifier_node)
    graph.add_node("human_handoff", human_handoff_node)
    graph.set_entry_point("coach")
    graph.add_edge("coach", "guardian")
    graph.add_conditional_edges(
        "guardian",
        route_after_guardian,
        {
            "notifier": "notifier",
            "coach_retry": "coach_retry",
            "human_handoff": "human_handoff",
        },
    )
    graph.add_edge("coach_retry", "coach")
    graph.add_edge("notifier", END)
    graph.add_edge("human_handoff", END)
    return graph.compile()


collect_graph = build_collect_graph()
coach_graph = build_coach_graph()


async def run_collect_flow(state: HabitState) -> HabitState:
    start = time.time()
    state.contract_id = state.contract_id or f"collect-{uuid4().hex[:8]}"
    payload = state.model_dump(mode="json")
    result = await collect_graph.ainvoke(payload)
    merged = {**payload, **result}
    merged["processing_time_ms"] = int((time.time() - start) * 1000)
    return HabitState.model_validate(merged)


async def run_coach_flow(state: HabitState) -> HabitState:
    start = time.time()
    state.contract_id = state.contract_id or f"coach-{uuid4().hex[:8]}"
    payload = state.model_dump(mode="json")
    result = await coach_graph.ainvoke(payload)
    merged = {**payload, **result}
    merged["processing_time_ms"] = int((time.time() - start) * 1000)
    return HabitState.model_validate(merged)
