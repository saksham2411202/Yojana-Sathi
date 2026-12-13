"""Tests for scheme catalog, criteria rendering, stats, eligibility checks, and URL validation."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from fastapi.testclient import TestClient  # noqa: E402
from scripts.seed_dev import seed  # noqa: E402
from sqlalchemy import select  # noqa: E402

from app.db.session import SessionLocal  # noqa: E402
from app.main import app  # noqa: E402
from app.models.base import Scheme  # noqa: E402
from app.schemas.eligibility import RuleInput  # noqa: E402
from app.services.scheme_catalog import render_rule  # noqa: E402

client = TestClient(app)


def setup_module() -> None:
    """Ensure database has seed data."""
    seed()


def test_url_validator_gov_domains() -> None:
    """Validate that apply_url and source_url must be HTTPS and end in .gov.in, .nic.in, or .gov."""
    s = Scheme(
        name="TEST - Gov URL Scheme",
        name_local={"en": "Gov URL Scheme"},
        level="central",
        benefit_summary={"en": "Benefit"},
    )

    # Valid URLs
    s.source_url = "https://myscheme.gov.in/info"
    s.apply_url = "https://apply.service.nic.in/portal"
    assert s.source_url == "https://myscheme.gov.in/info"
    assert s.apply_url == "https://apply.service.nic.in/portal"

    s.source_url = "https://data.gov/dataset"
    assert s.source_url == "https://data.gov/dataset"

    # Rejects non-HTTPS
    with pytest.raises(ValueError, match="must use HTTPS protocol"):
        s.source_url = "http://myscheme.gov.in/info"

    # Rejects non-gov domain
    with pytest.raises(ValueError, match="domain must end in .gov.in, .nic.in or .gov"):
        s.source_url = "https://example.com/scheme"

    with pytest.raises(ValueError, match="domain must end in .gov.in, .nic.in or .gov"):
        s.apply_url = "https://gov.in.fakeportal.org/apply"

    # Allows None
    s.source_url = None
    s.apply_url = None
    assert s.source_url is None
    assert s.apply_url is None


def test_criteria_rendering_en_and_hi() -> None:
    """Test localized human-readable rule rendering."""
    labels = {
        "age": {"en": "Age", "hi": "आयु"},
        "annual_income": {"en": "Annual income", "hi": "वार्षिक आय"},
        "state": {"en": "State", "hi": "राज्य"},
        "has_bpl_card": {"en": "BPL ration card", "hi": "बीपीएल राशन कार्ड"},
        "is_student": {"en": "Student status", "hi": "विद्यार्थी स्थिति"},
    }

    # Age gte 60
    r_age = RuleInput(field="age", operator="gte", value=60)
    assert render_rule(r_age, labels, "en") == "Age must be at least 60"
    assert render_rule(r_age, labels, "hi") == "आयु कम से कम 60 होना चाहिए"

    # Income lte 250000
    r_inc = RuleInput(field="annual_income", operator="lte", value=250000)
    assert "below or equal to 250,000" in render_rule(r_inc, labels, "en")
    assert "वार्षिक आय" in render_rule(r_inc, labels, "hi")

    # In operator (State is one of)
    r_state = RuleInput(field="state", operator="in", value=["Bihar", "Uttar Pradesh"])
    assert render_rule(r_state, labels, "en") == "State is one of: Bihar, Uttar Pradesh"
    assert "इनमें से एक होना चाहिए" in render_rule(r_state, labels, "hi")

    # Boolean student
    r_stu = RuleInput(field="is_student", operator="eq", value=True)
    assert render_rule(r_stu, labels, "en") == "Must be a student"
    assert render_rule(r_stu, labels, "hi") == "विद्यार्थी होना आवश्यक है"


def test_catalog_list_and_filters() -> None:
    # 1. Basic list (ordered by is_sample ASC, name ASC)
    resp = client.get("/api/schemes?lang=en")
    assert resp.status_code == 200
    data = resp.json()
    assert data["total"] >= 3
    assert len(data["items"]) >= 3
    first_item = data["items"][0]
    # Real schemes come first, sample schemes come later
    assert first_item["is_sample"] is False
    assert "benefit_summary" in first_item

    # 2. Search query 'health'
    resp_q = client.get("/api/schemes?q=health")
    assert resp_q.status_code == 200
    q_data = resp_q.json()
    assert q_data["total"] >= 1
    assert any("Health" in item["name"] or "Ayushman" in item["name"] for item in q_data["items"])

    # 3. Filter by need
    resp_need = client.get("/api/schemes?need=education")
    assert resp_need.status_code == 200
    need_data = resp_need.json()
    assert need_data["total"] >= 1
    assert any("Scholarship" in item["name"] or "Abhyudaya" in item["name"] for item in need_data["items"])

    # 4. Filter by level
    resp_lvl = client.get("/api/schemes?level=central")
    assert resp_lvl.status_code == 200
    assert resp_lvl.json()["total"] >= 3

    # 5. Pagination
    resp_page = client.get("/api/schemes?page=1&page_size=2")
    assert resp_page.status_code == 200
    p_data = resp_page.json()
    assert len(p_data["items"]) == 2
    assert p_data["total"] >= 3
    assert p_data["total_pages"] >= 2


def test_catalog_stats() -> None:
    resp = client.get("/api/schemes/stats")
    assert resp.status_code == 200
    stats = resp.json()
    assert stats["total"] >= 3
    assert "central" in stats["by_level"]
    assert stats["by_level"]["central"] >= 3
    assert "health" in stats["by_need"]
    assert stats["by_need"]["health"] >= 1


def test_scheme_detail_extended() -> None:
    db = SessionLocal()
    try:
        scheme = db.execute(select(Scheme).where(Scheme.name.like("%Health%"))).scalar_one()
        s_id = scheme.id
    finally:
        db.close()

    resp = client.get(f"/api/schemes/{s_id}?lang=en")
    assert resp.status_code == 200
    detail = resp.json()
    assert detail["is_sample"] is True
    assert detail["apply_url"] == "https://example.gov.in/health/apply"
    assert detail["source_url"] == "https://example.gov.in/health"
    assert detail["benefit_summary"] != ""
    assert len(detail["criteria"]) >= 1
    assert len(detail["documents"]) >= 1
    doc0 = detail["documents"][0]
    assert "name" in doc0 and doc0["name"] != ""
    assert "where_to_obtain" in doc0
    assert "is_mandatory" in doc0


def test_single_scheme_check_endpoint() -> None:
    db = SessionLocal()
    try:
        scheme = db.execute(select(Scheme).where(Scheme.name.like("%Scholarship%"))).scalar_one()
        s_id = scheme.id
    finally:
        db.close()

    # 1. Matching profile -> ELIGIBLE
    res_eligible = client.post(
        f"/api/schemes/{s_id}/check",
        json={"profile": {"is_student": True, "age": 20}},
    )
    assert res_eligible.status_code == 200
    d_el = res_eligible.json()
    assert d_el["status"] == "ELIGIBLE"
    assert all(c["status"] == "met" for c in d_el["criteria"])
    assert len(d_el["missing_fields"]) == 0
    assert len(d_el["questions"]) == 0

    # 2. Mismatched profile -> NOT_ELIGIBLE
    res_ineligible = client.post(
        f"/api/schemes/{s_id}/check",
        json={"profile": {"is_student": False, "age": 20}},
    )
    assert res_ineligible.status_code == 200
    d_inel = res_ineligible.json()
    assert d_inel["status"] == "NOT_ELIGIBLE"
    assert any(c["status"] == "not_met" for c in d_inel["criteria"])

    # 3. Incomplete profile -> NEEDS_INFO with missing fields and questions
    res_info = client.post(
        f"/api/schemes/{s_id}/check",
        json={"profile": {"is_student": True}},  # age is missing
    )
    assert res_info.status_code == 200
    d_info = res_info.json()
    assert d_info["status"] == "NEEDS_INFO"
    assert "age" in d_info["missing_fields"]
    # Only question for age should be returned
    assert len(d_info["questions"]) == 1
    assert d_info["questions"][0]["profile_field"] == "age"

