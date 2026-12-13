"""Document checklist generation and deduplication service."""
from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy.orm import Session

from app.schemas.api import ChecklistItem, ChecklistResponse
from app.schemas.eligibility import EligibilityStatus
from app.services.eligibility import match_all
from app.services.session_service import (
    get_active_session,
    get_schemes_for_needs,
    localize,
    scheme_to_input,
)


def get_en_name(val: Any) -> str:
    """Extract English representation for normalization."""
    if isinstance(val, dict):
        return str(val.get("en") or "")
    return str(val or "")


def generate_checklist(db: Session, session_id: uuid.UUID, lang: str | None = None) -> ChecklistResponse:
    """Generate merged, deduplicated document checklist for a session."""
    user_session = get_active_session(db, session_id)
    active_lang = lang or user_session.language or "en"

    schemes = get_schemes_for_needs(db, user_session.selected_need_ids)
    scheme_inputs = [scheme_to_input(s) for s in schemes]
    results = match_all(user_session.answers or {}, scheme_inputs)

    # Filter to only schemes with status ELIGIBLE or NEEDS_INFO
    relevant_scheme_ids = {
        r.scheme_id
        for r in results
        if r.status in (EligibilityStatus.ELIGIBLE, EligibilityStatus.NEEDS_INFO)
    }

    relevant_schemes = [s for s in schemes if s.id in relevant_scheme_ids]

    # Dedupe by normalized English name (lowercase, trimmed)
    merged_docs: dict[str, dict[str, Any]] = {}

    for scheme in relevant_schemes:
        scheme_name = localize(scheme.name_local, active_lang) or scheme.name

        for doc in scheme.documents:
            en_name = get_en_name(doc.document_name)
            norm_key = en_name.strip().lower()

            if norm_key not in merged_docs:
                merged_docs[norm_key] = {
                    "document_name": localize(doc.document_name, active_lang),
                    "where_to_obtain": localize(doc.where_to_obtain, active_lang),
                    "is_mandatory": doc.is_mandatory,
                    "scheme_names": [scheme_name],
                }
            else:
                entry = merged_docs[norm_key]
                if doc.is_mandatory:
                    entry["is_mandatory"] = True
                if scheme_name not in entry["scheme_names"]:
                    entry["scheme_names"].append(scheme_name)
                # If where_to_obtain was empty, fill it
                if not entry["where_to_obtain"]:
                    entry["where_to_obtain"] = localize(doc.where_to_obtain, active_lang)

    items = [
        ChecklistItem(
            document_name=v["document_name"],
            where_to_obtain=v["where_to_obtain"],
            is_mandatory=v["is_mandatory"],
            scheme_names=v["scheme_names"],
        )
        for v in merged_docs.values()
    ]

    # Sort mandatory first, then by number of schemes needing it (most first)
    items.sort(key=lambda x: (not x.is_mandatory, -len(x.scheme_names), x.document_name))

    return ChecklistResponse(documents=items)

