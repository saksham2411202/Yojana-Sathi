"""add phase6 ingestion fields

Revision ID: a1b2c3d4e5f6
Revises: f8b1c2d3e4a5
Create Date: 2026-11-12 20:20:00.000000

"""
from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


# revision identifiers, used by Alembic.
revision: str = 'a1b2c3d4e5f6'
down_revision: str | None = 'f8b1c2d3e4a5'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column('schemes', sa.Column('need_slug', sa.String(length=100), nullable=True))
    op.create_index(op.f('ix_schemes_need_slug'), 'schemes', ['need_slug'], unique=True)
    op.add_column('schemes', sa.Column('is_sample', sa.Boolean(), server_default=sa.text('false'), nullable=False))
    op.add_column('schemes', sa.Column('benefits_raw', sa.Text(), nullable=True))
    op.add_column('schemes', sa.Column('benefits_page', sa.Integer(), nullable=True))
    op.add_column('schemes', sa.Column('unmapped_conditions', postgresql.JSONB(astext_type=sa.Text()), nullable=True))

    op.add_column('scheme_rules', sa.Column('source_quote', sa.Text(), nullable=True))
    op.add_column('scheme_rules', sa.Column('page', sa.Integer(), nullable=True))


def downgrade() -> None:
    op.drop_column('scheme_rules', 'page')
    op.drop_column('scheme_rules', 'source_quote')

    op.drop_column('schemes', 'unmapped_conditions')
    op.drop_column('schemes', 'benefits_page')
    op.drop_column('schemes', 'benefits_raw')
    op.drop_column('schemes', 'is_sample')
    op.drop_index(op.f('ix_schemes_need_slug'), table_name='schemes')
    op.drop_column('schemes', 'need_slug')

