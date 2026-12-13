"""Schemes endpoints for catalog, detail, stats, and eligibility checks."""
from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.base import Scheme, SchemeDocument
from app.schemas.api import (
    SchemeCatalogListResponse,
    SchemeCheckRequest,
    SchemeCheckResponse,
    SchemeDetailResponse,
    SchemeDocumentResponse,
    SchemeStatsResponse,
)
from app.services.insights import freshness
from app.services.scheme_catalog import (
    evaluate_single_scheme_check,
    get_scheme_stats,
    list_catalog_schemes,
    render_scheme_criteria,
)
from app.services.session_service import localize

router = APIRouter(prefix="/schemes", tags=["schemes"])


@router.get("", response_model=SchemeCatalogListResponse)
def get_catalog_schemes(
    lang: Annotated[str, Query()] = "en",
    need: Annotated[str | None, Query()] = None,
    state: Annotated[str | None, Query()] = None,
    level: Annotated[str | None, Query()] = None,
    q: Annotated[str | None, Query()] = None,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 10,
    db: Annotated[Session, Depends(get_db)] = None,  # type: ignore[assignment]
) -> SchemeCatalogListResponse:
    """Paginated, searchable scheme catalog list."""
    return list_catalog_schemes(
        db=db,
        lang=lang,
        need=need,
        state=state,
        level=level,
        q=q,
        page=page,
        page_size=page_size,
    )


@router.get("/stats", response_model=SchemeStatsResponse)
def get_catalog_stats(
    db: Annotated[Session, Depends(get_db)] = None,  # type: ignore[assignment]
) -> SchemeStatsResponse:
    """Totals of schemes grouped by level and by need."""
    return get_scheme_stats(db=db)


@router.get("/{scheme_id}", response_model=SchemeDetailResponse)
def get_scheme_detail(
    scheme_id: int,
    lang: Annotated[str, Query()] = "en",
    db: Annotated[Session, Depends(get_db)] = None,  # type: ignore[assignment]
) -> SchemeDetailResponse:
    """Retrieve details, rendered criteria, documents, and application info for a scheme."""
    scheme = db.query(Scheme).filter(Scheme.id == scheme_id).first()
    if not scheme:
        raise HTTPException(status_code=404, detail="Scheme not found")

    docs_records = (
        db.query(SchemeDocument)
        .filter(SchemeDocument.scheme_id == scheme.id)
        .all()
    )
    docs: list[SchemeDocumentResponse] = []
    for doc in docs_records:
        d_name = doc.document_name if isinstance(doc.document_name, dict) else {"en": str(doc.document_name or "")}
        d_obtain = doc.where_to_obtain if isinstance(doc.where_to_obtain, dict) else {"en": str(doc.where_to_obtain or "")}
        name_val = d_name.get(lang, d_name.get("en", ""))
        obtain_val = d_obtain.get(lang, d_obtain.get("en", ""))
        docs.append(
            SchemeDocumentResponse(
                id=doc.id,
                name=name_val,
                document_name=name_val,
                where_to_obtain=obtain_val,
                is_mandatory=bool(doc.is_mandatory),
            )
        )

    criteria = render_scheme_criteria(db, scheme, lang=lang)
    is_sample = bool(scheme.is_sample or scheme.name.startswith("SAMPLE"))

    benefit_summary_str = localize(scheme.benefit_summary, lang)
    if not benefit_summary_str and isinstance(scheme.benefit_summary, dict):
        benefit_summary_str = str(scheme.benefit_summary.get("en") or "")
    elif not benefit_summary_str and scheme.benefit_summary:
        benefit_summary_str = str(scheme.benefit_summary)

    last_verified_str = scheme.last_verified.isoformat() if scheme.last_verified else None

    raw_elig = scheme.eligibility_summary
    elig_summary: list[str] | str | None = None
    if isinstance(raw_elig, dict):
        val = raw_elig.get(lang) or raw_elig.get("en")
        if isinstance(val, list):
            elig_summary = [str(x) for x in val]
        elif val:
            elig_summary = str(val)
    elif isinstance(raw_elig, list):
        elig_summary = [str(x) for x in raw_elig]
    elif raw_elig:
        elig_summary = str(raw_elig)

    return SchemeDetailResponse(
        id=scheme.id,
        name=localize(scheme.name_local, lang) or scheme.name,
        ministry=scheme.ministry,
        level=scheme.level,
        state=scheme.state,
        benefit_summary=benefit_summary_str,
        source_url=scheme.source_url,
        apply_url=scheme.apply_url,
        eligibility_summary=elig_summary,
        documents_note=localize(scheme.documents_note, lang),
        last_verified=last_verified_str,
        freshness=freshness(scheme.last_verified),
        benefit_amount_yearly=scheme.benefit_amount_yearly,
        benefit_amount_verified=scheme.benefit_amount_verified,
        is_active=scheme.is_active,
        is_sample=is_sample,
        criteria=criteria,
        documents=docs,
    )


@router.post("/{scheme_id}/check", response_model=SchemeCheckResponse)
def check_single_scheme_eligibility(
    scheme_id: int,
    payload: SchemeCheckRequest,
    lang: Annotated[str, Query()] = "en",
    db: Annotated[Session, Depends(get_db)] = None,  # type: ignore[assignment]
) -> SchemeCheckResponse:
    """Evaluate eligibility for a single scheme against user profile or session."""
    return evaluate_single_scheme_check(
        db=db,
        scheme_id=scheme_id,
        profile=payload.profile,
        session_id=payload.session_id,
        lang=lang,
    )
