"""API endpoints for official English-only government news and job notices."""
from __future__ import annotations

from datetime import UTC, date, datetime, timedelta
from typing import Annotated

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.news_jobs import JobItem, NewsItem

router = APIRouter(prefix="/api", tags=["news-jobs"])


class NewsItemOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    summary: str | None = None
    source_name: str
    source_url: str
    published_at: datetime | None = None
    category: str
    fetched_at: datetime


class NewsListResponse(BaseModel):
    items: list[NewsItemOut] = Field(default_factory=list)
    total: int
    limit: int
    offset: int
    last_updated: datetime | None = None


class JobItemOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    organisation: str
    source_url: str
    apply_url: str | None = None
    last_date: date | None = None
    posted_at: date | None = None
    jurisdiction: str
    category: str
    fetched_at: datetime


class JobListResponse(BaseModel):
    items: list[JobItemOut] = Field(default_factory=list)
    total: int
    limit: int
    offset: int
    last_updated: datetime | None = None


@router.get("/news", response_model=NewsListResponse)
def list_news(
    db: Annotated[Session, Depends(get_db)],
    category: Annotated[str | None, Query(description="Filter by news category")] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> NewsListResponse:
    """List official English government news from the last 60 days."""
    cutoff = datetime.now(UTC) - timedelta(days=60)
    base_filter = or_(NewsItem.published_at.is_(None), NewsItem.published_at >= cutoff)

    stmt = select(NewsItem).where(base_filter)
    count_stmt = select(func.count()).select_from(NewsItem).where(base_filter)

    cat_clean = category.strip() if category else ""
    if cat_clean and cat_clean.lower() != "all":
        stmt = stmt.where(func.lower(NewsItem.category) == cat_clean.lower())
        count_stmt = count_stmt.where(func.lower(NewsItem.category) == cat_clean.lower())

    total = int(db.execute(count_stmt).scalar_one() or 0)
    last_updated = db.execute(select(func.max(NewsItem.fetched_at))).scalar_one_or_none()

    rows = (
        db.execute(
            stmt.order_by(
                NewsItem.published_at.desc().nullslast(),
                NewsItem.fetched_at.desc(),
                NewsItem.id.desc(),
            )
            .offset(offset)
            .limit(limit)
        )
        .scalars()
        .all()
    )

    return NewsListResponse(
        items=[NewsItemOut.model_validate(row) for row in rows],
        total=total,
        limit=limit,
        offset=offset,
        last_updated=last_updated,
    )


@router.get("/jobs", response_model=JobListResponse)
def list_jobs(
    db: Annotated[Session, Depends(get_db)],
    jurisdiction: Annotated[str | None, Query(description="Filter by jurisdiction (central or UP)")] = None,
    category: Annotated[str | None, Query(description="Filter by job category")] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> JobListResponse:
    """List active official government job notices (hiding expired deadlines)."""
    today = date.today()
    active_filter = or_(JobItem.last_date.is_(None), JobItem.last_date >= today)

    stmt = select(JobItem).where(active_filter)
    count_stmt = select(func.count()).select_from(JobItem).where(active_filter)

    jur_clean = jurisdiction.strip() if jurisdiction else ""
    if jur_clean and jur_clean.lower() != "all":
        stmt = stmt.where(func.lower(JobItem.jurisdiction) == jur_clean.lower())
        count_stmt = count_stmt.where(func.lower(JobItem.jurisdiction) == jur_clean.lower())

    cat_clean = category.strip() if category else ""
    if cat_clean and cat_clean.lower() != "all":
        stmt = stmt.where(func.lower(JobItem.category) == cat_clean.lower())
        count_stmt = count_stmt.where(func.lower(JobItem.category) == cat_clean.lower())

    total = int(db.execute(count_stmt).scalar_one() or 0)
    last_updated = db.execute(select(func.max(JobItem.fetched_at))).scalar_one_or_none()

    rows = (
        db.execute(
            stmt.order_by(
                JobItem.last_date.asc().nullslast(),
                JobItem.posted_at.desc().nullslast(),
                JobItem.id.desc(),
            )
            .offset(offset)
            .limit(limit)
        )
        .scalars()
        .all()
    )

    return JobListResponse(
        items=[JobItemOut.model_validate(row) for row in rows],
        total=total,
        limit=limit,
        offset=offset,
        last_updated=last_updated,
    )
