"""Tests for PDF export service and endpoint."""
from __future__ import annotations

import sys
import uuid
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from fastapi.testclient import TestClient  # noqa: E402
from scripts.seed_dev import seed  # noqa: E402

from app.db.session import SessionLocal  # noqa: E402
from app.main import app  # noqa: E402
from app.services.pdf_export import build_session_pdf  # noqa: E402

client = TestClient(app)


def setup_module() -> None:
    """Ensure database has seed data."""
    seed()


def test_pdf_export_english() -> None:
    # Create session
    create_res = client.post("/api/sessions", json={"language": "en"})
    assert create_res.status_code == 201
    session_id = create_res.json()["id"]

    # Select health need (need_id: 1)
    client.put(f"/api/sessions/{session_id}/needs", json={"need_ids": [1]})

    # Fetch PDF
    resp = client.get(f"/api/sessions/{session_id}/export.pdf?lang=en")
    assert resp.status_code == 200
    assert resp.headers["content-type"] == "application/pdf"
    assert len(resp.content) > 1000
    # PDF magic header
    assert resp.content.startswith(b"%PDF-")


def test_pdf_export_hindi() -> None:
    # Create session with Hindi
    create_res = client.post("/api/sessions", json={"language": "hi"})
    assert create_res.status_code == 201
    session_id = create_res.json()["id"]

    # Select needs [1, 2]
    client.put(f"/api/sessions/{session_id}/needs", json={"need_ids": [1, 2]})

    # Generate Hindi PDF directly via service
    db = SessionLocal()
    try:
        pdf_bytes = build_session_pdf(db, uuid.UUID(session_id), lang="hi")
        assert len(pdf_bytes) > 1000
        assert pdf_bytes.startswith(b"%PDF-")
    finally:
        db.close()

    # Generate via endpoint
    resp = client.get(f"/api/sessions/{session_id}/export.pdf?lang=hi")
    assert resp.status_code == 200
    assert resp.headers["content-type"] == "application/pdf"
    assert len(resp.content) > 1000
    assert resp.content.startswith(b"%PDF-")


def test_pdf_export_unknown_session_404() -> None:
    fake_id = str(uuid.uuid4())
    resp = client.get(f"/api/sessions/{fake_id}/export.pdf")
    assert resp.status_code == 404

