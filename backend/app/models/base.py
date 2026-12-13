"""SQLAlchemy Base and ORM models."""
from __future__ import annotations

import uuid
from datetime import date, datetime
from typing import Any

from sqlalchemy import Boolean, Date, DateTime, ForeignKey, Integer, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship, validates

from app.schemas.profile import PROFILE_FIELDS


class Base(DeclarativeBase):
    pass


class Need(Base):
    __tablename__ = "needs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    slug: Mapped[str] = mapped_column(String(100), unique=True, nullable=False, index=True)
    icon: Mapped[str] = mapped_column(String(100), nullable=False, default="")
    label: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)

    schemes: Mapped[list[Scheme]] = relationship(
        "Scheme", secondary="scheme_needs", back_populates="needs"
    )


class Scheme(Base):
    __tablename__ = "schemes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    name_local: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False, default=dict)
    ministry: Mapped[str | None] = mapped_column(String(255), nullable=True)
    level: Mapped[str] = mapped_column(String(20), nullable=False, default="central")  # central | state
    state: Mapped[str | None] = mapped_column(String(100), nullable=True)
    benefit_summary: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False, default=dict)
    source_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    apply_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    eligibility_summary: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)
    documents_note: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)
    benefit_amount_yearly: Mapped[int | None] = mapped_column(Integer, nullable=True)
    benefit_amount_verified: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    last_verified: Mapped[date | None] = mapped_column(Date, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    need_slug: Mapped[str | None] = mapped_column(String(100), unique=True, nullable=True, index=True)
    is_sample: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    benefits_raw: Mapped[str | None] = mapped_column(Text, nullable=True)
    benefits_page: Mapped[int | None] = mapped_column(Integer, nullable=True)
    unmapped_conditions: Mapped[list[Any] | None] = mapped_column(JSONB, nullable=True, default=list)

    needs: Mapped[list[Need]] = relationship(
        "Need", secondary="scheme_needs", back_populates="schemes"
    )
    rules: Mapped[list[SchemeRule]] = relationship(
        "SchemeRule", back_populates="scheme", cascade="all, delete-orphan"
    )
    documents: Mapped[list[SchemeDocument]] = relationship(
        "SchemeDocument", back_populates="scheme", cascade="all, delete-orphan"
    )

    @validates("source_url", "apply_url")
    def validate_gov_url(self, key: str, value: str | None) -> str | None:
        if value is None:
            return None
        from urllib.parse import urlparse

        parsed = urlparse(value)
        if parsed.scheme != "https":
            raise ValueError(f"{key} must use HTTPS protocol")
        host = (parsed.hostname or "").lower()
        allowed_suffixes = (".gov.in", ".nic.in", ".gov")
        if not (host in ("gov.in", "nic.in", "gov") or any(host.endswith(s) for s in allowed_suffixes)):
            raise ValueError(f"{key} domain must end in .gov.in, .nic.in or .gov (got {host})")
        return value


class SchemeNeed(Base):
    __tablename__ = "scheme_needs"

    scheme_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("schemes.id", ondelete="CASCADE"), primary_key=True
    )
    need_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("needs.id", ondelete="CASCADE"), primary_key=True
    )


class SchemeRule(Base):
    __tablename__ = "scheme_rules"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    scheme_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("schemes.id", ondelete="CASCADE"), nullable=False, index=True
    )
    field: Mapped[str] = mapped_column(String(100), nullable=False)
    operator: Mapped[str] = mapped_column(String(20), nullable=False)  # eq|neq|gt|gte|lt|lte|in|not_in
    value: Mapped[Any] = mapped_column(JSONB, nullable=False)
    rule_group: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    is_required: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    review_status: Mapped[str] = mapped_column(String(20), nullable=False, default="pending")  # pending|approved|rejected
    source_quote: Mapped[str | None] = mapped_column(Text, nullable=True)
    page: Mapped[int | None] = mapped_column(Integer, nullable=True)

    scheme: Mapped[Scheme] = relationship("Scheme", back_populates="rules")

    @validates("field")
    def validate_field(self, key: str, value: str) -> str:
        if value not in PROFILE_FIELDS:
            raise ValueError(f"Invalid scheme rule field '{value}'. Must be in PROFILE_FIELDS: {PROFILE_FIELDS}")
        return value


class SchemeDocument(Base):
    __tablename__ = "scheme_documents"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    scheme_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("schemes.id", ondelete="CASCADE"), nullable=False, index=True
    )
    document_name: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    where_to_obtain: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False, default=dict)
    is_mandatory: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    scheme: Mapped[Scheme] = relationship("Scheme", back_populates="documents")


class Question(Base):
    __tablename__ = "questions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    profile_field: Mapped[str] = mapped_column(String(100), unique=True, nullable=False, index=True)
    input_type: Mapped[str] = mapped_column(String(50), nullable=False)  # single_choice|number|yes_no|state_picker
    options: Mapped[Any | None] = mapped_column(JSONB, nullable=True)
    validation: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)
    label: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    help_text: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)

    @validates("profile_field")
    def validate_profile_field(self, key: str, value: str) -> str:
        if value not in PROFILE_FIELDS:
            raise ValueError(f"Invalid question profile_field '{value}'. Must be in PROFILE_FIELDS: {PROFILE_FIELDS}")
        return value


class UserSession(Base):
    __tablename__ = "user_sessions"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    language: Mapped[str] = mapped_column(String(10), nullable=False, default="en")
    selected_need_ids: Mapped[list[int]] = mapped_column(JSONB, nullable=False, default=list)
    answers: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=func.now())
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class Guide(Base):
    __tablename__ = "guides"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    slug: Mapped[str] = mapped_column(String(100), unique=True, nullable=False, index=True)
    title: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    summary: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    steps: Mapped[list[Any]] = mapped_column(JSONB, nullable=False)
    documents: Mapped[list[Any]] = mapped_column(JSONB, nullable=False)
    benefits: Mapped[list[Any] | None] = mapped_column(JSONB, nullable=True)
    eligibility: Mapped[list[Any] | None] = mapped_column(JSONB, nullable=True)
    rejection_reasons: Mapped[list[Any] | None] = mapped_column(JSONB, nullable=True)
    audience_tags: Mapped[list[Any] | None] = mapped_column(JSONB, nullable=True)
    department: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)
    faq_ids: Mapped[list[int] | None] = mapped_column(JSONB, nullable=True)
    official_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    last_verified: Mapped[date | None] = mapped_column(Date, nullable=True)
    is_sample: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    @validates("official_url")
    def validate_official_url(self, key: str, value: str | None) -> str | None:
        if value is None:
            return None
        from urllib.parse import urlparse

        parsed = urlparse(value)
        if parsed.scheme != "https":
            raise ValueError(f"{key} must use HTTPS protocol")
        host = (parsed.hostname or "").lower()
        allowed_suffixes = (".gov.in", ".nic.in", ".gov")
        if not (host in ("gov.in", "nic.in", "gov") or any(host.endswith(s) for s in allowed_suffixes)):
            raise ValueError(f"{key} domain must end in .gov.in, .nic.in or .gov (got {host})")
        return value


class FAQ(Base):
    __tablename__ = "faqs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    question: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    answer: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    category: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    is_sample: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)


