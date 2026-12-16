"""Horizon Radar's real LangGraph graph: the four agents that already called an LLM directly
(Opportunity Analyst, SWOT Analyst, Ask Radar, Watchlist Discovery), as proper graph nodes behind
one shared supervisor and the accelerator's own guardrails/human-review nodes, instead of four
separate ad-hoc call sites. None of their prompts, schemas or draft/check/revise loops change —
see each node's docstring in agents/nodes/. Scoring (services/scoring.py, radar/rules.py) is not
part of this graph and stays rule-based, by design — see agents/__init__.py.

Flow: guardrails -> supervisor -> (the one specialist state["task"] names) -> supervisor ->
respond_and_wait, same supervisor-loop shape as the accelerator baseline in agents/graph.py. A
flagged question (Ask Radar only; see agents/nodes/ask_radar_node.py) is routed to human_review
instead of ever reaching the specialist.

Two entry points, because the four callers run in two different contexts:
  - ``radar_graph.ainvoke(...)`` — Opportunity Analyst and Watchlist Discovery, called from an
    async services.jobs.start() work() closure.
  - ``radar_graph.invoke(...)`` — SWOT Analyst (already inside its own background thread,
    agents/swot_analyst.py's start()) and Ask Radar (a synchronous FastAPI route, run in the
    threadpool). Neither has an event loop to await into.
Each invocation only ever reaches the one specialist its task names, so a sync node never runs
under ainvoke's caller and an async node never runs under invoke's — see each node's own file."""
from __future__ import annotations

from langgraph.graph import END, StateGraph

from agents.guardrails import guardrails_node
from agents.human_in_loop import human_review_node
from agents.nodes.ask_radar_node import ask_radar_node
from agents.nodes.opportunity_analyst_node import opportunity_analyst_node
from agents.nodes.radar_supervisor import next_agent, supervisor_node
from agents.nodes.swot_analyst_node import swot_analyst_node
from agents.nodes.watchlist_discovery_node import watchlist_discovery_node
from agents.state import AgentState


def _respond_and_wait_node(state: AgentState) -> AgentState:
    """Terminal: the step is done (or failed) — return control to the caller."""
    return state


def _error_node(state: AgentState) -> AgentState:
    state["current_step"] = "error_handler"
    return state


def build_graph() -> StateGraph:
    g = StateGraph(AgentState)

    g.add_node("guardrails", guardrails_node)
    g.add_node("supervisor", supervisor_node)
    g.add_node("opportunity_analyst", opportunity_analyst_node)
    g.add_node("swot_analyst", swot_analyst_node)
    g.add_node("ask_radar", ask_radar_node)
    g.add_node("watchlist_discovery", watchlist_discovery_node)
    g.add_node("human_review", human_review_node)
    g.add_node("respond_and_wait", _respond_and_wait_node)
    g.add_node("error_handler", _error_node)

    g.set_entry_point("guardrails")
    g.add_edge("guardrails", "supervisor")

    g.add_conditional_edges(
        "supervisor",
        next_agent,
        {
            "opportunity_analyst": "opportunity_analyst",
            "swot_analyst": "swot_analyst",
            "ask_radar": "ask_radar",
            "watchlist_discovery": "watchlist_discovery",
            "human_review": "human_review",
            "respond_and_wait": "respond_and_wait",
            "error_handler": "error_handler",
        },
    )

    for node in ("opportunity_analyst", "swot_analyst", "ask_radar", "watchlist_discovery"):
        g.add_edge(node, "supervisor")

    g.add_edge("human_review", END)
    g.add_edge("respond_and_wait", END)
    g.add_edge("error_handler", END)
    return g


radar_graph = build_graph().compile()
