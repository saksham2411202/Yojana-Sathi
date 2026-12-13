"""Fetch missing scheme pages from source_url and build PDFs using ReportLab.

Skips existing PDFs: pm-kisan.pdf, pmjay.pdf, pmay-g.pdf, up-old-age-pension.pdf.
"""
from __future__ import annotations

import argparse
import csv
from datetime import datetime
from html.parser import HTMLParser
from pathlib import Path
import sys
from xml.sax.saxutils import escape as xml_escape

import fitz  # PyMuPDF
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.platypus import PageBreak, Paragraph, SimpleDocTemplate, Spacer
import requests
import urllib3

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

ROOT_DIR = Path(__file__).resolve().parent.parent
DATA_RAW_DIR = ROOT_DIR / "data" / "raw_pdfs"
SOURCES_CSV = DATA_RAW_DIR / "sources.csv"
REPORT_FILE = ROOT_DIR / "data" / "fetch_report.txt"

SKIP_FILES = {
    "pm-kisan.pdf",
    "pmjay.pdf",
    "pmay-g.pdf",
    "up-old-age-pension.pdf",
}

SECTION_KEYWORDS = [
    "eligibility",
    "patra",
    "benefit",
    "labh",
    "document",
    "dastavej",
    "how to apply",
    "aavedan",
    "exclusion",
    "overview",
    "about",
]


class CleanHTMLParser(HTMLParser):
    """Extract readable text blocks and headings from HTML."""

    def __init__(self) -> None:
        super().__init__()
        self.ignore_depth = 0
        self.blocks: list[tuple[str, str]] = []
        self._cur_text: list[str] = []
        self._cur_tag = ""

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in ("script", "style", "noscript", "svg"):
            self.ignore_depth += 1
        self._cur_tag = tag

    def handle_endtag(self, tag: str) -> None:
        if tag in ("script", "style", "noscript", "svg"):
            self.ignore_depth = max(0, self.ignore_depth - 1)
        txt = " ".join("".join(self._cur_text).split())
        if txt and self.ignore_depth == 0:
            self.blocks.append((tag, txt))
        self._cur_text = []

    def handle_data(self, data: str) -> None:
        if self.ignore_depth == 0:
            self._cur_text.append(data)


def extract_sections_from_html(html_content: str) -> list[tuple[str, str]]:
    """Scan HTML for keywords in headings and gather raw text up to 6000 chars per section."""
    parser = CleanHTMLParser()
    try:
        parser.feed(html_content)
    except Exception:
        pass

    blocks = parser.blocks
    sections: list[tuple[str, list[str]]] = []
    current_heading = ""
    current_chunks: list[str] = []

    for tag, text in blocks:
        is_heading_tag = tag in ("h1", "h2", "h3", "h4", "h5", "h6", "th", "dt", "b", "strong")
        text_lower = text.lower()
        matches_kw = any(kw in text_lower for kw in SECTION_KEYWORDS)

        if matches_kw and (is_heading_tag or len(text) < 90):
            if current_heading and current_chunks:
                sections.append((current_heading, current_chunks))
            current_heading = text
            current_chunks = []
        else:
            if current_heading:
                current_chunks.append(text)

    if current_heading and current_chunks:
        sections.append((current_heading, current_chunks))

    # If no headings matched, fallback to overview of blocks if content is substantial
    if not sections:
        all_text_chunks = [b[1] for b in blocks if len(b[1]) > 20]
        if all_text_chunks:
            sections.append(("Overview & Scheme Details", all_text_chunks))

    # Clean and cap each section at 6000 chars
    final_sections: list[tuple[str, str]] = []
    for heading, chunks in sections:
        full_text = "\n\n".join(chunks).strip()
        if len(full_text) > 6000:
            full_text = full_text[:6000] + "..."
        if full_text:
            final_sections.append((heading, full_text))

    return final_sections


def build_pdf(
    pdf_path: Path,
    scheme_name: str,
    source_url: str,
    apply_url: str,
    fetch_date: str,
    sections: list[tuple[str, str]],
) -> int:
    """Build PDF using ReportLab with Helvetica font only. Returns total pages."""
    doc = SimpleDocTemplate(
        str(pdf_path),
        pagesize=letter,
        leftMargin=54,
        rightMargin=54,
        topMargin=54,
        bottomMargin=54,
    )
    styles = getSampleStyleSheet()

    title_style = ParagraphStyle(
        "CoverTitle",
        parent=styles["Heading1"],
        fontName="Helvetica-Bold",
        fontSize=20,
        leading=24,
        spaceAfter=15,
    )
    meta_style = ParagraphStyle(
        "CoverMeta",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=11,
        leading=16,
        spaceAfter=10,
    )
    h_style = ParagraphStyle(
        "SectionHeading",
        parent=styles["Heading2"],
        fontName="Helvetica-Bold",
        fontSize=15,
        leading=18,
        spaceAfter=12,
    )
    body_style = ParagraphStyle(
        "SectionBody",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=10,
        leading=14,
        spaceAfter=8,
    )

    story = []

    # Page 1: Cover info
    story.append(Paragraph(xml_escape(scheme_name), title_style))
    story.append(Spacer(1, 15))
    story.append(Paragraph(f"<b>Source URL:</b> {xml_escape(source_url)}", meta_style))
    story.append(Paragraph(f"<b>Apply URL:</b> {xml_escape(apply_url or 'N/A')}", meta_style))
    story.append(Paragraph(f"<b>Fetch Date:</b> {xml_escape(fetch_date)}", meta_style))

    # Remaining pages: one section per page
    for idx, (heading, text) in enumerate(sections):
        story.append(PageBreak())
        story.append(Paragraph(xml_escape(heading), h_style))
        story.append(Spacer(1, 10))
        # Split text into paragraphs
        paras = text.split("\n\n")
        for p in paras:
            p_clean = p.strip()
            if p_clean:
                story.append(Paragraph(xml_escape(p_clean), body_style))

    doc.build(story)

    # Verify and count pages using PyMuPDF
    fitz_doc = fitz.open(str(pdf_path))
    page_count = len(fitz_doc)
    fitz_doc.close()
    return page_count


def fetch_all(only_slugs: list[str] | None = None) -> None:
    if not SOURCES_CSV.exists():
        print(f"Error: {SOURCES_CSV} not found.")
        sys.exit(1)

    DATA_RAW_DIR.mkdir(parents=True, exist_ok=True)

    with open(SOURCES_CSV, encoding="utf-8") as f:
        reader = csv.DictReader(f)
        rows = list(reader)

    if only_slugs:
        target_slugs = {s.strip() for s in only_slugs}
        rows = [r for r in rows if r["need_slug"].strip() in target_slugs]

    report_lines: list[str] = []
    fetch_date = datetime.now().strftime("%Y-%m-%d")

    for row in rows:
        file_name = row["file"].strip()
        slug = row["need_slug"].strip()
        scheme_name = row["scheme_name"].strip()
        source_url = row["source_url"].strip()
        apply_url = row["apply_url"].strip()
        pdf_path = DATA_RAW_DIR / file_name

        # Check skip
        if file_name in SKIP_FILES:
            report_lines.append(f"SKIP | {slug} | - | - | {source_url}")
            continue
        if not only_slugs and pdf_path.exists():
            report_lines.append(f"SKIP | {slug} | - | - | {source_url}")
            continue

        # 1. Fetch source_url
        try:
            resp = requests.get(
                source_url,
                headers={"User-Agent": "Mozilla/5.0"},
                timeout=15,
                verify=False,
            )
            if resp.status_code != 200 or len(resp.text) < 400:
                report_lines.append(f"FAILED | {slug} | 0 sections | 0 pages | {source_url}")
                continue
            html_content = resp.text
        except Exception:
            report_lines.append(f"FAILED | {slug} | 0 sections | 0 pages | {source_url}")
            continue

        # 2. Extract sections
        sections = extract_sections_from_html(html_content)

        # 3. Build PDF
        try:
            page_count = build_pdf(
                pdf_path=pdf_path,
                scheme_name=scheme_name,
                source_url=source_url,
                apply_url=apply_url,
                fetch_date=fetch_date,
                sections=sections,
            )
            report_lines.append(f"PASS | {slug} | {len(sections)} sections | {page_count} pages | {source_url}")
        except Exception:
            report_lines.append(f"FAILED | {slug} | 0 sections | 0 pages | {source_url}")

    # Write report file
    REPORT_FILE.parent.mkdir(parents=True, exist_ok=True)
    mode = "a" if only_slugs else "w"
    with open(REPORT_FILE, mode, encoding="utf-8") as rf:
        rf.write("\n".join(report_lines) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Fetch scheme pages and generate PDFs.")
    parser.add_argument(
        "--only",
        nargs="*",
        default=None,
        help="Space-separated slugs to process (skips all others)",
    )
    args = parser.parse_args()
    fetch_all(only_slugs=args.only)

