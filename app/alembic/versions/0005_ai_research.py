"""AI research layer, part 1 — Entity.role + opportunity findings

Entity.role (competitor | target) distinguishes a watched rival from a
possible acquisition target, for the new real-entity-only research agents
(app/agents/opportunity_analyst.py and friends). Purely additive: existing
Entity columns (is_fictional, approved_by_id, approved_at, the 3-state
status check) are untouched — this is a parallel layer on top of the
existing compliance-gated, approval-workflow model, not a replacement of it.

opportunity_findings is one row per opportunity or threat the daily
Opportunity Analyst finds in a subsidiary's news, with the SWOT item it
affects and the evidence it cites.

Revision ID: 0005_ai_research
Revises: 0004_ripple_effects
Create Date: 2026-10-13 00:00:00
"""
from __future__ import annotations

import sqlalchemy as sa

from alembic import op

revision = "0005_ai_research"
down_revision = "0004_ripple_effects"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("entities") as batch:
        batch.add_column(sa.Column("role", sa.String(length=16), nullable=False, server_default="competitor"))

    op.create_table(
        "opportunity_findings",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("subsidiary_code", sa.String(length=32), sa.ForeignKey("subsidiaries.code"), nullable=False),
        sa.Column("found_on", sa.DateTime(), nullable=False),
        sa.Column("kind", sa.String(length=16), nullable=False),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("summary", sa.Text(), nullable=False, server_default=""),
        sa.Column("swot_ref", sa.String(length=8), nullable=True),
        sa.Column("swot_text", sa.Text(), nullable=False, server_default=""),
        sa.Column("effect", sa.Text(), nullable=False, server_default=""),
        sa.Column("action", sa.Text(), nullable=False, server_default=""),
        sa.Column("impact", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("urgency", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("evidence", sa.JSON(), nullable=False, server_default="[]"),
        sa.Column("model", sa.String(length=128), nullable=False, server_default=""),
        sa.Column("status", sa.String(length=16), nullable=False, server_default="new"),
        sa.Column("decided_by_id", sa.Integer(), sa.ForeignKey("reviewers.id"), nullable=True),
        sa.Column("decided_at", sa.DateTime(), nullable=True),
        sa.CheckConstraint("kind in ('opportunity', 'threat')", name="ck_finding_kind"),
        sa.CheckConstraint("status in ('new', 'kept', 'dismissed')", name="ck_finding_status"),
    )
    op.create_index("ix_opportunity_findings_subsidiary_code", "opportunity_findings", ["subsidiary_code"])
    op.create_index("ix_opportunity_findings_found_on", "opportunity_findings", ["found_on"])


def downgrade() -> None:
    op.drop_index("ix_opportunity_findings_found_on", table_name="opportunity_findings")
    op.drop_index("ix_opportunity_findings_subsidiary_code", table_name="opportunity_findings")
    op.drop_table("opportunity_findings")

    with op.batch_alter_table("entities") as batch:
        batch.drop_column("role")
