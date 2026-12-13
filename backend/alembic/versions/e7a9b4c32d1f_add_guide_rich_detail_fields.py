"""add_guide_rich_detail_fields

Revision ID: e7a9b4c32d1f
Revises: d6f8a3c21e4b
Create Date: 2026-11-09 20:40:00.000000

"""
from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

# revision identifiers, used by Alembic.
revision: str = 'e7a9b4c32d1f'
down_revision: str | None = 'd6f8a3c21e4b'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column('guides', sa.Column('benefits', postgresql.JSONB(astext_type=sa.Text()), nullable=True))
    op.add_column('guides', sa.Column('eligibility', postgresql.JSONB(astext_type=sa.Text()), nullable=True))
    op.add_column('guides', sa.Column('rejection_reasons', postgresql.JSONB(astext_type=sa.Text()), nullable=True))
    op.add_column('guides', sa.Column('audience_tags', postgresql.JSONB(astext_type=sa.Text()), nullable=True))
    op.add_column('guides', sa.Column('department', postgresql.JSONB(astext_type=sa.Text()), nullable=True))
    op.add_column('guides', sa.Column('faq_ids', postgresql.JSONB(astext_type=sa.Text()), nullable=True))


def downgrade() -> None:
    op.drop_column('guides', 'faq_ids')
    op.drop_column('guides', 'department')
    op.drop_column('guides', 'audience_tags')
    op.drop_column('guides', 'rejection_reasons')
    op.drop_column('guides', 'eligibility')
    op.drop_column('guides', 'benefits')

