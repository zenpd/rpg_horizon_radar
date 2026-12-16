"""Daily opportunity/threat findings from the Opportunity Analyst agent
(agents/opportunity_analyst.py), for real, admin-approved watched companies
only. Visible to any reviewer who can see the subsidiary (same rule as
signals/digests); running the agent on demand is compliance_admin only, same
as ingest/discovery."""
from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from api.auth import get_current_reviewer, require_role
from api.dependencies import get_db
from api.schemas.ingest import JobOut
from api.schemas.opportunity import OpportunityDecision, OpportunityFindingOut
from db.base import get_db_session
from db.models import OpportunityFinding, Reviewer, Subsidiary
from services import jobs, visibility
from services.audit import write_audit

router = APIRouter()


async def _subsidiary_map(db: AsyncSession) -> dict[str, Subsidiary]:
    result = await db.execute(select(Subsidiary))
    return {s.code: s for s in result.scalars().all()}


def _out(finding: OpportunityFinding) -> OpportunityFindingOut:
    return OpportunityFindingOut(
        id=finding.id, subsidiary_code=finding.subsidiary_code, found_on=finding.found_on, kind=finding.kind,
        title=finding.title, summary=finding.summary, swot_ref=finding.swot_ref, swot_text=finding.swot_text,
        effect=finding.effect, action=finding.action, impact=finding.impact, urgency=finding.urgency,
        evidence=finding.evidence, model=finding.model, status=finding.status,
        decided_by=finding.decided_by.name if finding.decided_by else None, decided_at=finding.decided_at,
    )


@router.get("", response_model=list[OpportunityFindingOut])
async def list_opportunities(
    subsidiary: str | None = None,
    status: str = "new",
    reviewer: Reviewer = Depends(get_current_reviewer),
    db: AsyncSession = Depends(get_db),
):
    sub_map = await _subsidiary_map(db)
    query = select(OpportunityFinding)
    if status:
        query = query.where(OpportunityFinding.status == status)
    if subsidiary:
        query = query.where(OpportunityFinding.subsidiary_code == subsidiary)
    query = query.order_by(OpportunityFinding.urgency.desc(), OpportunityFinding.found_on.desc())
    findings = (await db.execute(query)).scalars().all()
    visible = [f for f in findings if visibility.subsidiary_code_visible_to(reviewer, f.subsidiary_code, sub_map)]
    return [_out(f) for f in visible]


@router.patch("/{finding_id}", response_model=OpportunityFindingOut)
async def decide_opportunity(
    finding_id: int,
    payload: OpportunityDecision,
    reviewer: Reviewer = Depends(get_current_reviewer),
    db: AsyncSession = Depends(get_db),
):
    if payload.status not in ("kept", "dismissed"):
        raise HTTPException(status_code=422, detail="status must be 'kept' or 'dismissed'")
    sub_map = await _subsidiary_map(db)
    finding = (await db.execute(select(OpportunityFinding).where(OpportunityFinding.id == finding_id))).scalar_one_or_none()
    if finding is None or not visibility.subsidiary_code_visible_to(reviewer, finding.subsidiary_code, sub_map):
        raise HTTPException(status_code=404, detail="Finding not found")

    finding.status = payload.status
    finding.decided_by_id = reviewer.id
    finding.decided_at = datetime.utcnow()
    await db.commit()
    await db.refresh(finding)

    await write_audit(db, reviewer, "decide_opportunity", "opportunity_finding", resource_id=finding_id, detail=f"status={payload.status}")
    return _out(finding)


@router.post("/{subsidiary}/run", response_model=JobOut, status_code=202)
async def run_opportunity_analyst(subsidiary: str, admin: Reviewer = Depends(require_role("compliance_admin"))):
    async def work():
        from agents.radar_graph import radar_graph

        async with get_db_session() as db:
            state = await radar_graph.ainvoke(
                {"task": "opportunity_analyst", "collected": {"db": db, "subsidiary_code": subsidiary}}
            )
            return state["collected"]["result"]

    return jobs.start(f"opportunities:{subsidiary}", work, started_by=admin.name)
