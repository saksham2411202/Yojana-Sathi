"""add_scheme_catalog_fields

Revision ID: c5e7b2d19f3a
Revises: 870869fc0217
Create Date: 2026-11-04 22:45:00.000000

"""
from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

# revision identifiers, used by Alembic.
revision: str = 'c5e7b2d19f3a'
down_revision: str | None = '870869fc0217'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column('schemes', sa.Column('apply_url', sa.Text(), nullable=True))
    op.add_column('schemes', sa.Column('eligibility_summary', postgresql.JSONB(astext_type=sa.Text()), nullable=True))
    op.add_column('schemes', sa.Column('documents_note', postgresql.JSONB(astext_type=sa.Text()), nullable=True))


def downgrade() -> None:
    op.drop_column('schemes', 'documents_note')
    op.drop_column('schemes', 'eligibility_summary')
    op.drop_column('schemes', 'apply_url')

