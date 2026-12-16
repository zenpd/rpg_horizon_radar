"""Watchlist Discovery node — runs services/discovery.py's discover() as a graph step.

The Tavily searches, the model's picks and the grounding check all stay exactly as discover()
already does them; this node only gives the graph a seat for the step. A failure is not caught
here: it propagates out of the graph invocation exactly as discover() raising already did before
this node existed, so the caller's existing error handling (services/jobs.py) is unchanged."""
from __future__ import annotations

from agents.state import AgentState
from services.discovery import discover
from shared.logger import get_logger

log = get_logger("agents.nodes.watchlist_discovery")


async def watchlist_discovery_node(state: AgentState) -> AgentState:
    inputs = state.get("collected", {})
    result = await discover(inputs["db"], inputs.get("reviewer"), inputs.get("drafter"), inputs.get("transport"))
    state.setdefault("collected", {})["result"] = result
    state["current_step"] = "watchlist_discovery"
    state["step_status"] = "completed"
    log.info("watchlist_discovery.done", proposed=len(result.get("proposed", [])), errors=len(result.get("errors", [])))
    return state
