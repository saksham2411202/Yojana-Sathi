"""Offline rule extraction from processed section JSON files.

Tasks:
1. Send ONLY eligibility + documents sections to offline LLM.
2. Strict JSON output: rules, documents, unmapped_conditions.
3. Strict normalization & quote verification (reject if quote not in section text).
4. Ignore LLM page; detect page containing quote from pages list.
5. Save pending rules with source_quote and page.
6. Reruns never touch approved/rejected rules and never duplicate.
7. Store benefits text verbatim on scheme row with page.
"""
from __future__ import annotations

import json
import logging
from pathlib import Path
import re
import sys
import unicodedata
from typing import Any

# Ensure backend directory is in sys.path
ROOT_DIR = Path(__file__).resolve().parent.parent
BACKEND_DIR = ROOT_DIR / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from sqlalchemy import select  # noqa: E402
from app.db.session import SessionLocal  # noqa: E402
from app.models.base import Scheme, SchemeDocument, SchemeRule  # noqa: E402
from app.offline_providers.llm import get_offline_llm  # noqa: E402
from app.schemas.profile import PROFILE_FIELDS  # noqa: E402
from app.services.eligibility import OPERATORS  # noqa: E402

logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
logger = logging.getLogger(__name__)

PROCESSED_DIR = ROOT_DIR / "data" / "processed"
ALLOWED_OPERATORS = set(OPERATORS.keys())
PROMPT_VERSION = "v1"


def normalize_quote_text(text: str) -> str:
    """Normalize text using NFKC, joining hyphenated linebreaks and collapsing whitespace."""
    if not text:
        return ""
    norm = unicodedata.normalize("NFKC", text)
    # Fix hyphenation across linebreaks (e.g. "approv-\ning" -> "approving")
    norm = re.sub(r"(\w+)-\s*\n\s*(\w+)", r"\1\2", norm)
    # Collapse all whitespace and newlines to a single space
    norm = re.sub(r"\s+", " ", norm)
    return norm.strip()


def build_system_prompt() -> str:
    fields_list = ", ".join(PROFILE_FIELDS)
    ops_list = ", ".join(sorted(ALLOWED_OPERATORS))
    return f"""You are an information extraction system for Indian government welfare schemes.
Extract deterministic eligibility rules and required documents from the provided scheme text.

Allowed profile fields:
[{fields_list}]

Allowed operators:
[{ops_list}]

CRITICAL RULES:
1. source_quote MUST be an exact verbatim quote from the text.
2. Non-expressible conditions MUST go into unmapped_conditions. Never invent or force profile fields or operators.
3. Respond ONLY with valid JSON matching this schema:
{{
  "rules": [
    {{
      "field": "age",
      "operator": "gte",
      "value": 18,
      "rule_group": 0,
      "is_required": true,
      "source_quote": "applicant must be at least 18 years of age"
    }}
  ],
  "documents": [
    {{
      "name_en": "Aadhaar Card",
      "where_to_obtain": "UIDAI",
      "is_mandatory": true
    }}
  ],
  "unmapped_conditions": [
    "Applicant must have a valid driving license"
  ]
}}
"""


def extract_for_scheme(
    json_path: Path,
    session: Any,
    llm: Any = None,
) -> dict[str, Any]:
    """Extract rules for a single processed scheme JSON file."""
    if llm is None:
        llm = get_offline_llm()

    with open(json_path, encoding="utf-8") as f:
        data = json.load(f)

    need_slug = data.get("need_slug")
    pages = data.get("pages", [])
    sections = data.get("sections", {})

    stmt = select(Scheme).where(Scheme.need_slug == need_slug)
    scheme = session.execute(stmt).scalar_one_or_none()
    if not scheme:
        logger.warning("Scheme %s not found in DB. Ingest metadata first.", need_slug)
        return {"need_slug": need_slug, "status": "scheme_not_found"}

    # 1. Store benefits text verbatim
    benefits_sec = sections.get("benefits", {})
    benefits_text = str(benefits_sec.get("text", "")).strip()
    benefits_pages = benefits_sec.get("pages", [])
    if benefits_text:
        scheme.benefits_raw = benefits_text
        scheme.benefits_page = benefits_pages[0] if benefits_pages else None

    # 2. Extract ONLY eligibility + documents sections
    elig_sec = sections.get("eligibility", {})
    docs_sec = sections.get("documents", {})
    elig_text = str(elig_sec.get("text", "")).strip()
    docs_text = str(docs_sec.get("text", "")).strip()

    section_text = f"=== ELIGIBILITY ===\n{elig_text}\n\n=== DOCUMENTS ===\n{docs_text}".strip()

    if not elig_text and not docs_text:
        session.commit()
        return {
            "need_slug": need_slug,
            "rules_added": 0,
            "rules_rejected": 0,
            "unmapped": len(scheme.unmapped_conditions or []),
            "status": "empty_sections",
        }

    prompt = build_system_prompt()
    raw_response = llm.generate(prompt, section_text, prompt_version=PROMPT_VERSION)

    # Clean JSON response
    clean_json = re.sub(r"^```(?:json)?\s*", "", raw_response.strip())
    clean_json = re.sub(r"\s*```$", "", clean_json)

    try:
        parsed = json.loads(clean_json)
    except Exception as e:
        logger.error("[%s] Failed to parse LLM JSON: %s\nResponse: %s", need_slug, e, raw_response)
        session.commit()
        return {"need_slug": need_slug, "status": "json_parse_error"}

    # 3. Process unmapped conditions
    unmapped = parsed.get("unmapped_conditions", [])
    if isinstance(unmapped, list):
        scheme.unmapped_conditions = unmapped

    # 4. Process documents
    docs_added = 0
    existing_doc_rows = session.execute(
        select(SchemeDocument).where(SchemeDocument.scheme_id == scheme.id)
    ).scalars().all()
    existing_docs = {
        d.document_name.get("en", "").lower()
        for d in existing_doc_rows
        if isinstance(d.document_name, dict)
    }
    for doc in parsed.get("documents", []):
        doc_name = str(doc.get("name_en", "")).strip()
        if doc_name and doc_name.lower() not in existing_docs:
            new_doc = SchemeDocument(
                scheme_id=scheme.id,
                document_name={"en": doc_name, "hi": doc_name},
                where_to_obtain={"en": str(doc.get("where_to_obtain", "Official Department"))},
                is_mandatory=bool(doc.get("is_mandatory", True)),
            )
            session.add(new_doc)
            existing_docs.add(doc_name.lower())
            docs_added += 1

    # 5. Process rules with strict quote & field validation
    norm_full_section = normalize_quote_text(section_text)
    rules_added = 0
    rules_rejected = 0

    existing_rule_rows = session.execute(
        select(SchemeRule).where(SchemeRule.scheme_id == scheme.id)
    ).scalars().all()
    existing_rules_keys = {
        (r.field, r.operator, json.dumps(r.value, sort_keys=True), r.rule_group)
        for r in existing_rule_rows
    }

    for rule_dict in parsed.get("rules", []):
        field = str(rule_dict.get("field", "")).strip()
        operator = str(rule_dict.get("operator", "")).strip().lower()
        value = rule_dict.get("value")
        rule_group = int(rule_dict.get("rule_group", 0))
        is_required = bool(rule_dict.get("is_required", True))
        source_quote = str(rule_dict.get("source_quote", "")).strip()

        # Reject if field not in PROFILE_FIELDS
        if field not in PROFILE_FIELDS:
            logger.warning("[%s] Rejected rule: invalid field '%s'", need_slug, field)
            rules_rejected += 1
            continue

        # Reject if operator not in ALLOWED_OPERATORS
        if operator not in ALLOWED_OPERATORS:
            logger.warning("[%s] Rejected rule: invalid operator '%s'", need_slug, operator)
            rules_rejected += 1
            continue

        # Strict quote verification against section text
        norm_quote = normalize_quote_text(source_quote)
        if not norm_quote or norm_quote not in norm_full_section:
            logger.warning("[%s] Rejected rule: quote not found in section text: '%s'", need_slug, source_quote)
            rules_rejected += 1
            continue

        # Ignore LLM's page; find actual page containing quote
        detected_page: int | None = None
        for p in pages:
            page_num = int(p.get("page", 1))
            page_norm = normalize_quote_text(str(p.get("text", "")))
            if norm_quote in page_norm:
                detected_page = page_num
                break

        if detected_page is None:
            # Check eligibility section pages as fallback
            elig_pages = elig_sec.get("pages", [])
            detected_page = int(elig_pages[0]) if elig_pages else 1

        # Check for duplicates across all statuses (never touch existing approved/rejected/pending)
        rule_key = (field, operator, json.dumps(value, sort_keys=True), rule_group)
        if rule_key in existing_rules_keys:
            continue

        # Add as pending
        new_rule = SchemeRule(
            scheme_id=scheme.id,
            field=field,
            operator=operator,
            value=value,
            rule_group=rule_group,
            is_required=is_required,
            review_status="pending",
            source_quote=source_quote,
            page=detected_page,
        )
        session.add(new_rule)
        existing_rules_keys.add(rule_key)
        rules_added += 1

    session.commit()
    return {
        "need_slug": need_slug,
        "rules_added": rules_added,
        "rules_rejected": rules_rejected,
        "docs_added": docs_added,
        "unmapped": len(scheme.unmapped_conditions or []),
    }


def run_extraction() -> None:
    session = SessionLocal()
    try:
        processed_files = list(PROCESSED_DIR.glob("*.json"))
        if not processed_files:
            logger.info("No processed JSON files found in %s.", PROCESSED_DIR)
            return

        llm = get_offline_llm()
        print(f"\nExtracting rules for {len(processed_files)} processed schemes...")

        for p_file in processed_files:
            result = extract_for_scheme(p_file, session, llm=llm)
            print(f"- {result['need_slug']}: Added {result.get('rules_added', 0)} rules, "
                  f"Rejected {result.get('rules_rejected', 0)}, "
                  f"Unmapped: {result.get('unmapped', 0)}")
        print("Extraction complete.\n")
    finally:
        session.close()


if __name__ == "__main__":
    run_extraction()
