"""Supervisor node for Horizon Radar's real graph (agents/radar_graph.py) — routes to the one
specialist the caller already asked for (state["task"]), not an LLM intent classifier: each task
has exactly one caller (a specific API route), so there is nothing to infer.

Reuses agents.nodes.supervisor's step-budget shape but keeps its own next_agent(), since the
accelerator's generic one (which always runs "example_agent") is still exercised as-is by
api/routers/example.py and workflows/activities.py."""
from __future__ import annotations

from agents.state import AgentState

# Per-turn step budget — prevents infinite supervisor loops (same baseline as the accelerator).
_MAX_STEPS_PER_TURN = 6

_TASK_NODE = {
    "opportunity_analyst": "opportunity_analyst",
    "swot_analyst": "swot_analyst",
    "ask_radar": "ask_radar",
    "watchlist_discovery": "watchlist_discovery",
}


def supervisor_node(state: AgentState) -> AgentState:
    state["turn_count"] = state.get("turn_count", 0) + 1
    state.setdefault("current_step", "supervisor")
    return state


def next_agent(state: AgentState) -> str:
    """Conditional-edge router. Returns the name of the next node."""
    if state.get("human_review_reason"):
        return "human_review"
    if state.get("turn_count", 0) >= _MAX_STEPS_PER_TURN:
        return "respond_and_wait"
    if state.get("step_status") in ("completed", "failed"):
        return "respond_and_wait"

    node = _TASK_NODE.get(state.get("task"))
    if node is None:
        state["step_status"] = "failed"
        state.setdefault("collected", {})["error"] = f"No specialist for task {state.get('task')!r}."
        return "error_handler"
    return node
