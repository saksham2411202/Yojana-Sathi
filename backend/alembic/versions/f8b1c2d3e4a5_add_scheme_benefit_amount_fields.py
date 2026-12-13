"""add scheme benefit amount fields

Revision ID: f8b1c2d3e4a5
Revises: e7a9b4c32d1f
Create Date: 2026-11-09 21:05:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'f8b1c2d3e4a5'
down_revision: Union[str, None] = 'e7a9b4c32d1f'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column('schemes', sa.Column('benefit_amount_yearly', sa.Integer(), nullable=True))
    op.add_column('schemes', sa.Column('benefit_amount_verified', sa.Boolean(), server_default=sa.text('false'), nullable=False))


def downgrade() -> None:
    op.drop_column('schemes', 'benefit_amount_verified')
    op.drop_column('schemes', 'benefit_amount_yearly')

