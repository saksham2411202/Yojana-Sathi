"""Session management and guided question flow service."""
from __future__ import annotations

import uuid
from collections import Counter
from datetime import UTC, datetime, timedelta
from typing import Any

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.base import Need, Question, Scheme, SchemeRule, UserSession
from app.schemas.api import (
    AnswerRequest,
    MatchesResponse,
    NextQuestionResponse,
    SchemeDocumentResponse,
    SchemeItemResponse,
    UndoAnswerResponse,
)
from app.schemas.eligibility import (
    EligibilityStatus,
    RuleInput,
    SchemeInput,
)
from app.services.eligibility import evaluate_scheme, match_all, next_best_question
from app.services.insights import freshness

MAX_QUIZ_QUESTIONS = 5
MIN_QUIZ_QUESTIONS = 4

# High-impact basics preferred when breaking ties among unresolved rule fields
HIGH_IMPACT_FIELD_PRIORITY: dict[str, int] = {
    "age": 1,
    "state": 2,
    "annual_income": 3,
    "category": 4,
    "occupation": 5,
    "gender": 6,
    "is_student": 7,
    "has_bpl_card": 8,
    "land_holding_hectares": 9,
}


def localize(data: Any, lang: str = "en") -> str:
    """Extract localized text with fallback to English."""
    if isinstance(data, dict):
        val = data.get(lang) or data.get("en") or ""
        return str(val)
    return str(data or "")


def get_active_session(db: Session, session_id: uuid.UUID) -> UserSession:
    """Retrieve session or raise 404 / 410."""
    session = db.execute(select(UserSession).where(UserSession.id == session_id)).scalar_one_or_none()
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    now = datetime.now(UTC)
    if session.expires_at and session.expires_at < now:
        raise HTTPException(status_code=410, detail="Session has expired")

    return session


def create_session(db: Session, language: str = "en") -> UserSession:
    """Create a new anonymous session with 24h TTL."""
    now = datetime.now(UTC)
    user_session = UserSession(
        id=uuid.uuid4(),
        language=language,
        selected_need_ids=[],
        answers={},
        created_at=now,
        expires_at=now + timedelta(hours=24),
    )
    db.add(user_session)
    db.commit()
    db.refresh(user_session)
    return user_session


def update_session_needs(db: Session, session_id: uuid.UUID, need_ids: list[int]) -> UserSession:
    """Save selected needs into session."""
    user_session = get_active_session(db, session_id)
    user_session.selected_need_ids = need_ids
    db.commit()
    db.refresh(user_session)
    return user_session


def get_schemes_for_needs(db: Session, need_ids: list[int]) -> list[Scheme]:
    """Retrieve active schemes that have at least one approved rule.

    If need_ids is empty (general quiz mode), return all active schemes with approved rules.
    """
    approved_exists = (
        select(SchemeRule.id)
        .where(SchemeRule.scheme_id == Scheme.id, SchemeRule.review_status == "approved")
        .exists()
    )
    stmt = select(Scheme).where(Scheme.is_active.is_(True), approved_exists)
    if need_ids:
        stmt = stmt.join(Scheme.needs).where(Need.id.in_(need_ids)).distinct()
    else:
        stmt = stmt.order_by(Scheme.id.asc())

    schemes = db.execute(stmt).scalars().all()
    return list(schemes)


def scheme_to_input(scheme: Scheme) -> SchemeInput:
    """Convert DB Scheme to SchemeInput with only approved rules."""
    rules = [
        RuleInput(
            field=r.field,
            operator=r.operator,
            value=r.value,
            rule_group=r.rule_group,
            is_required=r.is_required,
            review_status=r.review_status,
        )
        for r in scheme.rules
        if r.review_status == "approved"
    ]
    return SchemeInput(id=scheme.id, name=scheme.name, rules=rules)


def _select_quiz_field(
    answers: dict[str, Any],
    scheme_inputs: list[SchemeInput],
    answered_fields: set[str],
    available_question_fields: set[str],
    is_quiz_mode: bool,
) -> str | None:
    """Choose next question using next_best_question(), with basic-field tie-breaking and 4-5 cap."""
    if is_quiz_mode and len(answered_fields) >= MAX_QUIZ_QUESTIONS:
        return None

    # Use existing next_best_question() to verify if any NEEDS_INFO scheme still needs input
    nbq_field = next_best_question(answers, scheme_inputs, answered_fields=answered_fields)

    if nbq_field is not None:
        if not is_quiz_mode:
            return nbq_field

        # Rank NEEDS_INFO missing fields by impact count, preferring high-impact basics on ties
        field_counts: Counter[str] = Counter()
        for s in scheme_inputs:
            res = evaluate_scheme(answers, s)
            if res.status == EligibilityStatus.NEEDS_INFO:
                for f in res.missing_fields:
                    if f not in answered_fields and f in available_question_fields:
                        field_counts[f] += 1

        if field_counts:
            best, _ = sorted(
                field_counts.items(),
                key=lambda item: (-item[1], HIGH_IMPACT_FIELD_PRIORITY.get(item[0], 99), item[0]),
            )[0]
            return best
        return nbq_field

    # Every scheme is already resolved to ELIGIBLE or NOT_ELIGIBLE.
    # In quiz mode, stop early once MIN_QUIZ_QUESTIONS (4) have been asked.
    if not is_quiz_mode or len(answered_fields) >= MIN_QUIZ_QUESTIONS:
        return None

    # Fewer than 4 questions asked: pick next unanswered field used by approved rules (if any)
    approved_rule_fields = {
        r.field for s in scheme_inputs for r in s.rules if r.field in available_question_fields
    }
    remaining = [f for f in approved_rule_fields if f not in answered_fields]
    if not remaining:
        return None
    remaining.sort(key=lambda f: (HIGH_IMPACT_FIELD_PRIORITY.get(f, 99), f))
    return remaining[0]


def get_next_question(db: Session, session_id: uuid.UUID, lang: str | None = None) -> NextQuestionResponse:
    """Identify the next best question for the user's session."""
    user_session = get_active_session(db, session_id)
    active_lang = lang or user_session.language or "en"

    schemes = get_schemes_for_needs(db, user_session.selected_need_ids)
    scheme_inputs = [scheme_to_input(s) for s in schemes]

    all_questions = db.execute(select(Question)).scalars().all()
    questions_by_field = {q.profile_field: q for q in all_questions}

    answered_fields = set(user_session.answers.keys()) if user_session.answers else set()
    is_quiz_mode = not user_session.selected_need_ids

    best_field = _select_quiz_field(
        answers=user_session.answers or {},
        scheme_inputs=scheme_inputs,
        answered_fields=answered_fields,
        available_question_fields=set(questions_by_field.keys()),
        is_quiz_mode=is_quiz_mode,
    )

    if not best_field:
        return NextQuestionResponse(done=True)

    question = questions_by_field.get(best_field)
    if not question:
        return NextQuestionResponse(done=True)

    q_num = len(answered_fields) + 1
    return NextQuestionResponse(
        done=False,
        profile_field=question.profile_field,
        input_type=question.input_type,
        options=question.options,
        label=localize(question.label, active_lang),
        help_text=localize(question.help_text, active_lang) if question.help_text else None,
        version=question.version,
        question_number=q_num,
        total_questions=MAX_QUIZ_QUESTIONS if is_quiz_mode else None,
    )


def validate_answer_value(question: Question, value: Any) -> None:
    """Validate submitted value against question type and rules."""
    itype = question.input_type

    if itype == "yes_no":
        if not isinstance(value, bool):
            raise HTTPException(status_code=422, detail="Value must be a boolean for yes_no input.")
    elif itype == "number":
        if not isinstance(value, int | float) or isinstance(value, bool):
            raise HTTPException(status_code=422, detail="Value must be numeric.")
        if question.validation and isinstance(question.validation, dict):
            min_val = question.validation.get("min")
            max_val = question.validation.get("max")
            if min_val is not None and value < min_val:
                raise HTTPException(status_code=422, detail=f"Value must be >= {min_val}")
            if max_val is not None and value > max_val:
                raise HTTPException(status_code=422, detail=f"Value must be <= {max_val}")
    elif itype == "single_choice" and question.options and isinstance(question.options, list) and value not in question.options:
        raise HTTPException(status_code=422, detail=f"Value must be one of {question.options}")
    elif itype == "state_picker" and (not isinstance(value, str) or not value.strip()):
        raise HTTPException(status_code=422, detail="Value must be a non-empty state name.")


def submit_answer(db: Session, session_id: uuid.UUID, answer: AnswerRequest) -> UserSession:
    """Validate and record an answer."""
    user_session = get_active_session(db, session_id)
    question = db.execute(select(Question).where(Question.profile_field == answer.profile_field)).scalar_one_or_none()
    if not question:
        raise HTTPException(status_code=404, detail=f"Question for field '{answer.profile_field}' not found.")

    if answer.unknown:
        stored_val: Any = "unknown"
    else:
        validate_answer_value(question, answer.value)
        stored_val = answer.value

    current_answers = dict(user_session.answers or {})
    current_answers[answer.profile_field] = stored_val
    user_session.answers = current_answers

    db.commit()
    db.refresh(user_session)
    return user_session


def undo_last_answer(db: Session, session_id: uuid.UUID) -> UndoAnswerResponse:
    """Remove the most recently added answer."""
    user_session = get_active_session(db, session_id)
    current_answers = dict(user_session.answers or {})

    if not current_answers:
        return UndoAnswerResponse(removed_field=None, remaining_answers={})

    removed_key = list(current_answers.keys())[-1]
    del current_answers[removed_key]
    user_session.answers = current_answers

    db.commit()
    db.refresh(user_session)
    return UndoAnswerResponse(removed_field=removed_key, remaining_answers=current_answers)


def _format_user_answer(field: str, val: Any, lang: str) -> str:
    """Format an answered profile value concisely for 'Why you match' lines."""
    if isinstance(val, bool):
        if lang == "hi":
            return "हाँ" if val else "नहीं"
        return "Yes" if val else "No"
    if isinstance(val, int | float):
        if field == "annual_income":
            return f"₹{int(val):,}"
        if field == "age":
            return f"{int(val)} yrs" if lang != "hi" else f"{int(val)} वर्ष"
        if field == "land_holding_hectares":
            return f"{val:g} ha" if lang != "hi" else f"{val:g} हेक्टेयर"
        return f"{val:g}"
    return str(val).replace("_", " ").title()


def get_session_matches(db: Session, session_id: uuid.UUID, lang: str | None = None) -> MatchesResponse:
    """Evaluate matched schemes (with approved rules only) and attach reasons, missing fields, and documents."""
    from app.services.scheme_catalog import DEFAULT_FIELD_LABELS, render_rule

    user_session = get_active_session(db, session_id)
    active_lang = lang or user_session.language or "en"
    answers = user_session.answers or {}

    schemes = get_schemes_for_needs(db, user_session.selected_need_ids)
    scheme_inputs = [scheme_to_input(s) for s in schemes]
    results = match_all(answers, scheme_inputs)

    schemes_by_id = {s.id: s for s in schemes}
    field_labels = DEFAULT_FIELD_LABELS

    eligible_pairs: list[tuple[Scheme, SchemeItemResponse]] = []
    needs_info_list: list[SchemeItemResponse] = []
    not_eligible_list: list[SchemeItemResponse] = []

    for r in results:
        if r.no_rules:
            continue
        orig = schemes_by_id.get(r.scheme_id)  # type: ignore[arg-type]
        if not orig:
            continue

        matched_reasons: list[str] = []
        for rule in r.passed_rules:
            lbl_map = field_labels.get(rule.field, {})
            field_lbl = lbl_map.get(active_lang) or lbl_map.get("en") or rule.field.replace("_", " ").title()
            ans_val = answers.get(rule.field)
            if ans_val is not None:
                matched_reasons.append(f"{field_lbl}: {_format_user_answer(rule.field, ans_val, active_lang)}")
            else:
                matched_reasons.append(render_rule(rule, field_labels, lang=active_lang))

        missing_labels: list[str] = []
        for mf in r.missing_fields:
            lbl_map = field_labels.get(mf, {})
            mf_lbl = lbl_map.get(active_lang) or lbl_map.get("en") or mf.replace("_", " ").title()
            missing_labels.append(mf_lbl.lower() if active_lang == "en" else mf_lbl)

        failed_reasons = [render_rule(rule, field_labels, lang=active_lang) for rule in r.failed_rules]

        docs = [
            SchemeDocumentResponse(
                id=doc.id,
                name=localize(doc.document_name, active_lang),
                document_name=localize(doc.document_name, active_lang),
                where_to_obtain=localize(doc.where_to_obtain, active_lang),
                is_mandatory=doc.is_mandatory,
            )
            for doc in (orig.documents or [])
        ]

        localized_name = localize(orig.name_local, active_lang) or orig.name
        item = SchemeItemResponse(
            id=orig.id,
            name=localized_name,
            benefit_summary=localize(orig.benefit_summary, active_lang),
            source_url=orig.source_url,
            apply_url=orig.apply_url,
            last_verified=orig.last_verified,
            freshness=freshness(orig.last_verified),
            benefit_amount_yearly=orig.benefit_amount_yearly,
            benefit_amount_verified=orig.benefit_amount_verified,
            matched_reasons=matched_reasons,
            missing_fields=missing_labels,
            failed_reasons=failed_reasons,
            documents=docs,
        )
        if r.status == EligibilityStatus.ELIGIBLE:
            eligible_pairs.append((orig, item))
        elif r.status == EligibilityStatus.NEEDS_INFO:
            needs_info_list.append(item)
        else:
            not_eligible_list.append(item)

    # Sort Exact fit: verified yearly benefit amount (descending) when available, else alphabetically by name
    eligible_pairs.sort(
        key=lambda pair: (
            0 if (pair[0].benefit_amount_verified and pair[0].benefit_amount_yearly) else 1,
            -(pair[0].benefit_amount_yearly or 0)
            if (pair[0].benefit_amount_verified and pair[0].benefit_amount_yearly)
            else 0,
            pair[1].name.lower(),
        )
    )

    return MatchesResponse(
        eligible=[item for _, item in eligible_pairs],
        needs_info=needs_info_list,
        not_eligible=not_eligible_list,
    )
