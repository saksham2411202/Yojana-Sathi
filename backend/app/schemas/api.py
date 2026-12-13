"""Pydantic schemas for guided-flow API."""
from __future__ import annotations

import uuid
from datetime import date, datetime
from typing import Any

from pydantic import BaseModel, Field


class NeedResponse(BaseModel):
    id: int
    slug: str
    icon: str
    label: str


class CreateSessionRequest(BaseModel):
    language: str = "en"


class SessionResponse(BaseModel):
    id: uuid.UUID
    language: str
    selected_need_ids: list[int] = Field(default_factory=list)
    answers: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime
    expires_at: datetime | None


class UpdateNeedsRequest(BaseModel):
    need_ids: list[int]


class NextQuestionResponse(BaseModel):
    done: bool
    profile_field: str | None = None
    input_type: str | None = None
    options: Any | None = None
    label: str | None = None
    help_text: str | None = None
    version: int | None = None
    question_number: int | None = None
    total_questions: int | None = None


class AnswerRequest(BaseModel):
    profile_field: str
    value: Any | None = None
    unknown: bool = False


class UndoAnswerResponse(BaseModel):
    removed_field: str | None
    remaining_answers: dict[str, Any]


class SchemeItemResponse(BaseModel):
    id: int
    name: str
    benefit_summary: str
    source_url: str | None
    apply_url: str | None = None
    last_verified: date | None
    freshness: str = "stale"
    benefit_amount_yearly: int | None = None
    benefit_amount_verified: bool = False
    matched_reasons: list[str] = Field(default_factory=list)
    missing_fields: list[str] = Field(default_factory=list)
    failed_reasons: list[str] = Field(default_factory=list)
    documents: list[SchemeDocumentResponse] = Field(default_factory=list)


class MatchesResponse(BaseModel):
    eligible: list[SchemeItemResponse] = Field(default_factory=list)
    needs_info: list[SchemeItemResponse] = Field(default_factory=list)
    not_eligible: list[SchemeItemResponse] = Field(default_factory=list)


class SchemeDocumentResponse(BaseModel):
    id: int | None = None
    name: str = ""
    document_name: str = ""
    where_to_obtain: str = ""
    is_mandatory: bool = False


DocumentResponse = SchemeDocumentResponse


class SchemeDetailResponse(BaseModel):
    id: int
    name: str
    ministry: str | None
    level: str
    state: str | None
    benefit_summary: str
    source_url: str | None
    apply_url: str | None = None
    eligibility_summary: list[str] | str | None = None
    documents_note: str | None = None
    last_verified: str | None = None
    freshness: str = "stale"
    benefit_amount_yearly: int | None = None
    benefit_amount_verified: bool = False
    is_active: bool
    is_sample: bool = False
    criteria: list[str] = Field(default_factory=list)
    documents: list[SchemeDocumentResponse] = Field(default_factory=list)


class SchemeCatalogItem(BaseModel):
    id: int
    name: str
    benefit_summary: str
    level: str
    state: str | None
    needs: list[str] = Field(default_factory=list)
    is_sample: bool = False
    source_url: str | None = None
    apply_url: str | None = None
    last_verified: date | None = None
    freshness: str = "stale"
    benefit_amount_yearly: int | None = None
    benefit_amount_verified: bool = False


class SchemeCatalogListResponse(BaseModel):
    items: list[SchemeCatalogItem]
    total: int
    page: int
    page_size: int
    total_pages: int


class MissedBenefitsResponse(BaseModel):
    eligible_count: int
    total_yearly_amount: int
    excluded_count: int


class NearMissItem(BaseModel):
    field: str
    rule_text: str | dict[str, str]
    gap: int | float | None = None
    age_years: int | None = None
    gap_text: str | dict[str, str] | None = None
    scheme_id: int | None = None
    scheme_name: str | None = None


class SessionInsightsResponse(BaseModel):
    missed_benefits: MissedBenefitsResponse
    near_misses: list[NearMissItem]
    scheme_freshness: dict[int, str]


class SchemeStatsResponse(BaseModel):
    total: int
    by_level: dict[str, int]
    by_need: dict[str, int]


class CriterionCheckResult(BaseModel):
    field: str
    rendered_text: str
    status: str  # "met" | "not_met" | "unknown"


class SchemeCheckRequest(BaseModel):
    profile: dict[str, Any] = Field(default_factory=dict)
    session_id: uuid.UUID | None = None


class SchemeCheckResponse(BaseModel):
    scheme_id: int
    status: str  # "ELIGIBLE" | "NOT_ELIGIBLE" | "NEEDS_INFO"
    criteria: list[CriterionCheckResult] = Field(default_factory=list)
    missing_fields: list[str] = Field(default_factory=list)
    questions: list[NextQuestionResponse] = Field(default_factory=list)



class ChecklistItem(BaseModel):
    document_name: str
    where_to_obtain: str
    is_mandatory: bool
    scheme_names: list[str] = Field(default_factory=list)


class ChecklistResponse(BaseModel):
    documents: list[ChecklistItem] = Field(default_factory=list)


class GuideStepResponse(BaseModel):
    step_number: int
    title: str
    description: str


class GuideDocumentResponse(BaseModel):
    name: str
    description: str | None = None
    is_mandatory: bool = True


class GuideListItem(BaseModel):
    id: int
    slug: str
    title: str
    summary: str
    audience_tags: list[str] = Field(default_factory=list)
    department: str | None = None
    official_url: str | None = None
    last_verified: date | None = None
    is_sample: bool = True


class GuideDetailResponse(BaseModel):
    id: int
    slug: str
    title: str
    summary: str
    benefits: list[str] = Field(default_factory=list)
    eligibility: list[str] = Field(default_factory=list)
    rejection_reasons: list[str] = Field(default_factory=list)
    audience_tags: list[str] = Field(default_factory=list)
    department: str | None = None
    steps: list[GuideStepResponse] = Field(default_factory=list)
    documents: list[GuideDocumentResponse] = Field(default_factory=list)
    faq_ids: list[int] = Field(default_factory=list)
    related_faqs: list[FAQResponse] = Field(default_factory=list)
    official_url: str | None = None
    last_verified: date | None = None
    is_sample: bool = True


class FAQResponse(BaseModel):
    id: int
    question: str
    answer: str
    category: str
    is_sample: bool = True
