"""Ask Radar node — runs radar/ask.py's answer() as a graph step.

The rules-first matching, and the small-model fallback it only reaches when no rule fires, stay
exactly as answer() already does them; this node only gives the graph a seat for the step. Unlike
the other three specialists, a user types the input here, so this is the one task routed through
guardrails for a real reason: agents/radar_graph.py puts the question into state["messages"]
before the graph runs, and a flagged question never reaches this node — the supervisor routes it
to human_review instead (see next_agent in agents/nodes/radar_supervisor.py)."""
from __future__ import annotations

from agents.state import AgentState
from radar.ask import answer
from shared.logger import get_logger

log = get_logger("agents.nodes.ask_radar")


def ask_radar_node(state: AgentState) -> AgentState:
    inputs = state.get("collected", {})
    co, question = inputs["company"], inputs["question"]
    result = answer(co, question)
    state.setdefault("collected", {})["result"] = result
    state["current_step"] = "ask_radar"
    state["step_status"] = "completed"
    log.info("ask_radar.done", company=co, fallback=bool(result.get("fallback")))
    return state
