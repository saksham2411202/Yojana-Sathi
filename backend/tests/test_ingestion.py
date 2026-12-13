"""Unit and integration tests for Phase 6 data ingestion and rule extraction.

Tests:
1. Invented quote rejected
2. Whitespace / line-break / hyphenation variants accepted
3. Invalid field and operator rejected
4. Unmapped conditions preserved
5. Cache prevents repeat LLM calls
6. Rerun of ingest and extract does not duplicate
7. Missing PDF skipped with warning
8. Non-.gov.in/.nic.in URL stored as NULL with warning
"""
from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path

import pytest

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from scripts.extract_rules import extract_for_scheme, normalize_quote_text  # noqa: E402
from scripts.ingest import split_text_into_sections, validate_gov_url  # noqa: E402
from sqlalchemy import delete, select  # noqa: E402

from app.db.session import SessionLocal  # noqa: E402
from app.models.base import Scheme, SchemeRule  # noqa: E402
from app.offline_providers.llm import DiskCache, MockLLMProvider  # noqa: E402


@pytest.fixture
def db_session():
    session = SessionLocal()
    try:
        yield session
    finally:
        test_schemes = session.execute(
            select(Scheme).where(Scheme.need_slug.like("test-scheme-%"))
        ).scalars().all()
        for ts in test_schemes:
            session.delete(ts)
        session.commit()
        session.close()


def test_validate_gov_url_rules():
    # Valid gov URLs
    clean, warn = validate_gov_url("https://pmkisan.gov.in/")
    assert clean == "https://pmkisan.gov.in/"
    assert warn is None

    clean2, warn2 = validate_gov_url("https://pmayg.nic.in/netiay/home.aspx")
    assert clean2 == "https://pmayg.nic.in/netiay/home.aspx"
    assert warn2 is None

    # Non-https
    clean_http, warn_http = validate_gov_url("http://pmkisan.gov.in/")
    assert clean_http is None
    assert "HTTPS" in warn_http

    # Non-gov domain
    clean_nsdl, warn_nsdl = validate_gov_url("https://npscra.nsdl.co.in/")
    assert clean_nsdl is None
    assert "does not end in .gov.in or .nic.in" in warn_nsdl

    clean_com, warn_com = validate_gov_url("https://example.com/apply")
    assert clean_com is None
    assert "does not end in .gov.in or .nic.in" in warn_com


def test_quote_normalization():
    # NFKC & whitespace collapse
    text1 = "Eligibility:   Applicant  must be \n  18 years old. "
    assert normalize_quote_text(text1) == "Eligibility: Applicant must be 18 years old."

    # Hyphenation across line break
    text2 = "Must be perma-\nnently residing in UP."
    assert normalize_quote_text(text2) == "Must be permanently residing in UP."


def test_invented_quote_rejected(db_session):
    scheme_slug = "test-scheme-invented-quote"
    # Ensure scheme exists in DB
    existing = db_session.execute(select(Scheme).where(Scheme.need_slug == scheme_slug)).scalar_one_or_none()
    if not existing:
        existing = Scheme(
            name="Test Scheme Invented Quote",
            need_slug=scheme_slug,
            level="state",
            is_sample=False,
        )
        db_session.add(existing)
        db_session.commit()

    with tempfile.TemporaryDirectory() as tmpdir:
        json_file = Path(tmpdir) / "test.json"
        pdata = {
            "need_slug": scheme_slug,
            "pages": [{"page": 1, "text": "The applicant must be a resident of Uttar Pradesh."}],
            "sections": {
                "eligibility": {"pages": [1], "text": "The applicant must be a resident of Uttar Pradesh."},
                "documents": {"pages": [], "text": ""},
                "benefits": {"pages": [], "text": ""},
            },
        }
        with open(json_file, "w", encoding="utf-8") as f:
            json.dump(pdata, f)

        mock_llm = MockLLMProvider(
            mock_response={
                "rules": [
                    {
                        "field": "age",
                        "operator": "gte",
                        "value": 18,
                        "source_quote": "This quote is completely invented and absent from the text",
                    }
                ],
                "documents": [],
                "unmapped_conditions": [],
            }
        )

        res = extract_for_scheme(json_file, db_session, llm=mock_llm)
        assert res["rules_added"] == 0
        assert res["rules_rejected"] == 1


def test_whitespace_linebreak_variants_accepted(db_session):
    scheme_slug = "test-scheme-variants"
    existing = db_session.execute(select(Scheme).where(Scheme.need_slug == scheme_slug)).scalar_one_or_none()
    if not existing:
        existing = Scheme(
            name="Test Scheme Variants",
            need_slug=scheme_slug,
            level="state",
            is_sample=False,
        )
        db_session.add(existing)
        db_session.commit()
    else:
        db_session.execute(delete(SchemeRule).where(SchemeRule.scheme_id == existing.id))
        db_session.commit()

    with tempfile.TemporaryDirectory() as tmpdir:
        json_file = Path(tmpdir) / "test.json"
        section_text = "The applicant must be\npermanently resid-\ning in the state and age gte 18."
        pdata = {
            "need_slug": scheme_slug,
            "pages": [{"page": 1, "text": section_text}],
            "sections": {
                "eligibility": {"pages": [1], "text": section_text},
                "documents": {"pages": [], "text": ""},
                "benefits": {"pages": [], "text": ""},
            },
        }
        with open(json_file, "w", encoding="utf-8") as f:
            json.dump(pdata, f)

        mock_llm = MockLLMProvider(
            mock_response={
                "rules": [
                    {
                        "field": "age",
                        "operator": "gte",
                        "value": 18,
                        "source_quote": "The applicant must be permanently residing in the state and age gte 18.",
                    }
                ],
                "documents": [],
                "unmapped_conditions": [],
            }
        )

        res = extract_for_scheme(json_file, db_session, llm=mock_llm)
        assert res["rules_added"] == 1
        assert res["rules_rejected"] == 0

        # Verify rule was stored with detected page 1
        rule = db_session.execute(
            select(SchemeRule).where(SchemeRule.scheme_id == existing.id)
        ).scalar_one_or_none()
        assert rule is not None
        assert rule.page == 1
        assert rule.review_status == "pending"


def test_invalid_field_and_operator_rejected(db_session):
    scheme_slug = "test-scheme-invalid-field-op"
    existing = db_session.execute(select(Scheme).where(Scheme.need_slug == scheme_slug)).scalar_one_or_none()
    if not existing:
        existing = Scheme(
            name="Test Scheme Invalid Field Op",
            need_slug=scheme_slug,
            level="state",
            is_sample=False,
        )
        db_session.add(existing)
        db_session.commit()

    with tempfile.TemporaryDirectory() as tmpdir:
        json_file = Path(tmpdir) / "test.json"
        section_text = "Applicant must be a farmer with red hair and 10 acres."
        pdata = {
            "need_slug": scheme_slug,
            "pages": [{"page": 1, "text": section_text}],
            "sections": {
                "eligibility": {"pages": [1], "text": section_text},
                "documents": {"pages": [], "text": ""},
                "benefits": {"pages": [], "text": ""},
            },
        }
        with open(json_file, "w", encoding="utf-8") as f:
            json.dump(pdata, f)

        mock_llm = MockLLMProvider(
            mock_response={
                "rules": [
                    {
                        "field": "invalid_nonexistent_field",
                        "operator": "eq",
                        "value": "farmer",
                        "source_quote": "Applicant must be a farmer",
                    },
                    {
                        "field": "age",
                        "operator": "unsupported_regex_op",
                        "value": 18,
                        "source_quote": "Applicant must be a farmer",
                    },
                ],
                "documents": [],
                "unmapped_conditions": [],
            }
        )

        res = extract_for_scheme(json_file, db_session, llm=mock_llm)
        assert res["rules_added"] == 0
        assert res["rules_rejected"] == 2


def test_unmapped_conditions_preserved(db_session):
    scheme_slug = "test-scheme-unmapped"
    existing = db_session.execute(select(Scheme).where(Scheme.need_slug == scheme_slug)).scalar_one_or_none()
    if not existing:
        existing = Scheme(
            name="Test Scheme Unmapped",
            need_slug=scheme_slug,
            level="state",
            is_sample=False,
        )
        db_session.add(existing)
        db_session.commit()

    with tempfile.TemporaryDirectory() as tmpdir:
        json_file = Path(tmpdir) / "test.json"
        section_text = "Must possess an active electricity connection and commercial driving license."
        pdata = {
            "need_slug": scheme_slug,
            "pages": [{"page": 1, "text": section_text}],
            "sections": {
                "eligibility": {"pages": [1], "text": section_text},
                "documents": {"pages": [], "text": ""},
                "benefits": {"pages": [], "text": ""},
            },
        }
        with open(json_file, "w", encoding="utf-8") as f:
            json.dump(pdata, f)

        unmapped_list = ["Must possess an active electricity connection", "Commercial driving license"]
        mock_llm = MockLLMProvider(
            mock_response={
                "rules": [],
                "documents": [],
                "unmapped_conditions": unmapped_list,
            }
        )

        res = extract_for_scheme(json_file, db_session, llm=mock_llm)
        assert res["unmapped"] == 2

        db_session.refresh(existing)
        assert existing.unmapped_conditions == unmapped_list


def test_cache_prevents_repeat_llm_calls():
    with tempfile.TemporaryDirectory() as tmpdir:
        cache = DiskCache(cache_dir=Path(tmpdir))
        mock_llm = MockLLMProvider(
            mock_response=json.dumps({"rules": [], "documents": [], "unmapped_conditions": []}),
            cache=cache,
        )

        prompt = "extract rules"
        section = "eligibility criteria section text"

        # First call: hits raw generator
        res1 = mock_llm.generate(prompt, section, prompt_version="v1")
        assert mock_llm.call_count == 1

        # Second call with same parameters: hits disk cache
        res2 = mock_llm.generate(prompt, section, prompt_version="v1")
        assert mock_llm.call_count == 1
        assert res1 == res2


def test_rerun_does_not_duplicate(db_session):
    scheme_slug = "test-scheme-idempotent"
    existing = db_session.execute(select(Scheme).where(Scheme.need_slug == scheme_slug)).scalar_one_or_none()
    if not existing:
        existing = Scheme(
            name="Test Scheme Idempotent",
            need_slug=scheme_slug,
            level="state",
            is_sample=False,
        )
        db_session.add(existing)
        db_session.commit()
    else:
        db_session.execute(delete(SchemeRule).where(SchemeRule.scheme_id == existing.id))
        db_session.commit()

    with tempfile.TemporaryDirectory() as tmpdir:
        json_file = Path(tmpdir) / "test.json"
        section_text = "Applicant must be age 21 or above."
        pdata = {
            "need_slug": scheme_slug,
            "pages": [{"page": 1, "text": section_text}],
            "sections": {
                "eligibility": {"pages": [1], "text": section_text},
                "documents": {"pages": [], "text": ""},
                "benefits": {"pages": [], "text": ""},
            },
        }
        with open(json_file, "w", encoding="utf-8") as f:
            json.dump(pdata, f)

        mock_llm = MockLLMProvider(
            mock_response={
                "rules": [
                    {
                        "field": "age",
                        "operator": "gte",
                        "value": 21,
                        "source_quote": "Applicant must be age 21 or above.",
                    }
                ],
                "documents": [],
                "unmapped_conditions": [],
            }
        )

        # First run: 1 rule added
        res1 = extract_for_scheme(json_file, db_session, llm=mock_llm)
        assert res1["rules_added"] == 1

        # Second run: 0 rules added (skipped duplicate)
        res2 = extract_for_scheme(json_file, db_session, llm=mock_llm)
        assert res2["rules_added"] == 0

        rules_count = len(
            db_session.execute(select(SchemeRule).where(SchemeRule.scheme_id == existing.id)).scalars().all()
        )
        assert rules_count == 1


def test_section_splitting_fallback():
    pages = [
        {"page": 1, "text": "Overview of the scheme.\nEligibility Criteria\nMust be an Indian citizen."},
        {"page": 2, "text": "Benefits\nFinancial assistance of Rs. 6000 per year.\nDocuments Required\nAadhaar."},
    ]
    sections = split_text_into_sections(pages)
    assert "Indian citizen" in sections["eligibility"]["text"]
    assert "6000" in sections["benefits"]["text"]
    assert "Aadhaar" in sections["documents"]["text"]
