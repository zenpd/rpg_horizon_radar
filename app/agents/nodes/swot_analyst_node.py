"""SWOT Analyst node — runs agents/swot_analyst.py's run() as a graph step.

The prompt, the JSON schema and the draft/check/revise loop all stay exactly as run() already
does them; this node only gives the graph a seat for the step. Called from swot_analyst.start()'s
own background thread (not an event loop), so this node and the graph invocation around it are
synchronous — see agents/radar_graph.py. A failure is not caught here: it propagates out of the
graph invocation exactly as run() raising AgentError already did before this node existed, so
swot_analyst.start()'s own job bookkeeping is unchanged."""
from __future__ import annotations

from agents.state import AgentState
from agents.swot_analyst import run
from shared.logger import get_logger

log = get_logger("agents.nodes.swot_analyst")


def swot_analyst_node(state: AgentState) -> AgentState:
    inputs = state.get("collected", {})
    co = inputs["company"]
    result = run(co, inputs["ctx"], inputs.get("drafter"), inputs.get("on_round"))
    state.setdefault("collected", {})["result"] = result
    state["current_step"] = "swot_analyst"
    state["step_status"] = "completed"
    log.info("swot_analyst.done", company=co, rounds=result.get("rounds"))
    return state
