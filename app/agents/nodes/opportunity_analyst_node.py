"""Opportunity Analyst node — runs agents/opportunity_analyst.py's analyse() as a graph step.

The prompt, the JSON schema and the draft/check/revise loop all stay exactly as analyse() already
does them; this node only gives the graph a seat for the step. A failure is not caught here: it
propagates out of the graph invocation exactly as analyse() raising already did before this node
existed, so the caller's existing error handling (services/jobs.py) is unchanged."""
from __future__ import annotations

from agents.opportunity_analyst import analyse
from agents.state import AgentState
from shared.logger import get_logger

log = get_logger("agents.nodes.opportunity_analyst")


async def opportunity_analyst_node(state: AgentState) -> AgentState:
    inputs = state.get("collected", {})
    code = inputs["subsidiary_code"]
    result = await analyse(inputs["db"], code, inputs.get("drafter"), inputs.get("transport"))
    state.setdefault("collected", {})["result"] = result
    state["current_step"] = "opportunity_analyst"
    state["step_status"] = "completed"
    log.info("opportunity_analyst.done", subsidiary=code, findings=result.get("findings"))
    return state
