"""Insights service: missed benefits, near-miss analysis, and freshness rating."""
from __future__ import annotations

import uuid
from datetime import date
from typing import Any

from sqlalchemy.orm import Session

from app.models.base import Scheme
from app.schemas.api import MissedBenefitsResponse, NearMissItem, SessionInsightsResponse
from app.schemas.eligibility import EligibilityStatus, RuleInput, SchemeInput
from app.services.eligibility import evaluate_scheme, get_profile_value


def _scheme_to_input(scheme: Scheme) -> SchemeInput:
    approved_rules = [
        RuleInput(
            field=r.field,
            operator=r.operator,
            value=r.value,
            rule_group=r.rule_group,
            is_required=r.is_required,
            review_status=r.review_status,
        )
        for r in getattr(scheme, "rules", [])
        if getattr(r, "review_status", None) == "approved"
    ]
    return SchemeInput(
        id=getattr(scheme, "id", 0),
        name=getattr(scheme, "name", ""),
        rules=approved_rules,
    )


def _render_simple_rule(rule: RuleInput, lang: str = "en") -> str:
    from app.services.scheme_catalog import DEFAULT_FIELD_LABELS, render_rule
    return render_rule(rule, DEFAULT_FIELD_LABELS, lang=lang)


def freshness(last_verified: date | None) -> str:
    """Calculate data freshness: fresh (<=30 days), ok (<=90 days), stale (>90 days or None)."""
    if last_verified is None:
        return "stale"
    delta = (date.today() - last_verified).days
    if delta <= 30:
        return "fresh"
    elif delta <= 90:
        return "ok"
    else:
        return "stale"


def missed_benefits(results: list[Any], schemes_by_id: dict[int, Any] | None = None) -> dict[str, Any]:
    """Calculate missed benefits across ELIGIBLE schemes.

    Returns:
    - eligible_count: total eligible schemes
    - total_yearly_amount: sum of benefit_amount_yearly for eligible schemes where verified is True
    - excluded_count: eligible schemes excluded due to unverified or missing amount
    """
    eligible_count = 0
    total_yearly_amount = 0
    excluded_count = 0

    for item in results:
        status: Any = None
        amount: int | None = None
        verified = False
        scheme_id: int | None = None

        if isinstance(item, dict):
            status = item.get("status")
            amount = item.get("benefit_amount_yearly")
            verified = bool(item.get("benefit_amount_verified", False))
            scheme_id = item.get("scheme_id") or item.get("id")
        else:
            status = getattr(item, "status", None)
            amount = getattr(item, "benefit_amount_yearly", None)
            verified = bool(getattr(item, "benefit_amount_verified", False))
            scheme_id = getattr(item, "scheme_id", None) or getattr(item, "id", None)

        if schemes_by_id and scheme_id in schemes_by_id:
            orig = schemes_by_id[scheme_id]
            if amount is None:
                amount = getattr(orig, "benefit_amount_yearly", None)
            if not verified:
                verified = bool(getattr(orig, "benefit_amount_verified", False))

        is_eligible = (
            status == "ELIGIBLE"
            or status == EligibilityStatus.ELIGIBLE
            or (status is None and (amount is not None or verified))
        )

        if is_eligible:
            eligible_count += 1
            if verified and amount is not None and amount > 0:
                total_yearly_amount += int(amount)
            else:
                excluded_count += 1

    return {
        "eligible_count": eligible_count,
        "total_yearly_amount": total_yearly_amount,
        "excluded_count": excluded_count,
    }


def near_miss(
    profile: dict[str, Any] | Any,
    scheme: Scheme | SchemeInput | Any,
    lang: str | None = None,
) -> dict[str, Any] | None:
    """Analyze if a NOT_ELIGIBLE scheme has exactly one failed approved rule.

    If so, returns {field, rule_text, gap} localized (en + hi).
    gap is the numeric difference for gt/gte/lt/lte rules on age, annual_income,
    land_holding_hectares, else null. For age, adds 'eligible in N years'.
    Skips schemes with more than one failed rule (or 0 failed rules).
    """
    if isinstance(scheme, SchemeInput):
        s_input = scheme
    elif hasattr(scheme, "rules") and hasattr(scheme, "id"):
        s_input = _scheme_to_input(scheme)
    else:
        return None

    eval_result = evaluate_scheme(profile, s_input)
    if eval_result.status != EligibilityStatus.NOT_ELIGIBLE:
        return None

    if len(eval_result.failed_rules) != 1:
        return None

    failed_rule = eval_result.failed_rules[0]
    field = failed_rule.field
    op = failed_rule.operator.lower()
    target_val = failed_rule.value
    user_val = get_profile_value(profile, field)

    gap: int | float | None = None
    age_years: int | None = None

    NUMERIC_FIELDS = {"age", "annual_income", "land_holding_hectares"}
    NUMERIC_OPS = {"gt", "gte", "lt", "lte"}

    if (
        field in NUMERIC_FIELDS
        and op in NUMERIC_OPS
        and isinstance(user_val, int | float)
        and isinstance(target_val, int | float)
    ):
        diff = abs(user_val - target_val)
        gap = int(diff) if isinstance(diff, float) and diff.is_integer() else diff

    rule_text_en = _render_simple_rule(failed_rule, lang="en")
    rule_text_hi = _render_simple_rule(failed_rule, lang="hi")

    gap_text_en: str | None = None
    gap_text_hi: str | None = None

    if field == "age" and gap is not None:
        age_years = int(gap)
        rule_text_en = f"{rule_text_en} (eligible in {age_years} years)"
        rule_text_hi = f"{rule_text_hi} ({age_years} वर्ष में पात्र)"
        gap_text_en = f"Eligible in {age_years} years"
        gap_text_hi = f"{age_years} वर्ष में पात्र"
    elif gap is not None:
        if field == "annual_income":
            gap_text_en = f"Rs {int(gap):,} over limit"
            gap_text_hi = f"सीमा से ₹{int(gap):,} अधिक"
        elif field == "land_holding_hectares":
            gap_text_en = f"{gap} ha over limit"
            gap_text_hi = f"सीमा से {gap} हेक्टेयर अधिक"
        else:
            gap_text_en = str(gap)
            gap_text_hi = str(gap)

    # Localize or keep bilingual dict based on lang param
    if lang == "en":
        final_rule_text: str | dict[str, str] = rule_text_en
        final_gap_text: str | dict[str, str] | None = gap_text_en
    elif lang == "hi":
        final_rule_text = rule_text_hi
        final_gap_text = gap_text_hi
    else:
        final_rule_text = {"en": rule_text_en, "hi": rule_text_hi}
        final_gap_text = {"en": gap_text_en or "", "hi": gap_text_hi or ""} if gap_text_en else None

    scheme_id = getattr(scheme, "id", None)
    scheme_name = None
    if hasattr(scheme, "name_local") and isinstance(scheme.name_local, dict):
        scheme_name = scheme.name_local.get(lang or "en") or getattr(scheme, "name", None)
    else:
        scheme_name = getattr(scheme, "name", None)

    return {
        "field": field,
        "rule_text": final_rule_text,
        "gap": gap,
        "age_years": age_years,
        "gap_text": final_gap_text,
        "scheme_id": scheme_id,
        "scheme_name": scheme_name,
    }


def get_session_insights(
    db: Session,
    session_id: uuid.UUID,
    lang: str = "en",
) -> SessionInsightsResponse:
    """Compute insights for a session: missed benefits, near misses, and scheme freshness."""
    from app.services.session_service import get_active_session, get_schemes_for_needs

    user_session = get_active_session(db, session_id)
    schemes = get_schemes_for_needs(db, user_session.selected_need_ids)
    scheme_inputs = [_scheme_to_input(s) for s in schemes]
    schemes_by_id = {s.id: s for s in schemes}

    # Evaluate all
    results = [evaluate_scheme(user_session.answers or {}, si) for si in scheme_inputs]

    # Missed benefits
    mb_raw = missed_benefits(results, schemes_by_id)
    mb_res = MissedBenefitsResponse(
        eligible_count=mb_raw["eligible_count"],
        total_yearly_amount=mb_raw["total_yearly_amount"],
        excluded_count=mb_raw["excluded_count"],
    )

    # Near misses (only for NOT_ELIGIBLE with 1 failed approved rule)
    near_misses_list: list[NearMissItem] = []
    for s in schemes:
        nm = near_miss(user_session.answers or {}, s, lang=lang)
        if nm is not None:
            near_misses_list.append(
                NearMissItem(
                    field=nm["field"],
                    rule_text=nm["rule_text"],
                    gap=nm["gap"],
                    age_years=nm["age_years"],
                    gap_text=nm["gap_text"],
                    scheme_id=nm["scheme_id"],
                    scheme_name=nm["scheme_name"],
                )
            )

    # Scheme freshness map
    scheme_freshness_map = {s.id: freshness(s.last_verified) for s in schemes}

    return SessionInsightsResponse(
        missed_benefits=mb_res,
        near_misses=near_misses_list,
        scheme_freshness=scheme_freshness_map,
    )
