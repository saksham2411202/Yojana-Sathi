"""API endpoints for public service guides."""
from __future__ import annotations

from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.base import FAQ, Guide
from app.schemas.api import (
    FAQResponse,
    GuideDetailResponse,
    GuideDocumentResponse,
    GuideListItem,
    GuideStepResponse,
)

router = APIRouter(prefix="/guides", tags=["guides"])


def get_localized(val: Any, lang: str, default: str = "") -> str:
    if isinstance(val, dict):
        return str(val.get(lang) or val.get("en") or default)
    if isinstance(val, str):
        return val
    return default


def get_localized_list(val: Any, lang: str) -> list[str]:
    if not isinstance(val, list):
        return []
    res: list[str] = []
    for item in val:
        if isinstance(item, dict):
            text = str(item.get(lang) or item.get("en") or "")
            if text:
                res.append(text)
        elif isinstance(item, str):
            res.append(item)
    return res


@router.get("", response_model=list[GuideListItem])
def list_guides(
    lang: Annotated[str, Query(description="Language code (en or hi)")] = "en",
    db: Annotated[Session, Depends(get_db)] = None,  # type: ignore[assignment]
) -> list[GuideListItem]:
    """Retrieve all available service guides."""
    guides = db.execute(select(Guide).order_by(Guide.id.asc())).scalars().all()
    results: list[GuideListItem] = []
    for g in guides:
        results.append(
            GuideListItem(
                id=g.id,
                slug=g.slug,
                title=get_localized(g.title, lang),
                summary=get_localized(g.summary, lang),
                audience_tags=get_localized_list(g.audience_tags, lang),
                department=get_localized(g.department, lang) if g.department else None,
                official_url=g.official_url,
                last_verified=g.last_verified,
                is_sample=g.is_sample,
            )
        )
    return results


@router.get("/{slug}", response_model=GuideDetailResponse)
def get_guide_by_slug(
    slug: str,
    lang: Annotated[str, Query(description="Language code (en or hi)")] = "en",
    db: Annotated[Session, Depends(get_db)] = None,  # type: ignore[assignment]
) -> GuideDetailResponse:
    """Retrieve details, steps, and required documents for a service guide by slug."""
    guide = db.execute(select(Guide).where(Guide.slug == slug)).scalar_one_or_none()
    if not guide:
        raise HTTPException(status_code=404, detail="Guide not found")

    steps: list[GuideStepResponse] = []
    raw_steps = guide.steps if isinstance(guide.steps, list) else []
    for i, st in enumerate(raw_steps):
        if isinstance(st, dict):
            step_num = st.get("step_number", i + 1)
            title = get_localized(st.get("title"), lang, default=f"Step {step_num}")
            desc = get_localized(st.get("description"), lang, default="")
            steps.append(GuideStepResponse(step_number=step_num, title=title, description=desc))

    docs: list[GuideDocumentResponse] = []
    raw_docs = guide.documents if isinstance(guide.documents, list) else []
    for d in raw_docs:
        if isinstance(d, dict):
            name = get_localized(d.get("name"), lang, default="Document")
            desc_val = d.get("description")
            doc_desc: str | None = get_localized(desc_val, lang, default="") if desc_val else None
            is_mand = bool(d.get("is_mandatory", True))
            docs.append(GuideDocumentResponse(name=name, description=doc_desc, is_mandatory=is_mand))

    faq_ids = guide.faq_ids if isinstance(guide.faq_ids, list) else []
    related_faqs: list[FAQResponse] = []
    if faq_ids:
        faqs = db.execute(select(FAQ).where(FAQ.id.in_(faq_ids)).order_by(FAQ.id.asc())).scalars().all()
        for f in faqs:
            related_faqs.append(
                FAQResponse(
                    id=f.id,
                    question=get_localized(f.question, lang),
                    answer=get_localized(f.answer, lang),
                    category=f.category,
                    is_sample=f.is_sample,
                )
            )

    return GuideDetailResponse(
        id=guide.id,
        slug=guide.slug,
        title=get_localized(guide.title, lang),
        summary=get_localized(guide.summary, lang),
        benefits=get_localized_list(guide.benefits, lang),
        eligibility=get_localized_list(guide.eligibility, lang),
        rejection_reasons=get_localized_list(guide.rejection_reasons, lang),
        audience_tags=get_localized_list(guide.audience_tags, lang),
        department=get_localized(guide.department, lang) if guide.department else None,
        steps=steps,
        documents=docs,
        faq_ids=faq_ids,
        related_faqs=related_faqs,
        official_url=guide.official_url,
        last_verified=guide.last_verified,
        is_sample=guide.is_sample,
    )
