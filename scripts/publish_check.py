"""Publish readiness check script for the 18 ingested schemes.

Prints a table with:
- PDF found?
- Sections found
- Rules approved/pending/rejected
- Unmapped count
- URL valid?
- READY (only if >= 1 approved rule and valid URLs)

Exit code:
1 if any scheme with is_sample=false has invalid URLs.
0 otherwise.
"""
from __future__ import annotations

import csv
import logging
from pathlib import Path
import sys
import urllib.parse
from typing import Any

# Ensure backend directory is in sys.path
ROOT_DIR = Path(__file__).resolve().parent.parent
BACKEND_DIR = ROOT_DIR / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from sqlalchemy import select  # noqa: E402
from app.db.session import SessionLocal, engine  # noqa: E402
from app.models.base import Scheme  # noqa: E402

engine.echo = False
logging.getLogger("sqlalchemy.engine").setLevel(logging.WARNING)

DATA_RAW_DIR = ROOT_DIR / "data" / "raw_pdfs"
SOURCES_CSV = DATA_RAW_DIR / "sources.csv"
PROCESSED_DIR = ROOT_DIR / "data" / "processed"


def is_valid_gov_url(url: str | None) -> bool:
    """Return True if url is a valid HTTPS .gov.in or .nic.in URL."""
    if not url:
        return False
    try:
        p = urllib.parse.urlparse(url)
        if p.scheme != "https":
            return False
        host = (p.hostname or "").lower()
        return host in ("gov.in", "nic.in") or host.endswith(".gov.in") or host.endswith(".nic.in")
    except Exception:
        return False


def is_invalid_url(url: str | None) -> bool:
    """Return True if url is present but fails the gov url rules."""
    if not url or not url.strip():
        return False
    return not is_valid_gov_url(url)


def check_schemes() -> None:
    if not SOURCES_CSV.exists():
        print(f"Error: {SOURCES_CSV} not found.")
        sys.exit(1)

    with open(SOURCES_CSV, encoding="utf-8") as f:
        reader = csv.DictReader(f)
        rows = list(reader)

    session = SessionLocal()
    has_any_invalid_url = False

    table_rows: list[dict[str, Any]] = []

    try:
        # Check all schemes in DB for invalid URLs first
        all_real_schemes = session.execute(
            select(Scheme).where(Scheme.is_sample.is_(False))
        ).scalars().all()

        for s in all_real_schemes:
            if is_invalid_url(s.source_url) or is_invalid_url(s.apply_url):
                has_any_invalid_url = True

        for row in rows:
            need_slug = row["need_slug"].strip()
            file_name = row["file"].strip()

            # 1. PDF found?
            pdf_path = DATA_RAW_DIR / file_name
            pdf_found = "Yes" if pdf_path.exists() else "No"

            # 2. Sections found
            json_path = PROCESSED_DIR / f"{file_name}.json"
            sections_str = "None"
            if json_path.exists():
                try:
                    import json
                    with open(json_path, encoding="utf-8") as jf:
                        pdata = json.load(jf)
                    secs = pdata.get("sections", {})
                    found_secs = [k for k, v in secs.items() if str(v.get("text", "")).strip()]
                    sections_str = f"{len(found_secs)} found" if found_secs else "0"
                except Exception:
                    sections_str = "Error"

            # 3. DB rules & URLs
            stmt = select(Scheme).where(Scheme.need_slug == need_slug)
            scheme = session.execute(stmt).scalar_one_or_none()

            if scheme:
                app_rules = sum(1 for r in scheme.rules if r.review_status == "approved")
                pen_rules = sum(1 for r in scheme.rules if r.review_status == "pending")
                rej_rules = sum(1 for r in scheme.rules if r.review_status == "rejected")
                rules_str = f"{app_rules}/{pen_rules}/{rej_rules}"

                unmapped_count = len(scheme.unmapped_conditions or [])

                src_ok = is_valid_gov_url(scheme.source_url)
                app_ok = scheme.apply_url is None or is_valid_gov_url(scheme.apply_url)
                url_valid = src_ok and app_ok
                url_valid_str = "Yes" if url_valid else ("Invalid" if (is_invalid_url(scheme.source_url) or is_invalid_url(scheme.apply_url)) else "No")

                is_ready = (app_rules >= 1) and url_valid
                ready_str = "READY" if is_ready else "No"
            else:
                rules_str = "0/0/0"
                unmapped_count = 0
                url_valid_str = "No"
                ready_str = "No"

            table_rows.append({
                "need_slug": need_slug,
                "pdf_found": pdf_found,
                "sections": sections_str,
                "rules": rules_str,
                "unmapped": unmapped_count,
                "url_valid": url_valid_str,
                "ready": ready_str,
            })

        # Print Markdown Table
        headers = ["Scheme", "PDF Found?", "Sections", "Rules (App/Pen/Rej)", "Unmapped", "URL Valid?", "READY"]
        col_w = [22, 11, 10, 20, 9, 11, 7]

        header_line = "| " + " | ".join(f"{h:<{col_w[i]}}" for i, h in enumerate(headers)) + " |"
        sep_line = "|-" + "-|-".join("-" * col_w[i] for i in range(len(headers))) + "-|"

        print(header_line)
        print(sep_line)

        for r in table_rows:
            vals = [
                r["need_slug"],
                r["pdf_found"],
                r["sections"],
                r["rules"],
                str(r["unmapped"]),
                r["url_valid"],
                r["ready"],
            ]
            row_line = "| " + " | ".join(f"{vals[i]:<{col_w[i]}}" for i in range(len(headers))) + " |"
            print(row_line)

    finally:
        session.close()

    if has_any_invalid_url:
        print("\nError: Found invalid URL in non-sample scheme.", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    check_schemes()
