"""Scheme catalog, localized criteria rendering, search/filtering, and per-scheme evaluation."""
from __future__ import annotations

import math
import uuid
from typing import Any

from fastapi import HTTPException
from sqlalchemy import cast, func, or_, select
from sqlalchemy.orm import Session
from sqlalchemy.sql.sqltypes import String

from app.models.base import Need, Question, Scheme, SchemeRule, UserSession
from app.schemas.api import (
    CriterionCheckResult,
    NextQuestionResponse,
    SchemeCatalogItem,
    SchemeCatalogListResponse,
    SchemeCheckResponse,
    SchemeStatsResponse,
)
from app.schemas.eligibility import RuleInput, TriState
from app.services.eligibility import evaluate_rule, match_all
from app.services.insights import freshness
from app.services.session_service import localize, scheme_to_input

DEFAULT_FIELD_LABELS: dict[str, dict[str, str]] = {
    "age": {"en": "Age", "hi": "आयु"},
    "annual_income": {"en": "Annual income", "hi": "वार्षिक आय"},
    "state": {"en": "State", "hi": "राज्य"},
    "category": {"en": "Social category", "hi": "सामाजिक श्रेणी"},
    "occupation": {"en": "Occupation", "hi": "व्यवसाय"},
    "has_bpl_card": {"en": "BPL ration card", "hi": "बीपीएल राशन कार्ड"},
    "is_student": {"en": "Student status", "hi": "विद्यार्थी स्थिति"},
    "land_holding_hectares": {"en": "Land holding (hectares)", "hi": "कृषि भूमि (हेक्टेयर)"},
}


def get_field_labels(db: Session) -> dict[str, dict[str, str]]:
    """Retrieve field-to-label mapping from questions table with fallback."""
    labels: dict[str, dict[str, str]] = dict(DEFAULT_FIELD_LABELS)
    questions = db.execute(select(Question)).scalars().all()
    for q in questions:
        if isinstance(q.label, dict):
            en_lbl = q.label.get("en") or q.profile_field.replace("_", " ").title()
            hi_lbl = q.label.get("hi") or en_lbl
            labels[q.profile_field] = {"en": en_lbl, "hi": hi_lbl}
        elif q.label:
            txt = str(q.label)
            labels[q.profile_field] = {"en": txt, "hi": txt}
    return labels


def format_number(val: Any) -> str:
    """Format integers with commas or float cleanly."""
    if isinstance(val, int):
        return f"{val:,}"
    if isinstance(val, float):
        return f"{val:g}"
    return str(val)


def render_rule(rule: SchemeRule | RuleInput, field_labels: dict[str, dict[str, str]], lang: str = "en") -> str:
    """Render an approved rule as human-readable localized text."""
    lbl_map = field_labels.get(rule.field, {})
    label = lbl_map.get(lang) or lbl_map.get("en") or rule.field.replace("_", " ").title()
    op = rule.operator
    val = rule.value

    # Boolean rules
    if isinstance(val, bool):
        is_true = (val is True and op == "eq") or (val is False and op == "neq")
        if rule.field == "has_bpl_card":
            if lang == "hi":
                return "बीपीएल राशन कार्ड होना आवश्यक है" if is_true else "बीपीएल राशन कार्ड नहीं होना चाहिए"
            return "Must have BPL ration card" if is_true else "Must not have BPL ration card"
        if rule.field == "is_student":
            if lang == "hi":
                return "विद्यार्थी होना आवश्यक है" if is_true else "विद्यार्थी नहीं होना चाहिए"
            return "Must be a student" if is_true else "Must not be a student"
        if lang == "hi":
            return f"{label} होना आवश्यक है" if is_true else f"{label} नहीं होना चाहिए"
        return f"Must have {label}" if is_true else f"Must not have {label}"

    # Comparison / Numeric rules
    if op == "gte":
        num_str = format_number(val)
        if lang == "hi":
            return f"{label} कम से कम {num_str} होना चाहिए"
        return f"{label} must be at least {num_str}"
    if op == "gt":
        num_str = format_number(val)
        if lang == "hi":
            return f"{label} {num_str} से अधिक होना चाहिए"
        return f"{label} must be greater than {num_str}"
    if op == "lte":
        num_str = format_number(val)
        if rule.field == "annual_income":
            if lang == "hi":
                return f"वार्षिक आय {num_str} से कम या बराबर होनी चाहिए"
            return f"Annual income below or equal to {num_str}"
        if lang == "hi":
            return f"{label} अधिकतम {num_str} होना चाहिए"
        return f"{label} must be at most {num_str}"
    if op == "lt":
        num_str = format_number(val)
        if lang == "hi":
            return f"{label} {num_str} से कम होना चाहिए"
        return f"{label} must be less than {num_str}"
    if op == "eq":
        val_str = str(val)
        if lang == "hi":
            return f"{label} {val_str} होना चाहिए"
        return f"{label} must be {val_str}"
    if op == "neq":
        val_str = str(val)
        if lang == "hi":
            return f"{label} {val_str} नहीं होना चाहिए"
        return f"{label} must not be {val_str}"
    if op == "in":
        items = val if isinstance(val, list) else [val]
        items_str = ", ".join(str(i) for i in items)
        if lang == "hi":
            return f"{label} इनमें से एक होना चाहिए: {items_str}"
        return f"{label} is one of: {items_str}"
    if op == "not_in":
        items = val if isinstance(val, list) else [val]
        items_str = ", ".join(str(i) for i in items)
        if lang == "hi":
            return f"{label} इनमें नहीं होना चाहिए: {items_str}"
        return f"{label} must not be in: {items_str}"

    return f"{label} {op} {val}"


def render_scheme_criteria(db: Session, scheme: Scheme, lang: str = "en") -> list[str]:
    """Render list of human-readable criteria for approved rules of a scheme."""
    field_labels = get_field_labels(db)
    criteria: list[str] = []
    for r in scheme.rules:
        if r.review_status == "approved":
            criteria.append(render_rule(r, field_labels, lang=lang))
    return criteria


def list_catalog_schemes(
    db: Session,
    lang: str = "en",
    need: str | None = None,
    state: str | None = None,
    level: str | None = None,
    q: str | None = None,
    page: int = 1,
    page_size: int = 10,
) -> SchemeCatalogListResponse:
    """Paginated, filtered list of schemes for catalog."""
    query = select(Scheme).where(Scheme.is_active.is_(True))

    if need:
        # Match need by slug or id
        if need.isdigit():
            query = query.where(Scheme.needs.any(Need.id == int(need)))
        else:
            query = query.where(Scheme.needs.any(Need.slug == need.lower()))

    if state:
        query = query.where(func.lower(Scheme.state) == state.strip().lower())

    if level:
        query = query.where(func.lower(Scheme.level) == level.strip().lower())

    if q and q.strip():
        term = f"%{q.strip()}%"
        query = query.where(
            or_(
                Scheme.name.ilike(term),
                cast(Scheme.name_local, String).ilike(term),
                cast(Scheme.benefit_summary, String).ilike(term),
            )
        )

    # Count total
    count_query = select(func.count()).select_from(query.subquery())
    total = db.execute(count_query).scalar_one()

    # Pagination with is_sample ASC (real first), then name ASC
    limit = max(1, page_size)
    offset = max(0, (page - 1) * limit)
    schemes = (
        db.execute(
            query.order_by(Scheme.is_sample.asc(), Scheme.name.asc())
            .offset(offset)
            .limit(limit)
        )
        .scalars()
        .all()
    )

    items: list[SchemeCatalogItem] = []
    for s in schemes:
        name = localize(s.name_local, lang) or s.name
        is_sample = s.name.startswith("SAMPLE")
        need_slugs = [n.slug for n in s.needs]
        items.append(
            SchemeCatalogItem(
                id=s.id,
                name=name,
                benefit_summary=localize(s.benefit_summary, lang),
                level=s.level,
                state=s.state,
                needs=need_slugs,
                is_sample=is_sample,
                source_url=s.source_url,
                apply_url=s.apply_url,
                last_verified=s.last_verified,
                freshness=freshness(s.last_verified),
                benefit_amount_yearly=s.benefit_amount_yearly,
                benefit_amount_verified=s.benefit_amount_verified,
            )
        )

    total_pages = math.ceil(total / limit) if total > 0 else 1
    return SchemeCatalogListResponse(
        items=items,
        total=total,
        page=page,
        page_size=limit,
        total_pages=total_pages,
    )


def get_scheme_stats(db: Session) -> SchemeStatsResponse:
    """Aggregate statistics for active schemes by level and need."""
    schemes = db.execute(select(Scheme).where(Scheme.is_active.is_(True))).scalars().all()
    total = len(schemes)

    by_level: dict[str, int] = {"central": 0, "state": 0}
    by_need: dict[str, int] = {}

    # Initialize all needs with 0
    all_needs = db.execute(select(Need)).scalars().all()
    for n in all_needs:
        by_need[n.slug] = 0

    for s in schemes:
        lvl = (s.level or "central").lower()
        by_level[lvl] = by_level.get(lvl, 0) + 1
        for n in s.needs:
            by_need[n.slug] = by_need.get(n.slug, 0) + 1

    return SchemeStatsResponse(total=total, by_level=by_level, by_need=by_need)


def evaluate_single_scheme_check(
    db: Session,
    scheme_id: int,
    profile: dict[str, Any],
    session_id: uuid.UUID | None = None,
    lang: str = "en",
) -> SchemeCheckResponse:
    """Stateless per-scheme evaluation with criteria breakdown and missing questions."""
    scheme = db.execute(select(Scheme).where(Scheme.id == scheme_id)).scalar_one_or_none()
    if not scheme:
        raise HTTPException(status_code=404, detail="Scheme not found")

    user_answers: dict[str, Any] = {}
    if session_id:
        active_session = db.execute(select(UserSession).where(UserSession.id == session_id)).scalar_one_or_none()
        if active_session and active_session.answers:
            user_answers.update(active_session.answers)
    user_answers.update(profile)

    scheme_input = scheme_to_input(scheme)
    results = match_all(user_answers, [scheme_input])
    res = results[0]

    field_labels = get_field_labels(db)
    criteria_results: list[CriterionCheckResult] = []

    for r in scheme.rules:
        if r.review_status != "approved":
            continue
        rule_input = RuleInput(
            field=r.field,
            operator=r.operator,
            value=r.value,
            rule_group=r.rule_group,
            is_required=r.is_required,
            review_status=r.review_status,
        )
        st = evaluate_rule(rule_input, user_answers.get(r.field))
        status_str = "met" if st == TriState.TRUE else ("not_met" if st == TriState.FALSE else "unknown")
        text = render_rule(r, field_labels, lang=lang)
        criteria_results.append(CriterionCheckResult(field=r.field, rendered_text=text, status=status_str))

    # Fetch questions for missing fields only
    missing_fields = res.missing_fields
    questions_list: list[NextQuestionResponse] = []
    if missing_fields:
        qs = (
            db.execute(select(Question).where(Question.profile_field.in_(missing_fields)))
            .scalars()
            .all()
        )
        for q in qs:
            questions_list.append(
                NextQuestionResponse(
                    done=False,
                    profile_field=q.profile_field,
                    input_type=q.input_type,
                    options=q.options,
                    label=localize(q.label, lang),
                    help_text=localize(q.help_text, lang),
                    version=q.version,
                )
            )

    return SchemeCheckResponse(
        scheme_id=scheme.id,
        status=res.status.value,
        criteria=criteria_results,
        missing_fields=missing_fields,
        questions=questions_list,
    )
