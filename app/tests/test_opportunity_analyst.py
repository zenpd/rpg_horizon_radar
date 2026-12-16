"""Opportunity Analyst agent: only runs for gate-open subsidiaries with real
(is_fictional=False) watched entities, never scores anything, and its
findings are reviewer-visible/decidable the same way signals are (same
subsidiary-visibility rule, audit-logged decisions)."""
from __future__ import annotations

import asyncio
import json
from datetime import datetime

from db import base
from db.models import OpportunityFinding

PASSWORD = "ChangeMe123!"


class FakeDrafter:
    model = "fake:model"

    def __init__(self, *replies):
        self.replies = list(replies)

    def draft(self, system, messages, schema, name="draft"):
        reply = self.replies.pop(0)
        return reply if isinstance(reply, str) else json.dumps(reply)


def login(client, email: str) -> dict:
    r = client.post("/api/v1/auth/login", json={"email": email, "password": PASSWORD})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['token']}"}


def arun(coro):
    return asyncio.run(coro)


def test_no_findings_for_a_gate_closed_subsidiary(seeded):
    from agents.opportunity_analyst import analyse

    async def go():
        async with base.get_db_session() as db:
            # KEC's gate is closed in the seed data (db/seed.py), same as the live-ingestion tests.
            summary = await analyse(db, "KEC", drafter=FakeDrafter())
            assert summary["findings"] == 0
            assert "gate is closed" in summary["errors"][0].lower()
    arun(go())


def test_run_turns_a_valid_drafted_reply_into_a_finding():
    """run() is the pure draft/check/revise loop (db- and STORE-free), so this is deterministic
    regardless of what other tests have added to the shared seeded DB/STORE."""
    from agents.opportunity_analyst import run

    news = [{"id": "N1", "about": "the subsidiary", "date": "2026-10-10", "source": "GNews", "text": "A rival is struggling.", "url": None}]
    reply = {"findings": [
        {"kind": "opportunity", "title": "Rival distress opens a window", "summary": "A rival is struggling.",
         "swot_ref": None, "effect": "A new opening worth watching.", "impact": 70, "urgency": 60,
         "action": "Monitor for a deal signal.", "evidence": ["N1"]},
    ]}
    out = run("CEAT", news, previous=[], drafter=FakeDrafter(json.dumps(reply)))
    assert out["draft"]["findings"][0]["title"] == "Rival distress opens a window"
    assert out["rounds"] == 1


def test_run_sends_an_invalid_reply_back_for_revision():
    from agents.opportunity_analyst import run

    news = [{"id": "N1", "about": "the subsidiary", "date": "2026-10-10", "source": "GNews", "text": "A rival is struggling.", "url": None}]
    bad = {"findings": [{"kind": "opportunity", "title": "Bad: cites N9", "summary": "s", "swot_ref": None,
                         "effect": "e", "impact": 70, "urgency": 60, "action": "a", "evidence": ["N9"]}]}
    good = {"findings": [{"kind": "opportunity", "title": "Fixed", "summary": "s", "swot_ref": None,
                          "effect": "e", "impact": 70, "urgency": 60, "action": "a", "evidence": ["N1"]}]}
    out = run("CEAT", news, previous=[], drafter=FakeDrafter(json.dumps(bad), json.dumps(good)))
    assert out["rounds"] == 2
    assert out["draft"]["findings"][0]["title"] == "Fixed"


def test_decide_opportunity_is_scoped_and_audited(seeded):
    async def go():
        async with base.get_db_session() as db:
            finding = OpportunityFinding(subsidiary_code="CEAT", found_on=datetime.utcnow(), kind="opportunity",
                                         title="Test finding", summary="s", effect="e", action="a",
                                         impact=50, urgency=50, evidence=[], model="fake:model", status="new")
            db.add(finding)
            await db.commit()
            await db.refresh(finding)
            return finding.id
    finding_id = arun(go())

    # strategy.kec@ is scoped to KEC only (db/seed.py) — CEAT's finding must be invisible to them.
    kec_headers = login(seeded, "strategy.kec@rpg-demo.local")
    r = seeded.get("/api/v1/opportunities", params={"subsidiary": "CEAT", "status": "new"}, headers=kec_headers)
    assert r.status_code == 200, r.text
    assert finding_id not in [f["id"] for f in r.json()]
    r = seeded.patch(f"/api/v1/opportunities/{finding_id}", json={"status": "kept"}, headers=kec_headers)
    assert r.status_code == 404, "invisible to a reviewer out of scope, same as signals.py's 404-not-403 rule"

    admin_headers = login(seeded, "compliance.admin@rpg-demo.local")
    r = seeded.get("/api/v1/opportunities", params={"subsidiary": "CEAT", "status": "new"}, headers=admin_headers)
    assert r.status_code == 200, r.text
    assert finding_id in [f["id"] for f in r.json()]

    r = seeded.patch(f"/api/v1/opportunities/{finding_id}", json={"status": "kept"}, headers=admin_headers)
    assert r.status_code == 200, r.text
    assert r.json()["status"] == "kept"
    assert r.json()["decided_by"] == "Compliance Admin"

    r = seeded.get("/api/v1/audit-log", headers=admin_headers)
    assert r.status_code == 200, r.text
    assert any(e["action"] == "decide_opportunity" and e["resource_id"] == str(finding_id) for e in r.json())
