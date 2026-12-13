"""add news_items and job_items tables

Revision ID: b2c3d4e5f6a7
Revises: a1b2c3d4e5f6
Create Date: 2026-12-13 13:05:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "b2c3d4e5f6a7"
down_revision: Union[str, None] = "a1b2c3d4e5f6"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "news_items",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("title", sa.Text(), nullable=False),
        sa.Column("summary", sa.Text(), nullable=True),
        sa.Column("source_name", sa.String(length=150), nullable=False),
        sa.Column("source_url", sa.String(length=1000), nullable=False),
        sa.Column("published_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("category", sa.String(length=50), nullable=False),
        sa.Column(
            "fetched_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("source_url"),
    )
    op.create_index("ix_news_items_category", "news_items", ["category"], unique=False)
    op.create_index("ix_news_items_published_at", "news_items", ["published_at"], unique=False)

    op.create_table(
        "job_items",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("title", sa.Text(), nullable=False),
        sa.Column("organisation", sa.String(length=200), nullable=False),
        sa.Column("source_url", sa.String(length=1000), nullable=False),
        sa.Column("apply_url", sa.String(length=1000), nullable=True),
        sa.Column("last_date", sa.Date(), nullable=True),
        sa.Column("posted_at", sa.Date(), nullable=True),
        sa.Column("jurisdiction", sa.String(length=20), nullable=False),
        sa.Column("category", sa.String(length=50), nullable=False),
        sa.Column(
            "fetched_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("source_url"),
    )
    op.create_index("ix_job_items_category", "job_items", ["category"], unique=False)
    op.create_index("ix_job_items_jurisdiction", "job_items", ["jurisdiction"], unique=False)
    op.create_index("ix_job_items_last_date", "job_items", ["last_date"], unique=False)
    op.create_index("ix_job_items_posted_at", "job_items", ["posted_at"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_job_items_posted_at", table_name="job_items")
    op.drop_index("ix_job_items_last_date", table_name="job_items")
    op.drop_index("ix_job_items_jurisdiction", table_name="job_items")
    op.drop_index("ix_job_items_category", table_name="job_items")
    op.drop_table("job_items")

    op.drop_index("ix_news_items_published_at", table_name="news_items")
    op.drop_index("ix_news_items_category", table_name="news_items")
    op.drop_table("news_items")
