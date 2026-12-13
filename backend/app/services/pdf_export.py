"""PDF export service using ReportLab and bundled Noto fonts."""
from __future__ import annotations

import io
import uuid
from pathlib import Path
from typing import Any

from reportlab.lib import colors  # type: ignore[import-untyped]
from reportlab.lib.pagesizes import A4  # type: ignore[import-untyped]
from reportlab.lib.styles import ParagraphStyle  # type: ignore[import-untyped]
from reportlab.pdfbase import pdfmetrics  # type: ignore[import-untyped]
from reportlab.pdfbase.ttfonts import TTFont  # type: ignore[import-untyped]
from reportlab.platypus import (  # type: ignore[import-untyped]
    HRFlowable,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
)
from sqlalchemy.orm import Session

from app.schemas.eligibility import EligibilityStatus
from app.services.checklist import generate_checklist
from app.services.eligibility import match_all
from app.services.session_service import (
    get_active_session,
    get_schemes_for_needs,
    localize,
    scheme_to_input,
)

FONTS_DIR = Path(__file__).resolve().parent.parent.parent / "assets" / "fonts"

_FONTS_REGISTERED = False


def register_fonts() -> str:
    """Register Noto Sans & Noto Sans Devanagari fonts."""
    global _FONTS_REGISTERED
    dev_path = FONTS_DIR / "NotoSansDevanagari-Regular.ttf"
    sans_path = FONTS_DIR / "NotoSans-Regular.ttf"

    if not _FONTS_REGISTERED:
        if dev_path.exists():
            pdfmetrics.registerFont(TTFont("NotoSansDevanagari", str(dev_path)))
        if sans_path.exists():
            pdfmetrics.registerFont(TTFont("NotoSans", str(sans_path)))
        _FONTS_REGISTERED = True

    return "NotoSansDevanagari" if dev_path.exists() else "Helvetica"


DISCLAIMERS = {
    "en": "Final eligibility is decided by the official office. Verify details at the source link.",
    "hi": "अंतिम पात्रता आधिकारिक कार्यालय द्वारा तय की जाती है। स्रोत लिंक पर विवरण सत्यापित करें।",
}

TITLES = {
    "en": {
        "report_title": "Yojana Saathi - Matched Schemes Report",
        "schemes_heading": "Eligible & Matched Government Schemes",
        "checklist_heading": "Required Documents Checklist",
        "benefit_label": "Benefit:",
        "source_label": "Official Source:",
        "verified_label": "Last Verified:",
        "mandatory": "Mandatory",
        "optional": "Optional",
        "needed_for": "Needed for:",
    },
    "hi": {
    "report_title": "योजना साथी - चयनित योजना रिपोर्ट",
    "schemes_heading": "पात्र एवं संभावित सरकारी योजनाएं",
    "checklist_heading": "आवश्यक दस्तावेजों की चेकलिस्ट",
    "benefit_label": "लाभ:",
    "source_label": "आधिकारिक स्रोत:",
    "verified_label": "सत्यापित तिथि:",
    "mandatory": "अनिवार्य",
    "optional": "वैकल्पिक",
    "needed_for": "किस योजना हेतु:",
    },
}


def build_session_pdf(db: Session, session_id: uuid.UUID, lang: str | None = None) -> bytes:
    """Generate a 2-page PDF (Section 1: Schemes, Section 2: Document Checklist)."""
    user_session = get_active_session(db, session_id)
    active_lang = lang or user_session.language or "en"
    font_name = register_fonts()

    t = TITLES.get(active_lang, TITLES["en"])
    disclaimer_text = DISCLAIMERS.get(active_lang, DISCLAIMERS["en"])

    # Fetch schemes & match
    schemes = get_schemes_for_needs(db, user_session.selected_need_ids)
    scheme_inputs = [scheme_to_input(s) for s in schemes]
    results = match_all(user_session.answers or {}, scheme_inputs)

    # Filter to eligible and needs_info
    relevant_results = [
        r for r in results if r.status in (EligibilityStatus.ELIGIBLE, EligibilityStatus.NEEDS_INFO)
    ]
    schemes_by_id = {s.id: s for s in schemes}

    # Fetch checklist
    checklist = generate_checklist(db, session_id, lang=active_lang)

    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=A4,
        rightMargin=36,
        leftMargin=36,
        topMargin=36,
        bottomMargin=36,
    )

    title_style = ParagraphStyle(
        name="PDFTitle",
        fontName=font_name,
        fontSize=18,
        leading=22,
        textColor=colors.HexColor("#1e3a8a"),
        spaceAfter=10,
    )
    heading_style = ParagraphStyle(
        name="PDFHeading",
        fontName=font_name,
        fontSize=13,
        leading=16,
        textColor=colors.HexColor("#0f172a"),
        spaceAfter=8,
    )
    body_style = ParagraphStyle(
        name="PDFBody",
        fontName=font_name,
        fontSize=9.5,
        leading=13,
        textColor=colors.HexColor("#334155"),
    )
    disclaimer_style = ParagraphStyle(
        name="PDFDisclaimer",
        fontName=font_name,
        fontSize=8,
        leading=11,
        textColor=colors.HexColor("#64748b"),
    )

    story: list[Any] = []

    # ══════════════════════════════════════════════════════════════════════════
    # PAGE 1: MATCHED SCHEMES
    # ══════════════════════════════════════════════════════════════════════════
    story.append(Paragraph(t["report_title"], title_style))
    story.append(Paragraph(t["schemes_heading"], heading_style))
    story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor("#cbd5e1"), spaceAfter=10))

    if not relevant_results:
        story.append(Paragraph("No schemes currently matched.", body_style))
    else:
        for r in relevant_results:
            scheme = schemes_by_id.get(r.scheme_id)  # type: ignore[arg-type]
            if not scheme:
                continue

            name = localize(scheme.name_local, active_lang) or scheme.name
            benefit = localize(scheme.benefit_summary, active_lang)

            is_sample = "SAMPLE" in scheme.name.upper()
            sample_badge = " [SAMPLE DATA]" if is_sample else ""
            status_text = " (Eligible)" if r.status == EligibilityStatus.ELIGIBLE else " (May Qualify)"

            story.append(
                Paragraph(
                    f"<b>{name}{sample_badge}</b>{status_text}",
                    ParagraphStyle(name="SchemeName", fontName=font_name, fontSize=11, leading=14, textColor=colors.HexColor("#1e40af")),
                )
            )
            story.append(Paragraph(f"<b>{t['benefit_label']}</b> {benefit}", body_style))

            if scheme.source_url:
                story.append(Paragraph(f"<b>{t['source_label']}</b> {scheme.source_url}", body_style))
            if scheme.last_verified:
                story.append(Paragraph(f"<b>{t['verified_label']}</b> {scheme.last_verified}", body_style))

            story.append(Spacer(1, 8))

    story.append(Spacer(1, 12))
    story.append(HRFlowable(width="100%", thickness=0.5, color=colors.HexColor("#e2e8f0"), spaceAfter=6))
    story.append(Paragraph(f"<i>{disclaimer_text}</i>", disclaimer_style))

    # ══════════════════════════════════════════════════════════════════════════
    # PAGE 2: DOCUMENT CHECKLIST (One page per section)
    # ══════════════════════════════════════════════════════════════════════════
    story.append(PageBreak())
    story.append(Paragraph(t["report_title"], title_style))
    story.append(Paragraph(t["checklist_heading"], heading_style))
    story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor("#cbd5e1"), spaceAfter=10))

    if not checklist.documents:
        story.append(Paragraph("No documents required.", body_style))
    else:
        for doc_item in checklist.documents:
            mand_str = f"[{t['mandatory']}]" if doc_item.is_mandatory else f"[{t['optional']}]"
            schemes_str = f" ({t['needed_for']} {', '.join(doc_item.scheme_names)})"

            doc_line = f"[  ] <b>{doc_item.document_name}</b> {mand_str}{schemes_str}"
            story.append(
                Paragraph(
                    doc_line,
                    ParagraphStyle(name="DocName", fontName=font_name, fontSize=10, leading=14, textColor=colors.HexColor("#0f172a")),
                )
            )
            if doc_item.where_to_obtain:
                story.append(
                    Paragraph(
                        f"&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;<i>Where: {doc_item.where_to_obtain}</i>",
                        ParagraphStyle(name="DocWhere", fontName=font_name, fontSize=8.5, leading=11, textColor=colors.HexColor("#64748b")),
                    )
                )
            story.append(Spacer(1, 6))

    story.append(Spacer(1, 16))
    story.append(HRFlowable(width="100%", thickness=0.5, color=colors.HexColor("#e2e8f0"), spaceAfter=6))
    story.append(Paragraph(f"<i>{disclaimer_text}</i>", disclaimer_style))

    doc.build(story)
    return buf.getvalue()
