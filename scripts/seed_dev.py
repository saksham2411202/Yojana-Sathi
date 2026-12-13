"""Development seed script — populates sample needs, schemes, and questions.

Idempotent: safe to run multiple times.
"""
from __future__ import annotations

import os
import sys
from datetime import date
from pathlib import Path

# Ensure backend is on PYTHONPATH
ROOT_DIR = Path(__file__).resolve().parent.parent
BACKEND_DIR = ROOT_DIR / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from sqlalchemy import select
from app.db.session import SessionLocal
from app.models.base import FAQ, Guide, Need, Question, Scheme, SchemeDocument, SchemeNeed, SchemeRule


def seed() -> None:
    session = SessionLocal()
    try:
        # 1. Needs (health, education, farming)
        needs_data = [
            {
                "slug": "health",
                "icon": "heart-pulse",
                "label": {"en": "SAMPLE - Healthcare & Medical", "hi": "SAMPLE - स्वास्थ्य एवं चिकित्सा"},
            },
            {
                "slug": "education",
                "icon": "graduation-cap",
                "label": {"en": "SAMPLE - Education & Scholarships", "hi": "SAMPLE - शिक्षा एवं छात्रवृत्ति"},
            },
            {
                "slug": "farming",
                "icon": "tractor",
                "label": {"en": "SAMPLE - Agriculture & Farming", "hi": "SAMPLE - कृषि एवं किसानी"},
            },
        ]

        needs_by_slug: dict[str, Need] = {}
        for nd in needs_data:
            need = session.execute(select(Need).where(Need.slug == nd["slug"])).scalar_one_or_none()
            if not need:
                need = Need(slug=nd["slug"], icon=nd["icon"], label=nd["label"])
                session.add(need)
                session.flush()
            else:
                need.icon = nd["icon"]
                need.label = nd["label"]
            needs_by_slug[nd["slug"]] = need

        # 2. Schemes
        schemes_data = [
            {
                "name": "SAMPLE - Ayushman Health Support",
                "name_local": {"en": "SAMPLE - Ayushman Health Support", "hi": "SAMPLE - आयुष्मान स्वास्थ्य सहायता"},
                "ministry": "Ministry of Health and Family Welfare",
                "level": "central",
                "state": None,
                "benefit_summary": {"en": "SAMPLE - Free medical care up to 5 Lakhs", "hi": "SAMPLE - 5 लाख तक मुफ्त चिकित्सा"},
                "benefit_amount_yearly": 500000,
                "benefit_amount_verified": True,
                "source_url": "https://example.gov.in/health",
                "apply_url": "https://example.gov.in/health/apply",
                "eligibility_summary": {
                    "en": "SAMPLE - Families holding valid BPL ration card with annual income not exceeding Rs 2,50,000.",
                    "hi": "SAMPLE - वैध बीपीएल राशन कार्ड धारक परिवार जिनकी वार्षिक आय 2,50,000 रुपये से अधिक न हो।",
                },
                "documents_note": {
                    "en": "SAMPLE - Carry original ration card and Aadhaar for biometric verification at empanelled hospital.",
                    "hi": "SAMPLE - सूचीबद्ध अस्पताल में बायोमेट्रिक सत्यापन के लिए मूल राशन कार्ड और आधार साथ लाएं।",
                },
                "last_verified": date(2026, 1, 1),
                "is_active": True,
                "need_slugs": ["health"],
                "rules": [
                    {"field": "has_bpl_card", "operator": "eq", "value": True, "rule_group": 0, "is_required": True, "review_status": "approved"},
                    {"field": "annual_income", "operator": "lte", "value": 250000, "rule_group": 0, "is_required": True, "review_status": "approved"},
                ],
                "documents": [
                    {
                        "document_name": {"en": "SAMPLE - Ration Card", "hi": "SAMPLE - राशन कार्ड"},
                        "where_to_obtain": {"en": "Food & Civil Supplies Dept", "hi": "खाद्य एवं नागरिक आपूर्ति विभाग"},
                        "is_mandatory": True,
                    }
                ],
            },
            {
                "name": "SAMPLE - National Merit Scholarship",
                "name_local": {"en": "SAMPLE - National Merit Scholarship", "hi": "SAMPLE - राष्ट्रीय मेधा छात्रवृत्ति"},
                "ministry": "Ministry of Education",
                "level": "central",
                "state": None,
                "benefit_summary": {"en": "SAMPLE - Annual scholarship for higher studies", "hi": "SAMPLE - उच्च शिक्षा हेतु वार्षिक छात्रवृत्ति"},
                "benefit_amount_yearly": 20000,
                "benefit_amount_verified": True,
                "source_url": "https://example.gov.in/scholarship",
                "apply_url": "https://example.gov.in/scholarship/apply",
                "eligibility_summary": {
                    "en": "SAMPLE - Enrolled full-time students aged 25 or below with merit background.",
                    "hi": "SAMPLE - 25 वर्ष या उससे कम आयु के नियमित छात्र।",
                },
                "documents_note": {
                    "en": "SAMPLE - Submit application form attested by college principal.",
                    "hi": "SAMPLE - कॉलेज के प्राचार्य द्वारा सत्यापित आवेदन पत्र जमा करें।",
                },
                "last_verified": date(2026, 1, 1),
                "is_active": True,
                "need_slugs": ["education"],
                "rules": [
                    {"field": "is_student", "operator": "eq", "value": True, "rule_group": 0, "is_required": True, "review_status": "approved"},
                    {"field": "age", "operator": "lte", "value": 25, "rule_group": 0, "is_required": True, "review_status": "approved"},
                ],
                "documents": [
                    {
                        "document_name": {"en": "SAMPLE - Student Identity Card", "hi": "SAMPLE - छात्र पहचान पत्र"},
                        "where_to_obtain": {"en": "Educational Institution", "hi": "शिक्षण संस्थान"},
                        "is_mandatory": True,
                    }
                ],
            },
            {
                "name": "SAMPLE - Farmer Income Guarantee",
                "name_local": {"en": "SAMPLE - Farmer Income Guarantee", "hi": "SAMPLE - किसान आय गारंटी"},
                "ministry": "Ministry of Agriculture",
                "level": "central",
                "state": None,
                "benefit_summary": {"en": "SAMPLE - Direct benefit transfer for small farmers", "hi": "SAMPLE - छोटे किसानों के लिए प्रत्यक्ष लाभ"},
                "benefit_amount_yearly": 6000,
                "benefit_amount_verified": True,
                "source_url": "https://example.gov.in/farming",
                "apply_url": "https://example.gov.in/farming/apply",
                "eligibility_summary": {
                    "en": "SAMPLE - Small and marginal farmers owning cultivable land up to 2.0 hectares.",
                    "hi": "SAMPLE - 2.0 हेक्टेयर तक कृषि योग्य भूमि वाले छोटे एवं सीमांत किसान।",
                },
                "documents_note": {
                    "en": "SAMPLE - Land records must be verified by local revenue officer.",
                    "hi": "SAMPLE - भू-अभिलेखों का सत्यापन स्थानीय राजस्व अधिकारी द्वारा होना आवश्यक है।",
                },
                "last_verified": date(2026, 1, 1),
                "is_active": True,
                "need_slugs": ["farming"],
                "rules": [
                    {"field": "occupation", "operator": "eq", "value": "farmer", "rule_group": 0, "is_required": True, "review_status": "approved"},
                    {"field": "land_holding_hectares", "operator": "lte", "value": 2.0, "rule_group": 0, "is_required": True, "review_status": "approved"},
                ],
                "documents": [
                    {
                        "document_name": {"en": "SAMPLE - Land Holding Certificate", "hi": "SAMPLE - भू-अभिलेख प्रमाण पत्र"},
                        "where_to_obtain": {"en": "Tehsil Office", "hi": "तहसील कार्यालय"},
                        "is_mandatory": True,
                    }
                ],
            },
        ]

        for sd in schemes_data:
            scheme = session.execute(select(Scheme).where(Scheme.name == sd["name"])).scalar_one_or_none()
            if not scheme:
                scheme = Scheme(
                    name=sd["name"],
                    name_local=sd["name_local"],
                    ministry=sd["ministry"],
                    level=sd["level"],
                    state=sd["state"],
                    benefit_summary=sd["benefit_summary"],
                    source_url=sd["source_url"],
                    apply_url=sd.get("apply_url"),
                    eligibility_summary=sd.get("eligibility_summary"),
                    documents_note=sd.get("documents_note"),
                    benefit_amount_yearly=sd.get("benefit_amount_yearly"),
                    benefit_amount_verified=sd.get("benefit_amount_verified", False),
                    last_verified=sd["last_verified"],
                    is_active=sd["is_active"],
                )
                session.add(scheme)
                session.flush()
            else:
                scheme.name_local = sd["name_local"]
                scheme.ministry = sd["ministry"]
                scheme.level = sd["level"]
                scheme.state = sd["state"]
                scheme.benefit_summary = sd["benefit_summary"]
                scheme.source_url = sd["source_url"]
                scheme.apply_url = sd.get("apply_url")
                scheme.eligibility_summary = sd.get("eligibility_summary")
                scheme.documents_note = sd.get("documents_note")
                scheme.benefit_amount_yearly = sd.get("benefit_amount_yearly")
                scheme.benefit_amount_verified = sd.get("benefit_amount_verified", False)
                scheme.last_verified = sd["last_verified"]
                scheme.is_active = sd["is_active"]
                session.flush()

            # Associations
            for slug in sd["need_slugs"]:
                need = needs_by_slug[slug]
                link = session.execute(
                    select(SchemeNeed).where(SchemeNeed.scheme_id == scheme.id, SchemeNeed.need_id == need.id)
                ).scalar_one_or_none()
                if not link:
                    session.add(SchemeNeed(scheme_id=scheme.id, need_id=need.id))

            # Rules
            for rd in sd["rules"]:
                rule = session.execute(
                    select(SchemeRule).where(SchemeRule.scheme_id == scheme.id, SchemeRule.field == rd["field"])
                ).scalar_one_or_none()
                if not rule:
                    session.add(
                        SchemeRule(
                            scheme_id=scheme.id,
                            field=rd["field"],
                            operator=rd["operator"],
                            value=rd["value"],
                            rule_group=rd["rule_group"],
                            is_required=rd["is_required"],
                            review_status=rd["review_status"],
                        )
                    )
                else:
                    rule.operator = rd["operator"]
                    rule.value = rd["value"]
                    rule.rule_group = rd["rule_group"]
                    rule.is_required = rd["is_required"]
                    rule.review_status = rd["review_status"]

            # Documents
            for doc in sd["documents"]:
                doc_record = session.execute(
                    select(SchemeDocument).where(
                        SchemeDocument.scheme_id == scheme.id,
                        SchemeDocument.document_name["en"].astext == doc["document_name"]["en"],
                    )
                ).scalar_one_or_none()
                if not doc_record:
                    session.add(
                        SchemeDocument(
                            scheme_id=scheme.id,
                            document_name=doc["document_name"],
                            where_to_obtain=doc["where_to_obtain"],
                            is_mandatory=doc["is_mandatory"],
                        )
                    )

        # 3. Eight Questions
        questions_data = [
            {
                "profile_field": "age",
                "input_type": "number",
                "options": None,
                "validation": {"min": 0, "max": 120},
                "label": {"en": "SAMPLE - What is your age?", "hi": "SAMPLE - आपकी आयु क्या है?"},
                "help_text": {"en": "Enter completed years", "hi": "पूर्ण वर्ष दर्ज करें"},
            },
            {
                "profile_field": "state",
                "input_type": "state_picker",
                "options": None,
                "validation": None,
                "label": {"en": "SAMPLE - Which state do you live in?", "hi": "SAMPLE - आप किस राज्य में रहते हैं?"},
                "help_text": {"en": "Select your domicile state", "hi": "अपना मूल राज्य चुनें"},
            },
            {
                "profile_field": "annual_income",
                "input_type": "number",
                "options": None,
                "validation": {"min": 0},
                "label": {"en": "SAMPLE - What is your annual family income (in INR)?", "hi": "SAMPLE - आपकी वार्षिक पारिवारिक आय कितनी है?"},
                "help_text": {"en": "Approximate total yearly income", "hi": "अनुमानित कुल वार्षिक आय"},
            },
            {
                "profile_field": "category",
                "input_type": "single_choice",
                "options": ["GEN", "OBC", "SC", "ST"],
                "validation": None,
                "label": {"en": "SAMPLE - Select your social category", "hi": "SAMPLE - अपना सामाजिक वर्ग चुनें"},
                "help_text": None,
            },
            {
                "profile_field": "occupation",
                "input_type": "single_choice",
                "options": ["farmer", "student", "salaried", "self_employed", "unemployed", "other"],
                "validation": None,
                "label": {"en": "SAMPLE - What is your occupation?", "hi": "SAMPLE - आपका व्यवसाय क्या है?"},
                "help_text": None,
            },
            {
                "profile_field": "has_bpl_card",
                "input_type": "yes_no",
                "options": None,
                "validation": None,
                "label": {"en": "SAMPLE - Do you hold a BPL (Below Poverty Line) card?", "hi": "SAMPLE - क्या आपके पास बीपीएल कार्ड है?"},
                "help_text": None,
            },
            {
                "profile_field": "is_student",
                "input_type": "yes_no",
                "options": None,
                "validation": None,
                "label": {"en": "SAMPLE - Are you currently a student?", "hi": "SAMPLE - क्या आप वर्तमान में छात्र हैं?"},
                "help_text": None,
            },
            {
                "profile_field": "land_holding_hectares",
                "input_type": "number",
                "options": None,
                "validation": {"min": 0.0},
                "label": {"en": "SAMPLE - How many hectares of agricultural land do you own?", "hi": "SAMPLE - आपके पास कितने हेक्टेयर कृषि भूमि है?"},
                "help_text": None,
            },
        ]

        for qd in questions_data:
            q = session.execute(select(Question).where(Question.profile_field == qd["profile_field"])).scalar_one_or_none()
            if not q:
                q = Question(
                    profile_field=qd["profile_field"],
                    input_type=qd["input_type"],
                    options=qd["options"],
                    validation=qd["validation"],
                    label=qd["label"],
                    help_text=qd["help_text"],
                    version=1,
                )
                session.add(q)
            else:
                q.input_type = qd["input_type"]
                q.options = qd["options"]
                q.validation = qd["validation"]
                q.label = qd["label"]
                q.help_text = qd["help_text"]

        # 4. FAQs (8 SAMPLE FAQs in 3 categories)
        faqs_data = [
            {
                "category": "eligibility",
                "question": {"en": "SAMPLE - How does Yojana Saathi determine scheme eligibility?", "hi": "SAMPLE - योजना साथी पात्रता का निर्धारण कैसे करता है?"},
                "answer": {
                    "en": "SAMPLE - It evaluates user responses against gazetted tri-state logic rules (Eligible, Not Eligible, or Needs Info).",
                    "hi": "SAMPLE - यह सरकारी नियमों के आधार पर त्रि-स्तरीय तार्किक मूल्यांकन (पात्र, अपात्र अथवा अतिरिक्त जानकारी अपेक्षित) करता है।",
                },
                "is_sample": True,
            },
            {
                "category": "eligibility",
                "question": {"en": "SAMPLE - What happens if I answer 'I don't know' to a question?", "hi": "SAMPLE - यदि मैं किसी प्रश्न पर 'जानकारी नहीं है' चुनता हूँ तो क्या होगा?"},
                "answer": {
                    "en": "SAMPLE - The engine marks that criterion as Unknown, keeping the scheme in 'Requires Additional Details' rather than disqualifying you.",
                    "hi": "SAMPLE - प्रणाली उस शर्त को अज्ञात चिह्नित करती है जिससे योजना अपात्र होने के बजाय 'अतिरिक्त विवरण अपेक्षित' में रहती है।",
                },
                "is_sample": True,
            },
            {
                "category": "eligibility",
                "question": {"en": "SAMPLE - Can I check eligibility for state schemes if I live in a union territory?", "hi": "SAMPLE - क्या केंद्र शासित प्रदेश के निवासी राज्य योजनाओं की पात्रता देख सकते हैं?"},
                "answer": {
                    "en": "SAMPLE - Yes, the directory categorizes central programs open pan-India and state-specific benefits with residency rules.",
                    "hi": "SAMPLE - हाँ, निर्देशिका में अखिल भारतीय केंद्रीय योजनाएं तथा राज्य-विशिष्ट लाभ दोनों पृथक रूप से उपलब्ध हैं।",
                },
                "is_sample": True,
            },
            {
                "category": "documents",
                "question": {"en": "SAMPLE - Do I have to upload original documents to Yojana Saathi?", "hi": "SAMPLE - क्या योजना साथी पर मूल दस्तावेज़ अपलोड करने होते हैं?"},
                "answer": {
                    "en": "SAMPLE - No. Yojana Saathi never collects or stores personal documents; it only provides a consolidated checklist for your convenience.",
                    "hi": "SAMPLE - नहीं। योजना साथी कभी कोई दस्तावेज़ एकत्र या संग्रहित नहीं करता; यह केवल आपकी तैयारी हेतु समेकित सूची देता है।",
                },
                "is_sample": True,
            },
            {
                "category": "documents",
                "question": {"en": "SAMPLE - What should I do if my name spelling differs between Aadhaar and bank records?", "hi": "SAMPLE - यदि आधार और बैंक खाते में नाम की वर्तनी भिन्न हो तो क्या करें?"},
                "answer": {
                    "en": "SAMPLE - Correct the spelling at the nearest bank branch or Aadhaar Seva Kendra before applying to prevent DBT rejections.",
                    "hi": "SAMPLE - प्रत्यक्ष लाभ अंतरण (DBT) में रुकावट से बचने हेतु बैंक अथवा आधार केंद्र से नाम में सुधार कराएं।",
                },
                "is_sample": True,
            },
            {
                "category": "documents",
                "question": {"en": "SAMPLE - Can I export my personal document checklist as a PDF?", "hi": "SAMPLE - क्या मैं अपनी दस्तावेज़ चेकलिस्ट को पीडीएफ में डाउनलोड कर सकता हूँ?"},
                "answer": {
                    "en": "SAMPLE - Yes, you can generate and download an official summary PDF of all required documents with a single click.",
                    "hi": "SAMPLE - हाँ, आप एक क्लिक में सभी आवश्यक दस्तावेजों की समेकित पीडीएफ सूची डाउनलोड कर सकते हैं।",
                },
                "is_sample": True,
            },
            {
                "category": "application",
                "question": {"en": "SAMPLE - Does Yojana Saathi collect an application fee or charge commissions?", "hi": "SAMPLE - क्या योजना साथी कोई आवेदन शुल्क अथवा कमीशन लेता है?"},
                "answer": {
                    "en": "SAMPLE - Never. Yojana Saathi is an open public reference tool; all official scheme applications are submitted directly on government portals.",
                    "hi": "SAMPLE - बिल्कुल नहीं। योजना साथी पूर्णतः निःशुल्क सूचना सेवा है; सभी आवेदन आधिकारिक सरकारी वेबसाइटों पर ही होते हैं।",
                },
                "is_sample": True,
            },
            {
                "category": "application",
                "question": {"en": "SAMPLE - How can I verify that an external portal link is an authentic government website?", "hi": "SAMPLE - मैं कैसे सुनिश्चित करूँ कि बाहरी लिंक वास्तविक सरकारी पोर्टल का है?"},
                "answer": {
                    "en": "SAMPLE - Look for the '.gov.in' or '.nic.in' domain suffix. Yojana Saathi strictly enforces validated official government links.",
                    "hi": "SAMPLE - वेब पते में '.gov.in' अथवा '.nic.in' की पुष्टि करें। योजना साथी केवल प्रमाणित सरकारी पते ही प्रदान करता है।",
                },
                "is_sample": True,
            },
        ]

        seeded_faqs: list[FAQ] = []
        for fd in faqs_data:
            faq = session.execute(
                select(FAQ).where(
                    FAQ.category == fd["category"],
                    FAQ.question["en"].astext == fd["question"]["en"],
                )
            ).scalar_one_or_none()
            if not faq:
                faq = FAQ(
                    category=fd["category"],
                    question=fd["question"],
                    answer=fd["answer"],
                    is_sample=fd["is_sample"],
                )
                session.add(faq)
                session.flush()
            else:
                faq.question = fd["question"]
                faq.answer = fd["answer"]
                faq.is_sample = fd["is_sample"]
            seeded_faqs.append(faq)

        faq_ids_by_category = {
            "eligibility": [f.id for f in seeded_faqs if f.category == "eligibility"],
            "documents": [f.id for f in seeded_faqs if f.category == "documents"],
            "application": [f.id for f in seeded_faqs if f.category == "application"],
        }

        # 5. Service Guides (6 SAMPLE guides)
        guides_data = [
            {
                "slug": "income-certificate",
                "title": {"en": "SAMPLE - Income Certificate Issuance", "hi": "SAMPLE - आय प्रमाण पत्र जारी करना"},
                "summary": {
                    "en": "Official state protocol to obtain an annual household income certificate from the revenue department.",
                    "hi": "राजस्व विभाग से वार्षिक पारिवारिक आय प्रमाण पत्र प्राप्त करने की सरकारी प्रक्रिया।",
                },
                "official_url": "https://example.gov.in/services/income",
                "last_verified": date(2026, 1, 15),
                "is_sample": True,
                "department": {"en": "Department of Revenue & District Administration", "hi": "राजस्व विभाग एवं जिला प्रशासन"},
                "audience_tags": [
                    {"en": "Students", "hi": "विद्यार्थी"},
                    {"en": "Job Applicants", "hi": "नौकरी आवेदक"},
                    {"en": "Low Income Households", "hi": "कम आय वर्ग"},
                ],
                "benefits": [
                    {"en": "Qualifies students and families for state scholarship quota allocations.", "hi": "छात्रों एवं परिवारों को सरकारी छात्रवृत्ति कोटा हेतु पात्र बनाता है।"},
                    {"en": "Mandatory prerequisite for subsidized food grain ration card category upgrades.", "hi": "रियायती राशन कार्ड श्रेणी में उन्नयन हेतु अनिवार्य प्रमाण पत्र।"},
                    {"en": "Enables fee concessions in government medical and professional degree colleges.", "hi": "सरकारी उच्च शिक्षण एवं चिकित्सा संस्थानों में शुल्क रियायत सुनिश्चित करता है।"},
                ],
                "eligibility": [
                    {"en": "Permanent resident of the issuing state with established local residency.", "hi": "संबंधित राज्य का स्थायी नागरिक होना आवश्यक है।"},
                    {"en": "Annual aggregate household income must not exceed state ceiling thresholds.", "hi": "परिवार की कुल वार्षिक आय राज्य द्वारा निर्धारित सीमा से अधिक न हो।"},
                    {"en": "Possession of verifiable revenue records or municipal ward address proof.", "hi": "मान्य राजस्व अभिलेख अथवा निकाय वार्ड पते का प्रमाण उपलब्ध हो।"},
                ],
                "rejection_reasons": [
                    {"en": "Mismatch between self-declared annual income and revenue inspector field inquiry report.", "hi": "स्वयं घोषित आय और क्षेत्रीय लेखपाल की जांच रिपोर्ट में अंतर होना।"},
                    {"en": "Illegible salary certificate or missing mandatory employer official stamp.", "hi": "अस्पष्ट वेतन प्रमाण पत्र अथवा नियोक्ता की आधिकारिक मुहर न होना।"},
                    {"en": "Expired supporting tenancy proofs or incomplete family lineage roster.", "hi": "पुराने/अमान्य निवास प्रमाण अथवा परिवार के सदस्यों का अपूर्ण विवरण।"},
                ],
                "faq_ids": faq_ids_by_category["documents"][:2] + faq_ids_by_category["application"][:1],
                "steps": [
                    {
                        "step_number": 1,
                        "title": {"en": "Collect Income Slips or Self-Declaration", "hi": "आय पर्ची अथवा स्वघोषणा पत्र संकलित करें"},
                        "description": {"en": "Assemble salary slips, agricultural revenue receipts, or notarized income affidavit.", "hi": "वेतन पर्ची, कृषि राजस्व रसीद या नोटरी द्वारा सत्यापित आय शपथ पत्र तैयार करें।"},
                    },
                    {
                        "step_number": 2,
                        "title": {"en": "Visit State e-District Portal or CSC", "hi": "राज्य ई-डिस्ट्रिक्ट पोर्टल अथवा सीएससी केंद्र पर जाएं"},
                        "description": {"en": "Log into the designated state citizen portal or present records at an authorized center.", "hi": "राज्य नागरिक सेवा पोर्टल पर लॉगिन करें अथवा जन सेवा केंद्र पर प्रपत्र प्रस्तुत करें।"},
                    },
                    {
                        "step_number": 3,
                        "title": {"en": "Submit Application and Fee", "hi": "आवेदन पत्र व निर्धारित शुल्क जमा करें"},
                        "description": {"en": "Fill applicant particulars, upload identity proofs, and pay statutory processing charges.", "hi": "आवेदक का विवरण भरें, प्रमाण पत्र अपलोड करें और वैधानिक सेवा शुल्क जमा करें।"},
                    },
                    {
                        "step_number": 4,
                        "title": {"en": "Revenue Field Verification", "hi": "राजस्व लेखपाल द्वारा स्थलीय सत्यापन"},
                        "description": {"en": "Local revenue inspector / lekhpal verifies the declaration with municipal or village records.", "hi": "क्षेत्रीय लेखपाल अथवा राजस्व निरीक्षक द्वारा आय की पुष्टि की जाती है।"},
                    },
                    {
                        "step_number": 5,
                        "title": {"en": "Download Digitally Signed Certificate", "hi": "डिजिटली हस्ताक्षरित प्रमाण पत्र डाउनलोड करें"},
                        "description": {"en": "Upon Tehsildar approval, download the digitally signed certificate with QR code.", "hi": "तहसीलदार के अनुमोदनोपरांत क्यूआर कोड युक्त प्रमाण पत्र पोर्टल से डाउनलोड करें।"},
                    },
                ],
                "documents": [
                    {"name": {"en": "Aadhaar Card", "hi": "आधार कार्ड"}, "description": {"en": "Identity and address proof", "hi": "पहचान व पते का प्रमाण"}, "is_mandatory": True},
                    {"name": {"en": "Salary Slip / Land Revenue Receipt", "hi": "वेतन पर्ची / खतौनी रसीद"}, "description": {"en": "Income evidence", "hi": "आय का साक्ष्य"}, "is_mandatory": True},
                    {"name": {"en": "Passport Size Photograph", "hi": "पासपोर्ट साइज फोटो"}, "description": {"en": "Recent color photograph", "hi": "हाल की रंगीन फोटो"}, "is_mandatory": True},
                    {"name": {"en": "Ration Card", "hi": "राशन कार्ड"}, "description": {"en": "Household family record", "hi": "पारिवारिक अभिलेख"}, "is_mandatory": False},
                ],
            },
            {
                "slug": "caste-certificate",
                "title": {"en": "SAMPLE - Caste Certificate Issuance", "hi": "SAMPLE - जाति प्रमाण पत्र जारी करना"},
                "summary": {
                    "en": "Procedure to verify SC, ST, or OBC status through competent state district magistrate offices.",
                    "hi": "सक्षम जिला दंडाधिकारी कार्यालय द्वारा अनुसूचित जाति, जनजाति या पिछड़े वर्ग के प्रमाण पत्र की प्रक्रिया।",
                },
                "official_url": "https://example.gov.in/services/caste",
                "last_verified": date(2026, 1, 15),
                "is_sample": True,
                "department": {"en": "Department of Social Welfare & Empowerment", "hi": "समाज कल्याण एवं अधिकारिता विभाग"},
                "audience_tags": [
                    {"en": "Reserved Categories", "hi": "आरक्षित वर्ग"},
                    {"en": "Students", "hi": "छात्र"},
                    {"en": "Civil Service Aspirants", "hi": "प्रतियोगी छात्र"},
                ],
                "benefits": [
                    {"en": "Access to reserved quotas in educational institutions and public civil recruitments.", "hi": "शैक्षणिक संस्थानों एवं सरकारी नियुक्तियों में आरक्षित श्रेणियों का लाभ।"},
                    {"en": "Eligibility for affirmative development grants, coaching stipends, and hostels.", "hi": "विशेष विकास अनुदान, निःशुल्क कोचिंग एवं छात्रावास सुविधा की पात्रता।"},
                    {"en": "Special concessional interest rates under state financial development corporations.", "hi": "राज्य अनुसूचित जाति/जनजाति वित्त निगमों के माध्यम से रियायती ऋण।"},
                ],
                "eligibility": [
                    {"en": "Belonging to notified Scheduled Caste, Scheduled Tribe, or Other Backward Classes.", "hi": "अधिसूचित अनुसूचित जाति, जनजाति अथवा अन्य पिछड़े वर्ग से संबंधित होना।"},
                    {"en": "Direct biological lineage establishing permanent paternal caste status.", "hi": "पिता के वंश से प्रमाणित प्रत्यक्ष पैतृक जाति पृष्ठभूमि।"},
                    {"en": "Fulfillment of non-creamy layer criteria for OBC category applicants.", "hi": "ओबीसी वर्ग हेतु नॉन-क्रीमी लेयर नियमों का पालन।"},
                ],
                "rejection_reasons": [
                    {"en": "Submission of maternal caste documents instead of gazetted paternal lineage records.", "hi": "पिता के पुश्तैनी अभिलेख के स्थान पर मातृ पक्ष के प्रमाण पत्र प्रस्तुत करना।"},
                    {"en": "Applying under state schedule without verifying central notification equivalence.", "hi": "केंद्रीय और राज्य अधिसूचनाओं के अंतर की जांच किए बिना आवेदन करना।"},
                    {"en": "Spelling inconsistencies in caste sub-category nomenclature across educational files.", "hi": "शैक्षणिक दस्तावेजों में उपजाति के नाम की वर्तनी में विसंगति होना।"},
                ],
                "faq_ids": faq_ids_by_category["eligibility"][:2],
                "steps": [
                    {
                        "step_number": 1,
                        "title": {"en": "Identify Applicable Category", "hi": "सटीक जाति वर्ग का चयन"},
                        "description": {"en": "Confirm your caste appears on the gazetted state or central welfare schedule.", "hi": "जांचें कि आपकी जाति राज्य अथवा केंद्र की अधिकृत सूची में दर्ज है।"},
                    },
                    {
                        "step_number": 2,
                        "title": {"en": "Gather Paternal Lineage Proof", "hi": "पैतृक वंश प्रमाण एकत्र करें"},
                        "description": {"en": "Produce father's or grandfather's primary school certificate or land record showing caste.", "hi": "पिता अथवा दादा के विद्यालय अभिलेख या भूमि दस्तावेज जिसमें जाति उल्लिखित हो।"},
                    },
                    {
                        "step_number": 3,
                        "title": {"en": "File Online Registration", "hi": "ऑनलाइन पंजीकरण पूर्ण करें"},
                        "description": {"en": "Fill state e-District caste issuance form and upload lineage proofs.", "hi": "राज्य ई-डिस्ट्रिक्ट पोर्टल पर आवेदन पत्र भरें और साक्ष्य अपलोड करें।"},
                    },
                    {
                        "step_number": 4,
                        "title": {"en": "Tehsil Inquiry & Approval", "hi": "तहसील स्तर पर जांच व अनुमोदन"},
                        "description": {"en": "The sub-divisional magistrate office reviews lineage and issues sanction.", "hi": "उपजिलाधिकारी कार्यालय द्वारा अभिलेखों की जांच उपरांत स्वीकृति दी जाती है।"},
                    },
                ],
                "documents": [
                    {"name": {"en": "Paternal Caste Proof", "hi": "पैतृक जाति प्रमाण"}, "description": {"en": "Father's certificate or ancestral record", "hi": "पिता का प्रमाण पत्र या पुश्तैनी अभिलेख"}, "is_mandatory": True},
                    {"name": {"en": "Aadhaar Card", "hi": "आधार कार्ड"}, "description": {"en": "Applicant UIDAI identity", "hi": "आवेदक का पहचान पत्र"}, "is_mandatory": True},
                    {"name": {"en": "Self-Declaration Affidavit", "hi": "स्वप्रमाणित शपथ पत्र"}, "description": {"en": "Standard state notary format", "hi": "मानक प्रारूप शपथ पत्र"}, "is_mandatory": True},
                ],
            },
            {
                "slug": "domicile-certificate",
                "title": {"en": "SAMPLE - Domicile / Residence Certificate", "hi": "SAMPLE - मूल निवास प्रमाण पत्र"},
                "summary": {
                    "en": "Official documentation establishing permanent residence in a state or Union Territory.",
                    "hi": "किसी राज्य अथवा केंद्र शासित प्रदेश में स्थायी निवास प्रमाणित करने वाला आधिकारिक दस्तावेज़।",
                },
                "official_url": "https://example.gov.in/services/domicile",
                "last_verified": date(2026, 1, 15),
                "is_sample": True,
                "department": {"en": "Home & Revenue Administration", "hi": "गृह एवं राजस्व प्रशासन"},
                "audience_tags": [
                    {"en": "Residents", "hi": "स्थानीय निवासी"},
                    {"en": "Students", "hi": "विद्यार्थी"},
                ],
                "benefits": [
                    {"en": "Validates local domicile quota rights for state universities and colleges.", "hi": "राज्य विश्वविद्यालयों में स्थानीय निवास कोटा सीटों की पात्रता सुनिश्चित करता है।"},
                    {"en": "Fulfills territorial jurisdiction prerequisites for state government recruitments.", "hi": "राज्य लोक सेवा आयोग एवं अधीनस्थ सेवा भर्ती हेतु निवास की शर्त पूर्ण करता है।"},
                    {"en": "Enables enrollment into resident-exclusive citizen assistance programs.", "hi": "केवल राज्य निवासियों के लिए संचालित योजनाओं में आवेदन का अधिकार देता है।"},
                ],
                "eligibility": [
                    {"en": "Continuous physical residence in the state for the prescribed statutory timeframe.", "hi": "राज्य में निर्धारित न्यूनतम अवधि (साधारणतः 3 से 15 वर्ष) तक निरंतर निवास।"},
                    {"en": "Owner of ancestral land, immovable property, or uninterrupted local schooling history.", "hi": "राज्य में पैतृक संपत्ति, अचल संपत्ति अथवा निरंतर स्कूली शिक्षा का साक्ष्य।"},
                ],
                "rejection_reasons": [
                    {"en": "Gaps in electricity utility billing records or continuous academic transcripts.", "hi": "विद्युत बिलों अथवा निरंतर स्कूल अध्ययन प्रमाण में वर्षवार अंतराल होना।"},
                    {"en": "Unnotarized residency affidavit or non-compliant magistrate declaration format.", "hi": "शपथ पत्र का नोटरी द्वारा विधिवत सत्यापित न होना।"},
                    {"en": "Simultaneous claim of permanent residential rights across multiple states.", "hi": "एक से अधिक राज्यों में एक साथ स्थायी निवास का दावा करना।"},
                ],
                "faq_ids": faq_ids_by_category["eligibility"][-1:] + faq_ids_by_category["documents"][:1],
                "steps": [
                    {
                        "step_number": 1,
                        "title": {"en": "Check State Residency Tenancy Rule", "hi": "राज्य निवास अवधि की जांच करें"},
                        "description": {"en": "Verify minimum continuous living duration (typically 3 to 15 years as per state rules).", "hi": "राज्य नियमानुसार न्यूनतम निवास अवधि (प्रायः 3 से 15 वर्ष) की पुष्टि करें।"},
                    },
                    {
                        "step_number": 2,
                        "title": {"en": "Gather Electricity Bills or School Records", "hi": "बिजली बिल अथवा शैक्षणिक अभिलेख जुटाएं"},
                        "description": {"en": "Procure utility bills, municipal tax receipts, or continuous school marksheets.", "hi": "विद्युत बिल, गृहकर रसीद या निरंतर स्कूल प्रमाणपत्र एकत्र करें।"},
                    },
                    {
                        "step_number": 3,
                        "title": {"en": "Submit Application at Revenue Center", "hi": "राजस्व केंद्र पर आवेदन जमा करें"},
                        "description": {"en": "Apply through the district revenue portal or citizen facilitation kiosk.", "hi": "जिला राजस्व पोर्टल या जन सुविधा केंद्र के माध्यम से आवेदन करें।"},
                    },
                    {
                        "step_number": 4,
                        "title": {"en": "Verification and Collection", "hi": "सत्यापन एवं प्रमाण पत्र प्राप्ति"},
                        "description": {"en": "Download digital domicile certificate once verified by the executive magistrate.", "hi": "कार्यपालक मजिस्ट्रेट द्वारा सत्यापन उपरांत डिजिटल प्रमाण पत्र डाउनलोड करें।"},
                    },
                ],
                "documents": [
                    {"name": {"en": "Proof of Continuous Residence", "hi": "निरंतर निवास का प्रमाण"}, "description": {"en": "Utility bill, rent agreement, or school TC", "hi": "बिजली बिल अथवा स्कूल स्थानांतरण प्रमाण पत्र"}, "is_mandatory": True},
                    {"name": {"en": "Voter ID / Aadhaar", "hi": "मतदाता पहचान पत्र / आधार"}, "description": {"en": "Current residential identity", "hi": "वर्तमान पते का पहचान पत्र"}, "is_mandatory": True},
                    {"name": {"en": "Affidavit of Domicile", "hi": "निवास शपथ पत्र"}, "description": {"en": "Notarized residence declaration", "hi": "शपथ आयुक्त द्वारा सत्यापित"}, "is_mandatory": True},
                ],
            },
            {
                "slug": "aadhaar-update",
                "title": {"en": "SAMPLE - Aadhaar Information Update", "hi": "SAMPLE - आधार विवरण अद्यतन"},
                "summary": {
                    "en": "UIDAI procedure for demographic corrections, address change, and biometric refresh.",
                    "hi": "यूआईडीएआई के अंतर्गत नाम, पता संशोधन तथा बायोमेट्रिक नवीनीकरण की आधिकारिक प्रक्रिया।",
                },
                "official_url": "https://example.gov.in/services/aadhaar",
                "last_verified": date(2026, 1, 15),
                "is_sample": True,
                "department": {"en": "Unique Identification Authority of India (UIDAI)", "hi": "भारतीय विशिष्ट पहचान प्राधिकरण (UIDAI)"},
                "audience_tags": [
                    {"en": "All Citizens", "hi": "समस्त नागरिक"},
                    {"en": "DBT Beneficiaries", "hi": "डीबीटी लाभार्थी"},
                ],
                "benefits": [
                    {"en": "Seamless authentication for Direct Benefit Transfer (DBT) central welfare deposits.", "hi": "डीबीटी सरकारी अनुदान सीधे बैंक खाते में प्राप्त करने हेतु निर्बाध सत्यापन।"},
                    {"en": "Instant paperless e-KYC compliance for bank accounts, SIM cards, and registrations.", "hi": "बैंक खातों, सिम कार्ड और सरकारी सेवाओं हेतु त्वरित पेपरलेस ई-केवाईसी।"},
                    {"en": "Accurate cross-linkage with PAN cards and income tax filing records.", "hi": "पैन कार्ड तथा आयकर विवरणियों के साथ सटीक लिंकिंग सुनिश्चित होना।"},
                ],
                "eligibility": [
                    {"en": "Existing valid 12-digit UID holder issued by UIDAI.", "hi": "यूआईडीएआई द्वारा पूर्व में जारी वैध 12-अंकीय आधार संख्या धारक।"},
                    {"en": "Availability of valid proof of address or biometric presence for demographic updates.", "hi": "अद्यतन हेतु अधिकृत पते का प्रमाण अथवा केंद्र पर बायोमेट्रिक उपस्थिति।"},
                ],
                "rejection_reasons": [
                    {"en": "Address proof scanned image is blurry, cropped, or lacks visible registrar stamps.", "hi": "पते के प्रमाण पत्र की स्कैन प्रति अस्पष्ट, कटी हुई या बिना मुहर की होना।"},
                    {"en": "Name mismatch between submitted identity paper and UID database spelling.", "hi": "दस्तावेज़ में नाम की वर्तनी और आधार रिकॉर्ड में अंतर होना।"},
                    {"en": "Attempting online biometric updates which legally mandate in-person Seva Kendra visits.", "hi": "बायोमेट्रिक बदलाव का ऑनलाइन प्रयास करना जो कि केवल केंद्र पर संभव है।"},
                ],
                "faq_ids": [f.id for f in seeded_faqs if "Aadhaar" in f.question.get("en", "") or "documents" in f.category],
                "steps": [
                    {
                        "step_number": 1,
                        "title": {"en": "Identify Modification Type", "hi": "संशोधन का प्रकार चुनें"},
                        "description": {"en": "Determine if your update requires online self-service (address) or enrollment center visit (biometrics/mobile).", "hi": "जांचें कि क्या केवल पता बदलना है (ऑनलाइन) या बायोमेट्रिक/मोबाइल (आधार केंद्र)।"},
                    },
                    {
                        "step_number": 2,
                        "title": {"en": "Book an Appointment or Use MyAadhaar", "hi": "माई-आधार पर स्लॉट बुक करें"},
                        "description": {"en": "Login with your Aadhaar and OTP at the official UIDAI portal.", "hi": "यूआईडीएआई पोर्टल पर आधार नंबर और ओटीपी द्वारा लॉगिन करें।"},
                    },
                    {
                        "step_number": 3,
                        "title": {"en": "Upload Valid Supporting Proof", "hi": "सत्यापित प्रमाण पत्र अपलोड करें"},
                        "description": {"en": "Attach approved Proof of Identity (PoI) or Proof of Address (PoA) document scan.", "hi": "अधिकृत पहचान अथवा पते के प्रमाण पत्र की प्रति संलग्न करें।"},
                    },
                    {
                        "step_number": 4,
                        "title": {"en": "Track Update Request Number (URN)", "hi": "यूआरएन नंबर से स्थिति ट्रैक करें"},
                        "description": {"en": "Save the 14-digit URN to check verification progress within 7 to 15 working days.", "hi": "14 अंकों की यूआरएन संख्या सुरक्षित रखें और पोर्टल पर स्थिति देखें।"},
                    },
                ],
                "documents": [
                    {"name": {"en": "Valid Proof of Address (PoA)", "hi": "मान्य पते का प्रमाण"}, "description": {"en": "Passport, voter ID, bank passbook, or electricity bill", "hi": "पासपोर्ट, मतदाता पत्र, बैंक पासबुक या बिजली बिल"}, "is_mandatory": True},
                    {"name": {"en": "Existing Aadhaar Number", "hi": "मौजूदा आधार संख्या"}, "description": {"en": "Active 12-digit UID", "hi": "सक्रिय 12-अंकीय आधार"}, "is_mandatory": True},
                ],
            },
            {
                "slug": "pan-card",
                "title": {"en": "SAMPLE - PAN Card Application / Correction", "hi": "SAMPLE - पैन कार्ड आवेदन अथवा सुधार"},
                "summary": {
                    "en": "Income Tax Department protocol for allocating a 10-digit Permanent Account Number.",
                    "hi": "आयकर विभाग द्वारा 10-अंकीय स्थायी खाता संख्या (PAN) आवंटन की मानक प्रक्रिया।",
                },
                "official_url": "https://example.gov.in/services/pan",
                "last_verified": date(2026, 1, 15),
                "is_sample": True,
                "department": {"en": "Income Tax Department, Ministry of Finance", "hi": "आयकर विभाग, वित्त मंत्रालय"},
                "audience_tags": [
                    {"en": "Taxpayers", "hi": "करदाता"},
                    {"en": "Professionals", "hi": "पेशेवर एवं युवा"},
                ],
                "benefits": [
                    {"en": "Essential 10-digit tax identity for opening bank savings and demat accounts.", "hi": "बैंक बचत खाता एवं डीमैट खाता खोलने हेतु अनिवार्य कर पहचान पत्र।"},
                    {"en": "Prevents higher tax deduction (TDS) brackets on interest and professional incomes.", "hi": "ब्याज एवं व्यावसायिक आय पर उच्च टीडीएस कटौती से बचाव।"},
                    {"en": "Serves as an authorized photo identification card recognized across India.", "hi": "अखिल भारतीय स्तर पर मान्य आधिकारिक फोटो पहचान पत्र के रूप में उपयोगी।"},
                ],
                "eligibility": [
                    {"en": "Any individual taxpayer, sole proprietor, or entity generating taxable Indian revenue.", "hi": "कोई भी भारतीय नागरिक, व्यक्ति अथवा कर योग्य आय अर्जित करने वाली संस्था।"},
                    {"en": "Possession of an active mobile-linked Aadhaar card for instant digital allotment.", "hi": "तत्काल आवंटन हेतु आधार कार्ड से पंजीकृत सक्रिय मोबाइल नंबर होना आवश्यक।"},
                ],
                "rejection_reasons": [
                    {"en": "Name or date of birth mismatch between input form and linked Aadhaar database.", "hi": "आवेदन फॉर्म और आधार डेटा में नाम अथवा जन्मतिथि का मेल न खाना।"},
                    {"en": "Applying for a duplicate card instead of using the reprint/correction facility.", "hi": "दूसरा पैन कार्ड बनवाने का प्रयास करना जबकि केवल सुधार या पुनः मुद्रण अपेक्षित हो।"},
                ],
                "faq_ids": faq_ids_by_category["application"][:2],
                "steps": [
                    {
                        "step_number": 1,
                        "title": {"en": "Select Form 49A or Instant e-PAN", "hi": "प्रपत्र 49A अथवा इंस्टेंट ई-पैन का चयन"},
                        "description": {"en": "Choose Instant e-PAN via Aadhaar e-KYC or standard Form 49A for physical card delivery.", "hi": "आधार ई-केवाईसी द्वारा तत्काल ई-पैन अथवा भौतिक कार्ड हेतु फॉर्म 49A चुनें।"},
                    },
                    {
                        "step_number": 2,
                        "title": {"en": "Submit Demographics & Father's Name", "hi": "व्यक्तिगत विवरण व पिता का नाम दर्ज करें"},
                        "description": {"en": "Enter name, birth date, parent details, and communication address accurately.", "hi": "नाम, जन्म तिथि और पत्राचार का पता सावधानीपूर्वक भरें।"},
                    },
                    {
                        "step_number": 3,
                        "title": {"en": "Perform Aadhaar Paperless e-KYC", "hi": "आधार आधारित पेपरलेस ई-केवाईसी"},
                        "description": {"en": "Authenticate instantly using OTP sent to Aadhaar-linked registered mobile.", "hi": "आधार पंजीकृत मोबाइल नंबर पर आए ओटीपी द्वारा तत्काल सत्यापन करें।"},
                    },
                    {
                        "step_number": 4,
                        "title": {"en": "Receive e-PAN and Physical Card Delivery", "hi": "ई-पैन प्राप्ति व कार्ड वितरण"},
                        "description": {"en": "Instant e-PAN PDF arrives by email; laminated card dispatches to residential address.", "hi": "डिजिटल पैन पीडीएफ ईमेल पर प्राप्त होता है तथा कार्ड पते पर भेजा जाता है।"},
                    },
                ],
                "documents": [
                    {"name": {"en": "Aadhaar Card", "hi": "आधार कार्ड"}, "description": {"en": "Sufficient for PoI, PoA, and Date of Birth in e-KYC", "hi": "ई-केवाईसी में पहचान, पता व जन्मतिथि हेतु पर्याप्त"}, "is_mandatory": True},
                ],
            },
            {
                "slug": "scholarships",
                "title": {"en": "SAMPLE - Central Sector Scholarship Application", "hi": "SAMPLE - केंद्रीय छात्रवृत्ति आवेदन"},
                "summary": {
                    "en": "National Scholarship Portal (NSP) process for pre-matric, post-matric, and merit-cum-means awards.",
                    "hi": "राष्ट्रीय छात्रवृत्ति पोर्टल (NSP) पर प्री-मैट्रिक, पोस्ट-मैट्रिक व मेरिट छात्रवृत्ति की प्रक्रिया।",
                },
                "official_url": "https://example.gov.in/services/scholarships",
                "last_verified": date(2026, 1, 15),
                "is_sample": True,
                "department": {"en": "Ministry of Education & Ministry of Social Justice", "hi": "शिक्षा मंत्रालय एवं सामाजिक न्याय मंत्रालय"},
                "audience_tags": [
                    {"en": "Students", "hi": "विद्यार्थी"},
                    {"en": "Undergraduates", "hi": "स्नातक छात्र"},
                    {"en": "Postgraduates", "hi": "स्नातकोत्तर छात्र"},
                ],
                "benefits": [
                    {"en": "Full or partial reimbursement of tuition, examination, and laboratory fees.", "hi": "शिक्षण, परीक्षा एवं प्रयोगशाला शुल्क की पूर्ण अथवा आंशिक प्रतिपूर्ति।"},
                    {"en": "Monthly maintenance allowances deposited straight to student bank accounts.", "hi": "विद्यार्थी के व्यक्तिगत खाते में मासिक रखरखाव भत्ते का सीधा अंतरण।"},
                    {"en": "Merit commendations enhancing future higher studies and fellowship prospects.", "hi": "उच्च शिक्षा एवं शोध अध्येताओं हेतु शैक्षणिक प्रोफाइल में गुणवत्ता संवर्धन।"},
                ],
                "eligibility": [
                    {"en": "Enrolled regular student in recognized school, college, or accredited university.", "hi": "मान्यता प्राप्त विद्यालय, कॉलेज अथवा विश्वविद्यालय में नियमित नामांकित विद्यार्थी।"},
                    {"en": "Satisfying minimum academic cutoff percentages in previous qualifying examinations.", "hi": "पूर्व परीक्षा में न्यूनतम निर्धारित अंक प्रतिशत प्राप्त किया हो।"},
                    {"en": "Family annual gross income within scholarship program guidelines.", "hi": "परिवार की सकल वार्षिक आय योजना की निर्धारित सीमा के भीतर हो।"},
                ],
                "rejection_reasons": [
                    {"en": "Bank account is not active, closed, or lacking Aadhaar Direct Benefit Transfer seeding.", "hi": "बैंक खाता निष्क्रिय होना अथवा आधार डीबीटी से लिंक न होना।"},
                    {"en": "Failure to obtain timely institutional nodal officer verification on the NSP portal.", "hi": "संस्थान के नोडल अधिकारी द्वारा पोर्टल पर समय रहते सत्यापन न किया जाना।"},
                    {"en": "Submitting duplicate applications under multiple centrally funded scholarships simultaneously.", "hi": "एक ही शैक्षणिक सत्र में एक से अधिक केंद्रीय छात्रवृत्तियों हेतु दोहरा आवेदन।"},
                ],
                "faq_ids": faq_ids_by_category["eligibility"][:1] + faq_ids_by_category["documents"][:2],
                "steps": [
                    {
                        "step_number": 1,
                        "title": {"en": "Complete One-Time Registration (OTR)", "hi": "वन-टाइम रजिस्ट्रेशन (OTR) पूर्ण करें"},
                        "description": {"en": "Register biometric Aadhaar face-auth on NSP to create an OTR profile reference.", "hi": "एनएसपी पोर्टल पर आधार आधारित चेहरा प्रमाणीकरण द्वारा ओटीआर बनाएं।"},
                    },
                    {
                        "step_number": 2,
                        "title": {"en": "Select Eligible Scheme Category", "hi": "पात्र छात्रवृत्ति योजना का चयन"},
                        "description": {"en": "Filter scholarship schemes based on education level, category, and household income.", "hi": "कक्षा, जाति वर्ग व पारिवारिक आय के आधार पर उपयुक्त योजना चुनें।"},
                    },
                    {
                        "step_number": 3,
                        "title": {"en": "Submit Institute & Previous Academic Marks", "hi": "संस्थान कोड व पूर्व परीक्षा अंक दर्ज करें"},
                        "description": {"en": "Provide AISHE institute code, enrollment roll number, and qualifying marksheet.", "hi": "संस्थान का अधिकृत कोड, अनुक्रमांक और पिछली कक्षा की अंकतालिका संलग्न करें।"},
                    },
                    {
                        "step_number": 4,
                        "title": {"en": "Institute Level Verification", "hi": "संस्थान स्तर पर सत्यापन"},
                        "description": {"en": "Nodal officer of school or college verifies the bonafide status of student.", "hi": "विद्यालय अथवा महाविद्यालय के नोडल अधिकारी द्वारा छात्र के विवरण की पुष्टि की जाती है।"},
                    },
                    {
                        "step_number": 5,
                        "title": {"en": "Direct Benefit Transfer (DBT) to Student Account", "hi": "छात्र के खाते में प्रत्यक्ष लाभ अंतरण"},
                        "description": {"en": "Approved scholarship disburses straight to student's Aadhaar-linked bank account.", "hi": "स्वीकृत छात्रवृत्ति राशि सीधे विद्यार्थी के आधार-लिंक्ड बैंक खाते में भेजी जाती है।"},
                    },
                ],
                "documents": [
                    {"name": {"en": "Previous Year Marksheet", "hi": "गत वर्ष की अंकतालिका"}, "description": {"en": "Attested marksheet copy", "hi": "प्रमाणित अंकतालिका प्रति"}, "is_mandatory": True},
                    {"name": {"en": "Bonafide Student Certificate", "hi": "संस्थान अध्ययनरत प्रमाण पत्र"}, "description": {"en": "Issued by educational institution", "hi": "विद्यालय द्वारा जारी प्रमाणपत्र"}, "is_mandatory": True},
                    {"name": {"en": "Valid Income Certificate", "hi": "सक्षम आय प्रमाण पत्र"}, "description": {"en": "Annual family income certificate", "hi": "परिवार का वैध आय प्रमाण पत्र"}, "is_mandatory": True},
                    {"name": {"en": "Fee Receipt", "hi": "शुल्क रसीद"}, "description": {"en": "Current academic year fee receipt", "hi": "वर्तमान सत्र की शुल्क जमा रसीद"}, "is_mandatory": False},
                ],
            },
        ]

        for gd in guides_data:
            guide = session.execute(select(Guide).where(Guide.slug == gd["slug"])).scalar_one_or_none()
            if not guide:
                guide = Guide(
                    slug=gd["slug"],
                    title=gd["title"],
                    summary=gd["summary"],
                    official_url=gd["official_url"],
                    last_verified=gd["last_verified"],
                    is_sample=gd["is_sample"],
                    steps=gd["steps"],
                    documents=gd["documents"],
                    benefits=gd.get("benefits"),
                    eligibility=gd.get("eligibility"),
                    rejection_reasons=gd.get("rejection_reasons"),
                    audience_tags=gd.get("audience_tags"),
                    department=gd.get("department"),
                    faq_ids=gd.get("faq_ids"),
                )
                session.add(guide)
            else:
                guide.title = gd["title"]
                guide.summary = gd["summary"]
                guide.official_url = gd["official_url"]
                guide.last_verified = gd["last_verified"]
                guide.is_sample = gd["is_sample"]
                guide.steps = gd["steps"]
                guide.documents = gd["documents"]
                guide.benefits = gd.get("benefits")
                guide.eligibility = gd.get("eligibility")
                guide.rejection_reasons = gd.get("rejection_reasons")
                guide.audience_tags = gd.get("audience_tags")
                guide.department = gd.get("department")
                guide.faq_ids = gd.get("faq_ids")

        session.commit()
        print("Dev seed completed successfully.")
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


if __name__ == "__main__":
    seed()

