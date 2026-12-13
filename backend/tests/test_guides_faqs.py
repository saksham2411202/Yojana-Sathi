"""Tests for service guides, FAQs, and URL validation."""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.models.base import Guide

client = TestClient(app)


def test_list_guides_en_and_hi() -> None:
    res_en = client.get("/api/guides?lang=en")
    assert res_en.status_code == 200
    guides_en = res_en.json()
    assert len(guides_en) >= 6
    assert any(g["slug"] == "income-certificate" for g in guides_en)
    income_en = next(g for g in guides_en if g["slug"] == "income-certificate")
    assert "SAMPLE - Income Certificate" in income_en["title"]

    res_hi = client.get("/api/guides?lang=hi")
    assert res_hi.status_code == 200
    guides_hi = res_hi.json()
    income_hi = next(g for g in guides_hi if g["slug"] == "income-certificate")
    assert "आय प्रमाण पत्र" in income_hi["title"]


def test_guide_fallback_to_english() -> None:
    res = client.get("/api/guides/income-certificate?lang=ta")
    assert res.status_code == 200
    data = res.json()
    assert "SAMPLE - Income Certificate" in data["title"]
    assert len(data["steps"]) >= 4
    assert len(data["documents"]) >= 2


def test_guide_not_found() -> None:
    res = client.get("/api/guides/non-existent-slug-xyz")
    assert res.status_code == 404


def test_list_faqs_filter_and_search() -> None:
    res = client.get("/api/faqs?lang=en")
    assert res.status_code == 200
    faqs = res.json()
    assert len(faqs) >= 8

    # Filter by category
    res_cat = client.get("/api/faqs?category=eligibility")
    assert res_cat.status_code == 200
    cat_faqs = res_cat.json()
    assert len(cat_faqs) >= 1
    assert all(f["category"] == "eligibility" for f in cat_faqs)

    # Search keyword
    res_q = client.get("/api/faqs?q=commission")
    assert res_q.status_code == 200
    q_faqs = res_q.json()
    assert len(q_faqs) >= 1
    assert "commission" in q_faqs[0]["question"].lower() or "commission" in q_faqs[0]["answer"].lower()


def test_guide_url_validation() -> None:
    # Valid government URLs
    g = Guide(
        slug="test-valid-url",
        title={"en": "Test"},
        summary={"en": "Test"},
        steps=[],
        documents=[],
        official_url="https://services.india.gov.in",
    )
    assert g.official_url == "https://services.india.gov.in"

    g_nic = Guide(
        slug="test-nic-url",
        title={"en": "Test"},
        summary={"en": "Test"},
        steps=[],
        documents=[],
        official_url="https://edistrict.nic.in/portal",
    )
    assert g_nic.official_url == "https://edistrict.nic.in/portal"

    g_null = Guide(
        slug="test-null-url",
        title={"en": "Test"},
        summary={"en": "Test"},
        steps=[],
        documents=[],
        official_url=None,
    )
    assert g_null.official_url is None

    # Reject non-https
    with pytest.raises(ValueError, match="must use HTTPS"):
        Guide(
            slug="test-http",
            title={"en": "Test"},
            summary={"en": "Test"},
            steps=[],
            documents=[],
            official_url="http://services.gov.in",
        )

    # Reject non-gov domain
    with pytest.raises(ValueError, match="domain must end in .gov.in, .nic.in or .gov"):
        Guide(
            slug="test-non-gov",
            title={"en": "Test"},
            summary={"en": "Test"},
            steps=[],
            documents=[],
            official_url="https://example.com/portal",
        )


def test_guide_rich_detail_fields_and_fallback() -> None:
    # Test English response
    res_en = client.get("/api/guides/income-certificate?lang=en")
    assert res_en.status_code == 200
    data_en = res_en.json()
    assert "SAMPLE - Income Certificate" in data_en["title"]
    assert len(data_en["benefits"]) >= 2
    assert len(data_en["eligibility"]) >= 2
    assert len(data_en["rejection_reasons"]) >= 2
    assert len(data_en["audience_tags"]) >= 1
    assert data_en["department"] is not None
    assert len(data_en["related_faqs"]) >= 1

    # Test Hindi response
    res_hi = client.get("/api/guides/income-certificate?lang=hi")
    assert res_hi.status_code == 200
    data_hi = res_hi.json()
    assert "आय प्रमाण पत्र" in data_hi["title"]
    assert any("छात्रवृत्ति" in b for b in data_hi["benefits"])
    assert any("नागरिक" in e for e in data_hi["eligibility"])
    assert any("लेखपाल" in r for r in data_hi["rejection_reasons"])
    assert any("विद्यार्थी" in t for t in data_hi["audience_tags"])
    assert "राजस्व विभाग" in (data_hi["department"] or "")

    # Test unknown language fallback to English
    res_fallback = client.get("/api/guides/income-certificate?lang=fr")
    assert res_fallback.status_code == 200
    data_fb = res_fallback.json()
    assert "SAMPLE - Income Certificate" in data_fb["title"]
    assert any("scholarship" in b.lower() for b in data_fb["benefits"])
    assert "Department of Revenue" in (data_fb["department"] or "")

