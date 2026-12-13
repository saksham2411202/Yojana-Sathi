"""SQLAlchemy ORM models for official government news and job items."""
from __future__ import annotations

from datetime import date, datetime
from urllib.parse import urlparse

from sqlalchemy import Date, DateTime, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, validates

from app.models.base import Base


def _validate_official_url(key: str, value: str | None) -> str | None:
    if value is None:
        return None
    parsed = urlparse(value)
    if parsed.scheme != "https":
        raise ValueError(f"{key} must use HTTPS protocol")
    host = (parsed.hostname or "").lower()
    allowed_suffixes = (".gov.in", ".nic.in")
    if not (host in ("gov.in", "nic.in") or any(host.endswith(s) for s in allowed_suffixes)):
        raise ValueError(f"{key} domain must end in .gov.in or .nic.in (got {host})")
    return value


class NewsItem(Base):
    """Official English government news/press release item."""

    __tablename__ = "news_items"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    title: Mapped[str] = mapped_column(Text, nullable=False)
    summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    source_name: Mapped[str] = mapped_column(String(150), nullable=False)
    source_url: Mapped[str] = mapped_column(String(1000), unique=True, nullable=False)
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True, index=True)
    category: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    fetched_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    @validates("source_url")
    def validate_source_url(self, key: str, value: str) -> str:
        res = _validate_official_url(key, value)
        if res is None:
            raise ValueError("source_url cannot be None")
        return res


class JobItem(Base):
    """Official English government job/recruitment notice item."""

    __tablename__ = "job_items"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    title: Mapped[str] = mapped_column(Text, nullable=False)
    organisation: Mapped[str] = mapped_column(String(200), nullable=False)
    source_url: Mapped[str] = mapped_column(String(1000), unique=True, nullable=False)
    apply_url: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    last_date: Mapped[date | None] = mapped_column(Date, nullable=True, index=True)
    posted_at: Mapped[date | None] = mapped_column(Date, nullable=True, index=True)
    jurisdiction: Mapped[str] = mapped_column(String(20), nullable=False, index=True)  # central | UP
    category: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    fetched_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    @validates("source_url", "apply_url")
    def validate_urls(self, key: str, value: str | None) -> str | None:
        return _validate_official_url(key, value)
