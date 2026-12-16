from datetime import datetime

from pydantic import BaseModel, ConfigDict


class OpportunityEvidence(BaseModel):
    text: str
    source: str
    date: str | None = None
    url: str | None = None


class OpportunityFindingOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    subsidiary_code: str
    found_on: datetime
    kind: str  # opportunity | threat
    title: str
    summary: str
    swot_ref: str | None = None
    swot_text: str
    effect: str
    action: str
    impact: int
    urgency: int
    evidence: list[OpportunityEvidence]
    model: str
    status: str  # new | kept | dismissed
    decided_by: str | None = None
    decided_at: datetime | None = None


class OpportunityDecision(BaseModel):
    status: str  # kept | dismissed
