"""Two things live in this package:

  graph / nodes/example_agent.py / nodes/supervisor.py
      The accelerator template's example LangGraph scaffold, unchanged. Not
      used by any real Horizon Radar feature — kept because
      api/routers/example.py and workflows/activities.py's run_agent_turn
      still exercise it as a proof the accelerator's LangGraph + Redis spine
      is intact.

  guardrails / human_in_loop / state / radar_graph / nodes/*_node.py /
  opportunity_analyst / swot_analyst
      Horizon Radar's real agents — Opportunity Analyst (this module),
      the SWOT Analyst (swot_analyst.py), Ask Radar (radar/ask.py) and
      Watchlist Discovery (services/discovery.py) — wired as nodes of one
      real graph (agents/radar_graph.py) behind the accelerator's own
      guardrails and human-review nodes, reused as-is rather than copied.
      Each node calls straight into its module's existing, unchanged
      prompt/schema/draft-check-revise loop; the graph only gives every run
      a seat and a shared place for guardrails to apply (see
      agents/nodes/ask_radar_node.py for the one case that matters today).
      Scoring stays rule-based (services/scoring.py, radar/rules.py) — no
      agent here scores a signal or values a company."""
