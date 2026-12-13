"""Unit and API tests for document checklist generation and deduplication."""
from __future__ import annotations

import sys
import uuid
from datetime import UTC, datetime, timedelta
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from fastapi.testclient import TestClient  # noqa: E402
from scripts.seed_dev import seed  # noqa: E402

from app.db.session import SessionLocal  # noqa: E402
from app.main import app  # noqa: E402
from app.models.base import Need, Scheme, SchemeDocument, UserSession  # noqa: E402
from app.services.checklist import generate_checklist  # noqa: E402

client = TestClient(app)


def setup_module() -> None:
    """Ensure database has seed data."""
    seed()


def test_checklist_deduplication_and_sorting() -> None:
    """Verify deduplication merges case/space variants and mandatory is sorted first."""
    db = SessionLocal()
    try:
        now = datetime.now(UTC)
        need = Need(slug="test-checklist-need", icon="file", label={"en": "Test Need"})
        db.add(need)
        db.commit()

        # Create 2 test schemes
        s1 = Scheme(
            name="TEST - Scheme Alpha",
            name_local={"en": "Scheme Alpha", "hi": "योजना अल्फा"},
            ministry="Test",
            level="central",
            state=None,
            benefit_summary={"en": "Benefit A"},
            source_url="https://example.gov.in/a",
            last_verified=now.date(),
            is_active=True,
        )
        s1.needs.append(need)

        s2 = Scheme(
            name="TEST - Scheme Beta",
            name_local={"en": "Scheme Beta", "hi": "योजना बीटा"},
            ministry="Test",
            level="central",
            state=None,
            benefit_summary={"en": "Benefit B"},
            source_url="https://example.gov.in/b",
            last_verified=now.date(),
            is_active=True,
        )
        s2.needs.append(need)

        db.add_all([s1, s2])
        db.commit()

        # Add documents with case and space variations:
        # "Aadhaar Card" (optional in s1) vs "  aadhaar card  " (mandatory in s2) -> should merge, be mandatory, scheme_count=2
        doc1 = SchemeDocument(
            scheme_id=s1.id,
            document_name={"en": "Aadhaar Card", "hi": "आधार कार्ड"},
            where_to_obtain={"en": "UIDAI", "hi": "यूआईडीएआई"},
            is_mandatory=False,
        )
        doc2 = SchemeDocument(
            scheme_id=s2.id,
            document_name={"en": "  aadhaar card  ", "hi": "आधार कार्ड"},
            where_to_obtain={"en": "UIDAI portal", "hi": "यूआईडीएआई पोर्टल"},
            is_mandatory=True,
        )
        # Income certificate (optional in s1 only) -> scheme_count=1
        doc3 = SchemeDocument(
            scheme_id=s1.id,
            document_name={"en": "Income Certificate", "hi": "आय प्रमाण पत्र"},
            where_to_obtain={"en": "Tehsil Office", "hi": "तहसील कार्यालय"},
            is_mandatory=False,
        )
        # Land Records (mandatory in s1 only) -> mandatory=True, scheme_count=1
        doc4 = SchemeDocument(
            scheme_id=s1.id,
            document_name={"en": "Land Records", "hi": "भूमि रिकॉर्ड"},
            where_to_obtain={"en": "Revenue Dept", "hi": "राजस्व विभाग"},
            is_mandatory=True,
        )
        db.add_all([doc1, doc2, doc3, doc4])
        db.commit()

        session = UserSession(
            id=uuid.uuid4(),
            language="en",
            selected_need_ids=[need.id],
            answers={},
            created_at=now,
            expires_at=now + timedelta(hours=24),
        )
        db.add(session)
        db.commit()

        checklist = generate_checklist(db, session.id, lang="en")

        # Check deduplication
        names = [item.document_name for item in checklist.documents]
        # Aadhaar should appear exactly once
        assert names.count("Aadhaar Card") == 1
        assert len(checklist.documents) == 3

        aadhaar_item = next(item for item in checklist.documents if item.document_name == "Aadhaar Card")
        # Merged is_mandatory should be True because s2 required it
        assert aadhaar_item.is_mandatory is True
        assert len(aadhaar_item.scheme_names) == 2
        assert "Scheme Alpha" in aadhaar_item.scheme_names
        assert "Scheme Beta" in aadhaar_item.scheme_names

        # Check sorting: mandatory first, then by scheme count
        # 1st: Aadhaar Card (mandatory, 2 schemes)
        # 2nd: Land Records (mandatory, 1 scheme)
        # 3rd: Income Certificate (optional, 1 scheme)
        assert checklist.documents[0].document_name == "Aadhaar Card"
        assert checklist.documents[1].document_name == "Land Records"
        assert checklist.documents[2].document_name == "Income Certificate"

        # Cleanup
        db.delete(doc1)
        db.delete(doc2)
        db.delete(doc3)
        db.delete(doc4)
        db.delete(s1)
        db.delete(s2)
        db.delete(need)
        db.delete(session)
        db.commit()
    finally:
        db.close()


def test_checklist_api_endpoint() -> None:
    # 1. Create session
    create_res = client.post("/api/sessions", json={"language": "hi"})
    assert create_res.status_code == 201
    session_id = create_res.json()["id"]

    # 2. Add health need
    client.put(f"/api/sessions/{session_id}/needs", json={"need_ids": [1]})

    # 3. Fetch checklist in Hindi
    res = client.get(f"/api/sessions/{session_id}/checklist?lang=hi")
    assert res.status_code == 200
    data = res.json()
    assert "documents" in data
    assert len(data["documents"]) >= 1

    # Check that Hindi document name is present
    item = data["documents"][0]
    assert "document_name" in item
    assert "where_to_obtain" in item
    assert "is_mandatory" in item
    assert "scheme_names" in item

    # 4. Unknown session returns 404
    fake_id = str(uuid.uuid4())
    res_fake = client.get(f"/api/sessions/{fake_id}/checklist")
    assert res_fake.status_code == 404

