"""API endpoints for public FAQs."""
from __future__ import annotations

from typing import Annotated, Any

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.base import FAQ
from app.schemas.api import FAQResponse

router = APIRouter(prefix="/faqs", tags=["faqs"])


def get_localized(val: Any, lang: str, default: str = "") -> str:
    if isinstance(val, dict):
        return str(val.get(lang) or val.get("en") or default)
    if isinstance(val, str):
        return val
    return default


@router.get("", response_model=list[FAQResponse])
def list_faqs(
    lang: Annotated[str, Query(description="Language code (en or hi)")] = "en",
    category: Annotated[str | None, Query(description="Filter by category slug")] = None,
    q: Annotated[str | None, Query(description="Search query string")] = None,
    db: Annotated[Session, Depends(get_db)] = None,  # type: ignore[assignment]
) -> list[FAQResponse]:
    """Retrieve FAQs filtered by optional category and search keyword."""
    stmt = select(FAQ).order_by(FAQ.id.asc())
    if category:
        stmt = stmt.where(FAQ.category == category)

    faqs = db.execute(stmt).scalars().all()
    results: list[FAQResponse] = []
    search_term = q.strip().lower() if q else None

    for item in faqs:
        question = get_localized(item.question, lang)
        answer = get_localized(item.answer, lang)

        if search_term:
            combined = f"{question} {answer}".lower()
            if search_term not in combined:
                continue

        results.append(
            FAQResponse(
                id=item.id,
                question=question,
                answer=answer,
                category=item.category,
                is_sample=item.is_sample,
            )
        )

    return results
