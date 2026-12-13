"""Ingest raw PDFs and metadata from data/raw_pdfs/sources.csv into database and processed JSON.

Tasks:
1. Extract text per page from PDF (OCR fallback if pytesseract installed).
2. Split into sections (eligibility, benefits, documents, how_to_apply, other).
3. Save data/processed/<file>.json with page numbers.
4. Validate URLs (.gov.in or .nic.in only, else warn and set NULL).
5. Upsert scheme (is_sample=false) by need_slug.
6. Idempotent. Print report per file.
"""
from __future__ import annotations

import csv
from datetime import datetime
import json
import logging
from pathlib import Path
import re
import sys
import unicodedata
import urllib.parse

# Ensure backend directory is in sys.path
ROOT_DIR = Path(__file__).resolve().parent.parent
BACKEND_DIR = ROOT_DIR / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from sqlalchemy import select  # noqa: E402
from app.db.session import SessionLocal  # noqa: E402
from app.models.base import Scheme  # noqa: E402

logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
logger = logging.getLogger(__name__)

DATA_RAW_DIR = ROOT_DIR / "data" / "raw_pdfs"
SOURCES_CSV = DATA_RAW_DIR / "sources.csv"
PROCESSED_DIR = ROOT_DIR / "data" / "processed"


def validate_gov_url(url: str | None) -> tuple[str | None, str | None]:
    """Validate that URL uses HTTPS and ends in .gov.in or .nic.in.

    Returns (clean_url, warning_message). If invalid, clean_url is None.
    """
    if not url or not url.strip():
        return None, None
    clean = url.strip()
    try:
        parsed = urllib.parse.urlparse(clean)
    except Exception as e:
        return None, f"Malformed URL '{clean}': {e}. Storing NULL."

    if parsed.scheme != "https":
        return None, f"URL '{clean}' does not use HTTPS. Storing NULL."

    host = (parsed.hostname or "").lower()
    allowed_suffixes = (".gov.in", ".nic.in")
    is_valid = host in ("gov.in", "nic.in") or any(host.endswith(s) for s in allowed_suffixes)
    if not is_valid:
        return None, f"URL '{clean}' domain '{host}' does not end in .gov.in or .nic.in. Storing NULL."

    return clean, None


def normalize_for_matching(text: str) -> str:
    """Normalize text for section heading detection."""
    norm = unicodedata.normalize("NFKC", text).lower()
    norm = re.sub(r"[^\w\s]", " ", norm)
    return re.sub(r"\s+", " ", norm).strip()


SECTION_PATTERNS = {
    "eligibility": [
        r"\beligibility\b",
        r"\bwho can apply\b",
        r"\bwho is eligible\b",
        r"\bbeneficiary criteria\b",
        r"\beligibility criteria\b",
        r"\beligibility conditions\b",
        r"पात्रता",
        r"पात्रता शर्तें",
    ],
    "benefits": [
        r"\bbenefits\b",
        r"\bscheme benefits\b",
        r"\bfinancial assistance\b",
        r"\bentitlements?\b",
        r"\bassistance\b",
        r"\bscale of assistance\b",
        r"लाभ",
        r"सुविधाएं",
        r"सहायता",
    ],
    "documents": [
        r"\bdocuments required\b",
        r"\brequired documents\b",
        r"\bdocuments to be attached\b",
        r"\bdocumentation\b",
        r"\bdocuments\b",
        r"दस्तावेज",
        r"आवश्यक दस्तावेज",
        r"प्रमाण पत्र",
    ],
    "how_to_apply": [
        r"\bhow to apply\b",
        r"\bapplication procedure\b",
        r"\bapplication process\b",
        r"\bmode of application\b",
        r"\bprocess of application\b",
        r"आवेदन कैसे करें",
        r"आवेदन प्रक्रिया",
    ],
}


def split_text_into_sections(pages: list[dict[str, object]]) -> dict[str, dict[str, object]]:
    """Split pages into sections: eligibility, benefits, documents, how_to_apply, other."""
    sections: dict[str, dict[str, object]] = {
        "eligibility": {"pages": [], "text": ""},
        "benefits": {"pages": [], "text": ""},
        "documents": {"pages": [], "text": ""},
        "how_to_apply": {"pages": [], "text": ""},
        "other": {"pages": [], "text": ""},
    }

    current_section = "other"

    for page_info in pages:
        page_num = int(page_info["page"])  # type: ignore[arg-type]
        page_text = str(page_info["text"])
        lines = page_text.splitlines()

        for line in lines:
            line_clean = normalize_for_matching(line)
            if len(line.strip()) < 80 and line_clean:
                for sec_name, patterns in SECTION_PATTERNS.items():
                    if any(re.search(pat, line_clean) for pat in patterns):
                        current_section = sec_name
                        break

            # Append line to current section
            sec_dict = sections[current_section]
            text_str = str(sec_dict["text"])
            pages_list = list(sec_dict["pages"])  # type: ignore[arg-type]

            sec_dict["text"] = (text_str + "\n" + line).strip()
            if page_num not in pages_list:
                pages_list.append(page_num)
            sec_dict["pages"] = pages_list

    return sections


def extract_pdf_pages(pdf_path: Path) -> list[dict[str, object]]:
    """Extract text per page from PDF using PyMuPDF (with OCR fallback if empty)."""
    import fitz  # PyMuPDF

    doc = fitz.open(pdf_path)
    pages: list[dict[str, object]] = []

    for idx in range(len(doc)):
        page_num = idx + 1
        page = doc[idx]
        text = page.get_text()

        if not text.strip():
            # Attempt OCR fallback
            try:
                import pytesseract  # type: ignore[import-not-found]
                from PIL import Image  # type: ignore[import-not-found]

                pix = page.get_pixmap()
                img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
                text = pytesseract.image_to_string(img)
            except Exception:
                text = ""

        pages.append({"page": page_num, "text": text})

    return pages


def run_ingestion() -> None:
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    if not SOURCES_CSV.exists():
        logger.error("sources.csv not found at %s", SOURCES_CSV)
        sys.exit(1)

    with open(SOURCES_CSV, encoding="utf-8") as f:
        reader = csv.DictReader(f)
        rows = list(reader)

    session = SessionLocal()
    reports: list[dict[str, object]] = []

    try:
        for row in rows:
            file_name = row["file"].strip()
            need_slug = row["need_slug"].strip()
            scheme_name = row["scheme_name"].strip()
            level = row["level"].strip().lower()
            raw_state = row["state"].strip()
            state = None if raw_state in ("All", "all", "", None) else raw_state
            ministry = row["ministry"].strip()
            raw_source_url = row["source_url"].strip()
            raw_apply_url = row["apply_url"].strip()
            raw_date = row["last_verified"].strip()

            warnings: list[str] = []

            # 1. Validate URLs
            source_url, warn_src = validate_gov_url(raw_source_url)
            if warn_src:
                warnings.append(warn_src)
                logger.warning("[%s] %s", need_slug, warn_src)

            apply_url, warn_app = validate_gov_url(raw_apply_url)
            if warn_app:
                warnings.append(warn_app)
                logger.warning("[%s] %s", need_slug, warn_app)

            # 2. Parse last_verified date
            last_verified_dt = None
            if raw_date:
                try:
                    last_verified_dt = datetime.strptime(raw_date, "%Y-%m-%d").date()
                except Exception:
                    pass

            # 3. Check PDF existence
            pdf_path = DATA_RAW_DIR / file_name
            pdf_found = pdf_path.exists()
            pages: list[dict[str, object]] = []
            sections: dict[str, dict[str, object]] = {}

            if not pdf_found:
                warn_pdf = f"PDF file not found: {pdf_path}. Skipping text extraction."
                warnings.append(warn_pdf)
                logger.warning("[%s] %s", need_slug, warn_pdf)
            else:
                try:
                    pages = extract_pdf_pages(pdf_path)
                    sections = split_text_into_sections(pages)
                    # Save to data/processed/<file>.json
                    processed_file = PROCESSED_DIR / f"{file_name}.json"
                    with open(processed_file, "w", encoding="utf-8") as pf:
                        json.dump(
                            {
                                "file": file_name,
                                "need_slug": need_slug,
                                "scheme_name": scheme_name,
                                "total_pages": len(pages),
                                "pages": pages,
                                "sections": sections,
                            },
                            pf,
                            indent=2,
                            ensure_ascii=False,
                        )
                except Exception as e:
                    warn_extract = f"Error extracting PDF {file_name}: {e}"
                    warnings.append(warn_extract)
                    logger.warning("[%s] %s", need_slug, warn_extract)

            # 4. Upsert scheme by need_slug (is_sample=False)
            stmt = select(Scheme).where(Scheme.need_slug == need_slug)
            existing_scheme = session.execute(stmt).scalar_one_or_none()

            if existing_scheme:
                existing_scheme.name = scheme_name
                existing_scheme.level = level
                existing_scheme.state = state
                existing_scheme.ministry = ministry
                existing_scheme.source_url = source_url
                existing_scheme.apply_url = apply_url
                existing_scheme.last_verified = last_verified_dt
                existing_scheme.is_sample = False
            else:
                new_scheme = Scheme(
                    name=scheme_name,
                    name_local={"en": scheme_name, "hi": scheme_name},
                    need_slug=need_slug,
                    level=level,
                    state=state,
                    ministry=ministry,
                    source_url=source_url,
                    apply_url=apply_url,
                    last_verified=last_verified_dt,
                    is_sample=False,
                    is_active=True,
                )
                session.add(new_scheme)

            session.commit()

            sections_found = [k for k, v in sections.items() if str(v.get("text", "")).strip()]
            reports.append(
                {
                    "file": file_name,
                    "need_slug": need_slug,
                    "pages": len(pages),
                    "sections": sections_found,
                    "warnings": warnings,
                }
            )

        print("\n=== INGESTION REPORT ===")
        for r in reports:
            warn_str = "; ".join(r["warnings"]) if r["warnings"] else "None"  # type: ignore[index]
            secs_str = ", ".join(r["sections"]) if r["sections"] else "None"  # type: ignore[index]
            print(f"- {r['file']} ({r['need_slug']}): Pages: {r['pages']} | Sections: [{secs_str}] | Warnings: {warn_str}")
        print("========================\n")

    finally:
        session.close()


if __name__ == "__main__":
    run_ingestion()
