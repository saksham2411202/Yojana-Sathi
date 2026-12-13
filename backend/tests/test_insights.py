"""Tests for differentiator features: missed benefits, near miss, freshness, and insights endpoint."""
from __future__ import annotations

from datetime import date, timedelta
from typing import Any

from fastapi.testclient import TestClient

from app.main import app
from app.schemas.eligibility import RuleInput, SchemeInput
from app.services.insights import freshness, missed_benefits, near_miss

client = TestClient(app)


def test_freshness_boundaries() -> None:
    today = date.today()

    # <= 30 days -> "fresh"
    assert freshness(today) == "fresh"
    assert freshness(today - timedelta(days=15)) == "fresh"
    assert freshness(today - timedelta(days=30)) == "fresh"

    # > 30 and <= 90 days -> "ok"
    assert freshness(today - timedelta(days=31)) == "ok"
    assert freshness(today - timedelta(days=60)) == "ok"
    assert freshness(today - timedelta(days=90)) == "ok"

    # > 90 days -> "stale"
    assert freshness(today - timedelta(days=91)) == "stale"
    assert freshness(today - timedelta(days=180)) == "stale"
    assert freshness(None) == "stale"


def test_missed_benefits_excludes_unverified() -> None:
    results: list[dict[str, Any]] = [
        # Eligible with verified amount
        {"status": "ELIGIBLE", "benefit_amount_yearly": 50000, "benefit_amount_verified": True},
        # Eligible with unverified amount (should be excluded from amount total)
        {"status": "ELIGIBLE", "benefit_amount_yearly": 25000, "benefit_amount_verified": False},
        # Eligible with null amount
        {"status": "ELIGIBLE", "benefit_amount_yearly": None, "benefit_amount_verified": False},
        # Not eligible (should be ignored entirely)
        {"status": "NOT_ELIGIBLE", "benefit_amount_yearly": 100000, "benefit_amount_verified": True},
    ]

    mb = missed_benefits(results)
    assert mb["eligible_count"] == 3
    assert mb["total_yearly_amount"] == 50000
    assert mb["excluded_count"] == 2


def test_near_miss_gap_and_age_years() -> None:
    # Scheme 1: requires age >= 60
    scheme_age = SchemeInput(
        id=101,
        name="Senior Pension",
        rules=[
            RuleInput(field="age", operator="gte", value=60, rule_group=0, review_status="approved"),
        ],
    )

    # Age 57 -> 1 failed rule, gap = 3, age_years = 3
    nm_age = near_miss({"age": 57}, scheme_age)
    assert nm_age is not None
    assert nm_age["field"] == "age"
    assert nm_age["gap"] == 3
    assert nm_age["age_years"] == 3
    # Check that "eligible in 3 years" appears in rule_text or gap_text
    rule_or_gap = str(nm_age["rule_text"]) + " " + str(nm_age.get("gap_text", ""))
    assert "eligible in 3 years" in rule_or_gap.lower()

    # Scheme 2: requires annual_income <= 200000
    scheme_income = SchemeInput(
        id=102,
        name="BPL Grant",
        rules=[
            RuleInput(field="annual_income", operator="lte", value=200000, rule_group=0, review_status="approved"),
        ],
    )

    # Income 240000 -> 1 failed rule, gap = 40000
    nm_income = near_miss({"annual_income": 240000}, scheme_income)
    assert nm_income is not None
    assert nm_income["field"] == "annual_income"
    assert nm_income["gap"] == 40000
    assert nm_income["age_years"] is None

    # Scheme 3: requires land <= 2.0
    scheme_land = SchemeInput(
        id=103,
        name="Small Farmer Aid",
        rules=[
            RuleInput(field="land_holding_hectares", operator="lte", value=2.0, rule_group=0, review_status="approved"),
        ],
    )
    nm_land = near_miss({"land_holding_hectares": 2.5}, scheme_land)
    assert nm_land is not None
    assert nm_land["gap"] == 0.5


def test_near_miss_skips_multiple_failures_and_eligible() -> None:
    # Scheme requiring both age <= 25 and is_student == True
    scheme_multi = SchemeInput(
        id=104,
        name="Student Scholarship",
        rules=[
            RuleInput(field="age", operator="lte", value=25, rule_group=0, review_status="approved"),
            RuleInput(field="is_student", operator="eq", value=True, rule_group=0, review_status="approved"),
        ],
    )

    # Both fail: age 30 and not student -> 2 failed rules -> should skip (return None)
    nm_both_fail = near_miss({"age": 30, "is_student": False}, scheme_multi)
    assert nm_both_fail is None

    # Exactly 1 fails: age 30, is_student True -> 1 failed rule -> near miss returned!
    nm_one_fail = near_miss({"age": 30, "is_student": True}, scheme_multi)
    assert nm_one_fail is not None
    assert nm_one_fail["field"] == "age"
    assert nm_one_fail["gap"] == 5

    # 0 fail (eligible) -> should return None
    nm_eligible = near_miss({"age": 22, "is_student": True}, scheme_multi)
    assert nm_eligible is None


def test_session_insights_endpoint() -> None:
    # 1. Create session
    create_res = client.post("/api/sessions", json={"language": "en"})
    assert create_res.status_code == 201
    session_id = create_res.json()["id"]

    # 2. Set needs to health
    client.put(f"/api/sessions/{session_id}/needs", json={"need_ids": [1]})

    # 3. Answer questions to qualify for Ayushman health support
    client.post(
        f"/api/sessions/{session_id}/answers",
        json={"profile_field": "has_bpl_card", "value": True},
    )
    client.post(
        f"/api/sessions/{session_id}/answers",
        json={"profile_field": "annual_income", "value": 200000},
    )

    # 4. Fetch insights
    res = client.get(f"/api/sessions/{session_id}/insights?lang=en")
    assert res.status_code == 200
    data = res.json()

    assert "missed_benefits" in data
    assert data["missed_benefits"]["eligible_count"] >= 1
    assert data["missed_benefits"]["total_yearly_amount"] >= 500000

    assert "near_misses" in data
    assert isinstance(data["near_misses"], list)

    assert "scheme_freshness" in data
    assert isinstance(data["scheme_freshness"], dict)
