"""Seed 18 schemes and updated needs into the database.

Idempotent: safe to run multiple times.
"""
from __future__ import annotations

import csv
from datetime import datetime
from pathlib import Path
import sys
from typing import Any
from urllib.parse import urlparse

# Ensure backend directory is in sys.path
ROOT_DIR = Path(__file__).resolve().parent.parent
BACKEND_DIR = ROOT_DIR / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from sqlalchemy import select  # noqa: E402
from app.db.session import SessionLocal  # noqa: E402
from app.models.base import Need, Scheme, SchemeDocument, SchemeNeed  # noqa: E402

DATA_RAW_DIR = ROOT_DIR / "data" / "raw_pdfs"
SOURCES_CSV = DATA_RAW_DIR / "sources.csv"

SCHEME_NEED_MAP = {
    "pm-kisan": "farming",
    "pmjay": "health",
    "pmay-g": "housing",
    "pmay-u": "housing",
    "ujjwala": "housing",
    "pm-ujjwala": "housing",
    "pmgkay": "food",
    "apy": "pension",
    "atal-pension": "pension",
    "pmmvy": "women",
    "mgnrega": "employment",
    "pm-svanidhi": "employment",
    "kanya-sumangala": "women",
    "krishak-durghatna": "farming",
    "up-old-age-pension": "pension",
    "up-widow-pension": "pension",
    "up-divyang-pension": "pension",
    "up-samuhik-vivah": "marriage",
    "up-abhyudaya": "education",
    "up-yuva-swarozgar": "employment",
}

SCHEME_ELIGIBILITY_SUMMARY: dict[str, dict[str, list[str]]] = {
    "pm-kisan": {
        "en": [
            "Must own cultivable land (any size)",
            "Must be an Indian farmer family",
            "Aadhaar eKYC mandatory",
            "Not an income tax payer",
            "Not a government employee or elected representative",
        ],
        "hi": [
            "कृषि योग्य भूमि का स्वामित्व होना चाहिए",
            "भारतीय किसान परिवार होना चाहिए",
            "आधार ईकेवाईसी अनिवार्य है",
            "आयकर दाता नहीं होना चाहिए",
            "सरकारी कर्मचारी या जनप्रतिनिधि नहीं होना चाहिए",
        ],
    },
    "pmjay": {
        "en": [
            "Family must be in SECC 2011 beneficiary database",
            "OR all senior citizens aged 70 and above qualify automatically",
            "No separate enrollment needed — eligibility is list-based",
            "Check eligibility at beneficiary.nha.gov.in",
        ],
        "hi": [
            "परिवार एसईसीसी 2011 लाभार्थी सूची में होना चाहिए",
            "OR 70 वर्ष से अधिक सभी वरिष्ठ नागरिक स्वतः पात्र हैं",
            "अलग नामांकन की आवश्यकता नहीं",
            "beneficiary.nha.gov.in पर पात्रता जांचें",
        ],
    },
    "pmay-g": {
        "en": [
            "Household must be houseless or living in kutcha house",
            "Must be in SECC 2011 or Awaas+ 2018 survey data",
            "No existing pucca house anywhere in India",
            "Monthly income below Rs 15,000",
            "Not a government employee or income tax payer",
        ],
        "hi": [
            "परिवार बेघर हो या कच्चे मकान में रहता हो",
            "एसईसीसी 2011 या आवास+ 2018 सर्वे में होना चाहिए",
            "देश में कहीं भी पक्का मकान नहीं होना चाहिए",
            "मासिक आय 15,000 रुपये से कम हो",
            "सरकारी कर्मचारी या आयकर दाता नहीं होना चाहिए",
        ],
    },
    "pmay-u": {
        "en": [
            "Indian citizen",
            "Annual household income below Rs 18 lakh (varies by category: EWS/LIG/MIG)",
            "No pucca house in applicant or spouse name anywhere in India",
            "First-time home buyer",
        ],
        "hi": [
            "भारतीय नागरिक",
            "वार्षिक पारिवारिक आय 18 लाख से कम (श्रेणी अनुसार)",
            "आवेदक या पति-पत्नी के नाम पक्का मकान नहीं",
            "पहली बार घर खरीदने वाला",
        ],
    },
    "ujjwala": {
        "en": [
            "Adult woman from BPL (Below Poverty Line) household",
            "Must not already have an LPG connection in the household",
            "Must have a valid BPL ration card",
            "Resident of rural area preferred (urban also eligible in some states)",
        ],
        "hi": [
            "बीपीएल परिवार की वयस्क महिला",
            "परिवार में पहले से एलपीजी कनेक्शन न हो",
            "वैध बीपीएल राशन कार्ड होना चाहिए",
            "ग्रामीण क्षेत्र निवासी को प्राथमिकता",
        ],
    },
    "pm-ujjwala": {
        "en": [
            "Adult woman from BPL (Below Poverty Line) household",
            "Must not already have an LPG connection in the household",
            "Must have a valid BPL ration card",
            "Resident of rural area preferred (urban also eligible in some states)",
        ],
        "hi": [
            "बीपीएल परिवार की वयस्क महिला",
            "परिवार में पहले से एलपीजी कनेक्शन न हो",
            "वैध बीपीएल राशन कार्ड होना चाहिए",
            "ग्रामीण क्षेत्र निवासी को प्राथमिकता",
        ],
    },
    "pmgkay": {
        "en": [
            "Must have a valid NFSA ration card (PHH or AAY)",
            "Covers all NFSA beneficiaries — no separate application needed",
            "5 kg free grain per person per month",
        ],
        "hi": [
            "वैध एनएफएसए राशन कार्ड होना चाहिए",
            "सभी एनएफएसए लाभार्थी पात्र हैं",
            "प्रति व्यक्ति प्रति माह 5 किलो मुफ्त अनाज",
        ],
    },
    "apy": {
        "en": [
            "Indian citizen aged 18 to 40 years",
            "Must have a savings bank account",
            "Not an income tax payer",
            "Not covered under any statutory social security scheme",
        ],
        "hi": [
            "18 से 40 वर्ष के भारतीय नागरिक",
            "बचत बैंक खाता होना चाहिए",
            "आयकर दाता नहीं होना चाहिए",
            "किसी वैधानिक सामाजिक सुरक्षा योजना में नहीं",
        ],
    },
    "atal-pension": {
        "en": [
            "Indian citizen aged 18 to 40 years",
            "Must have a savings bank account",
            "Not an income tax payer",
            "Not covered under any statutory social security scheme",
        ],
        "hi": [
            "18 से 40 वर्ष के भारतीय नागरिक",
            "बचत बैंक खाता होना चाहिए",
            "आयकर दाता नहीं होना चाहिए",
            "किसी वैधानिक सामाजिक सुरक्षा योजना में नहीं",
        ],
    },
    "pmmvy": {
        "en": [
            "Pregnant woman or lactating mother",
            "First living child only",
            "Age 19 years or above",
            "Not a government employee (central or state)",
        ],
        "hi": [
            "गर्भवती या स्तनपान कराने वाली महिला",
            "केवल पहले जीवित बच्चे के लिए",
            "आयु 19 वर्ष या अधिक",
            "सरकारी कर्मचारी नहीं होनी चाहिए",
        ],
    },
    "mgnrega": {
        "en": [
            "Adult member (18+ years) of a rural household",
            "Must have a job card issued by the Gram Panchayat",
            "Willing to do unskilled manual work",
            "No income limit — open to all rural adults",
        ],
        "hi": [
            "ग्रामीण परिवार का वयस्क सदस्य (18+ वर्ष)",
            "ग्राम पंचायत द्वारा जारी जॉब कार्ड होना चाहिए",
            "अकुशल श्रम करने के लिए तैयार हो",
            "कोई आय सीमा नहीं",
        ],
    },
    "pm-svanidhi": {
        "en": [
            "Street vendor who was vending before March 24, 2020",
            "Must have a Certificate of Vending or Letter of Recommendation from ULB",
            "Age 18 years or above",
            "Indian citizen",
        ],
        "hi": [
            "24 मार्च 2020 से पहले से रेहड़ी-पटरी वाला",
            "ULB से वेंडिंग प्रमाण पत्र या अनुशंसा पत्र हो",
            "आयु 18 वर्ष या अधिक",
            "भारतीय नागरिक",
        ],
    },
    "kanya-sumangala": {
        "en": [
            "Resident of Uttar Pradesh",
            "Annual family income below Rs 3 lakh",
            "Benefit for maximum 2 daughters per family",
            "Girl must be born after April 1, 2019 for new applicants",
        ],
        "hi": [
            "उत्तर प्रदेश का निवासी",
            "वार्षिक पारिवारिक आय 3 लाख से कम",
            "अधिकतम 2 बेटियों को लाभ",
            "1 अप्रैल 2019 के बाद जन्मी बालिका के लिए",
        ],
    },
    "krishak-durghatna": {
        "en": [
            "Farmer of Uttar Pradesh aged 18 to 70 years",
            "Death or disability must be due to accident",
            "Family must report within 45 days of accident",
            "Must have agricultural land in UP",
        ],
        "hi": [
            "उत्तर प्रदेश का 18 से 70 वर्ष के बीच का किसान",
            "मृत्यु या विकलांगता दुर्घटना के कारण हो",
            "दुर्घटना के 45 दिन के भीतर सूचना दें",
            "उत्तर प्रदेश में कृषि भूमि होनी चाहिए",
        ],
    },
    "up-old-age-pension": {
        "en": [
            "Permanent resident of Uttar Pradesh",
            "Age 60 years or above",
            "Annual family income: rural up to Rs 46,080 / urban up to Rs 56,460",
            "Not receiving any other government pension",
        ],
        "hi": [
            "उत्तर प्रदेश का स्थायी निवासी",
            "आयु 60 वर्ष या अधिक",
            "वार्षिक पारिवारिक आय: ग्रामीण 46,080 / शहरी 56,460 रुपये तक",
            "किसी अन्य सरकारी पेंशन का लाभ न ले रहे हों",
        ],
    },
    "up-widow-pension": {
        "en": [
            "Widow resident of Uttar Pradesh",
            "Age 18 years or above",
            "Annual family income below Rs 2 lakh",
            "Not remarried",
        ],
        "hi": [
            "उत्तर प्रदेश की विधवा निवासी",
            "आयु 18 वर्ष या अधिक",
            "वार्षिक पारिवारिक आय 2 लाख से कम",
            "पुनर्विवाह नहीं किया हो",
        ],
    },
    "up-divyang-pension": {
        "en": [
            "Resident of Uttar Pradesh",
            "Minimum 40% disability certified by government doctor",
            "Age 18 years or above",
            "Annual family income: rural up to Rs 46,080 / urban up to Rs 56,460",
        ],
        "hi": [
            "उत्तर प्रदेश का निवासी",
            "सरकारी चिकित्सक द्वारा न्यूनतम 40% विकलांगता प्रमाणित",
            "आयु 18 वर्ष या अधिक",
            "वार्षिक पारिवारिक आय: ग्रामीण 46,080 / शहरी 56,460 रुपये तक",
        ],
    },
    "up-samuhik-vivah": {
        "en": [
            "Resident of Uttar Pradesh",
            "Girl must be 18 years or above, boy 21 years or above",
            "Annual family income below Rs 2 lakh",
            "Marriage must be registered under the mass marriage scheme",
        ],
        "hi": [
            "उत्तर प्रदेश का निवासी",
            "लड़की 18 वर्ष या अधिक, लड़का 21 वर्ष या अधिक",
            "वार्षिक पारिवारिक आय 2 लाख से कम",
            "सामूहिक विवाह योजना में पंजीकरण जरूरी",
        ],
    },
    "up-abhyudaya": {
        "en": [
            "Resident of Uttar Pradesh",
            "Student preparing for UPSC / PCS / NDA / CDS / JEE / NEET or other competitive exams",
            "No income limit — free for all UP residents",
            "Must register on the Abhyudaya portal",
        ],
        "hi": [
            "उत्तर प्रदेश का निवासी",
            "UPSC/PCS/NDA/CDS/JEE/NEET या अन्य प्रतियोगी परीक्षाओं की तैयारी",
            "कोई आय सीमा नहीं",
            "अभ्युदय पोर्टल पर पंजीकरण जरूरी",
        ],
    },
    "up-yuva-swarozgar": {
        "en": [
            "Resident of Uttar Pradesh",
            "Age 18 to 40 years",
            "Minimum education: Class 8 pass",
            "Annual family income below Rs 2 lakh",
            "No existing government job",
        ],
        "hi": [
            "उत्तर प्रदेश का निवासी",
            "आयु 18 से 40 वर्ष",
            "न्यूनतम शिक्षा: 8वीं पास",
            "वार्षिक पारिवारिक आय 2 लाख से कम",
            "कोई सरकारी नौकरी नहीं",
        ],
    },
}

SCHEME_DOCUMENTS: dict[str, list[dict[str, Any]]] = {
    "pm-kisan": [
        {"name": {"en": "Aadhaar Card", "hi": "आधार कार्ड"}, "where_to_obtain": {"en": "UIDAI", "hi": "यूआईडीएआई"}, "is_mandatory": True},
        {"name": {"en": "Land Records/Khasra", "hi": "भू-अभिलेख/खसरा"}, "where_to_obtain": {"en": "Tehsil", "hi": "तहसील"}, "is_mandatory": True},
        {"name": {"en": "Bank Passbook", "hi": "बैंक पासबुक"}, "where_to_obtain": {"en": "Bank", "hi": "बैंक शाखा"}, "is_mandatory": True},
        {"name": {"en": "Mobile linked to Aadhaar", "hi": "आधार से लिंक मोबाइल नंबर"}, "where_to_obtain": {"en": "Aadhaar Seva Kendra", "hi": "आधार सेवा केंद्र"}, "is_mandatory": True},
    ],
    "pmjay": [
        {"name": {"en": "Ration Card BPL/PHH", "hi": "बीपीएल/पीएचएच राशन कार्ड"}, "where_to_obtain": {"en": "Food Dept", "hi": "खाद्य विभाग"}, "is_mandatory": True},
        {"name": {"en": "Aadhaar Card", "hi": "आधार कार्ड"}, "where_to_obtain": {"en": "UIDAI", "hi": "यूआईडीएआई"}, "is_mandatory": True},
        {"name": {"en": "Mobile Number", "hi": "मोबाइल नंबर"}, "where_to_obtain": {"en": "CSC or hospital", "hi": "सीएससी या अस्पताल"}, "is_mandatory": True},
    ],
    "pmay-g": [
        {"name": {"en": "Aadhaar Card", "hi": "आधार कार्ड"}, "where_to_obtain": {"en": "UIDAI", "hi": "यूआईडीएआई"}, "is_mandatory": True},
        {"name": {"en": "SECC/Awaas+ Registration", "hi": "एसईसीसी/आवास+ पंजीकरण"}, "where_to_obtain": {"en": "Gram Panchayat", "hi": "ग्राम पंचायत"}, "is_mandatory": True},
        {"name": {"en": "Bank Passbook", "hi": "बैंक पासबुक"}, "where_to_obtain": {"en": "Bank", "hi": "बैंक शाखा"}, "is_mandatory": True},
        {"name": {"en": "Job Card MGNREGA", "hi": "मनरेगा जॉब कार्ड"}, "where_to_obtain": {"en": "Gram Panchayat", "hi": "ग्राम पंचायत"}, "is_mandatory": False},
    ],
    "pmay-u": [
        {"name": {"en": "Aadhaar Card", "hi": "आधार कार्ड"}, "where_to_obtain": {"en": "UIDAI", "hi": "यूआईडीएआई"}, "is_mandatory": True},
        {"name": {"en": "Income Certificate", "hi": "आय प्रमाण पत्र"}, "where_to_obtain": {"en": "Tehsil", "hi": "तहसील"}, "is_mandatory": True},
        {"name": {"en": "Bank Passbook", "hi": "बैंक पासबुक"}, "where_to_obtain": {"en": "Bank", "hi": "बैंक शाखा"}, "is_mandatory": True},
        {"name": {"en": "Property documents if any", "hi": "संपत्ति के दस्तावेज (यदि कोई हो)"}, "where_to_obtain": {"en": "Sub-Registrar", "hi": "उप-पंजीयक कार्यालय"}, "is_mandatory": False},
    ],
    "ujjwala": [
        {"name": {"en": "Aadhaar Card", "hi": "आधार कार्ड"}, "where_to_obtain": {"en": "UIDAI", "hi": "यूआईडीएआई"}, "is_mandatory": True},
        {"name": {"en": "BPL Ration Card", "hi": "बीपीएल राशन कार्ड"}, "where_to_obtain": {"en": "Food Dept", "hi": "खाद्य विभाग"}, "is_mandatory": True},
        {"name": {"en": "Bank Passbook", "hi": "बैंक पासबुक"}, "where_to_obtain": {"en": "Bank", "hi": "बैंक शाखा"}, "is_mandatory": True},
        {"name": {"en": "Passport Photo", "hi": "पासपोर्ट फोटो"}, "where_to_obtain": {"en": "Studio", "hi": "फोटो स्टूडियो"}, "is_mandatory": True},
    ],
    "pm-ujjwala": [
        {"name": {"en": "Aadhaar Card", "hi": "आधार कार्ड"}, "where_to_obtain": {"en": "UIDAI", "hi": "यूआईडीएआई"}, "is_mandatory": True},
        {"name": {"en": "BPL Ration Card", "hi": "बीपीएल राशन कार्ड"}, "where_to_obtain": {"en": "Food Dept", "hi": "खाद्य विभाग"}, "is_mandatory": True},
        {"name": {"en": "Bank Passbook", "hi": "बैंक पासबुक"}, "where_to_obtain": {"en": "Bank", "hi": "बैंक शाखा"}, "is_mandatory": True},
        {"name": {"en": "Passport Photo", "hi": "पासपोर्ट फोटो"}, "where_to_obtain": {"en": "Studio", "hi": "फोटो स्टूडियो"}, "is_mandatory": True},
    ],
    "pmgkay": [
        {"name": {"en": "NFSA Ration Card", "hi": "एनएफएसए राशन कार्ड"}, "where_to_obtain": {"en": "Food Dept", "hi": "खाद्य विभाग"}, "is_mandatory": True},
    ],
    "apy": [
        {"name": {"en": "Aadhaar Card", "hi": "आधार कार्ड"}, "where_to_obtain": {"en": "UIDAI", "hi": "यूआईडीएआई"}, "is_mandatory": True},
        {"name": {"en": "Savings Bank Account details", "hi": "बचत बैंक खाता विवरण"}, "where_to_obtain": {"en": "Bank", "hi": "बैंक शाखा"}, "is_mandatory": True},
        {"name": {"en": "Mobile Number linked to Aadhaar", "hi": "आधार से लिंक मोबाइल नंबर"}, "where_to_obtain": {"en": "Bank", "hi": "बैंक शाखा"}, "is_mandatory": True},
    ],
    "atal-pension": [
        {"name": {"en": "Aadhaar Card", "hi": "आधार कार्ड"}, "where_to_obtain": {"en": "UIDAI", "hi": "यूआईडीएआई"}, "is_mandatory": True},
        {"name": {"en": "Savings Bank Account details", "hi": "बचत बैंक खाता विवरण"}, "where_to_obtain": {"en": "Bank", "hi": "बैंक शाखा"}, "is_mandatory": True},
        {"name": {"en": "Mobile Number linked to Aadhaar", "hi": "आधार से लिंक मोबाइल नंबर"}, "where_to_obtain": {"en": "Bank", "hi": "बैंक शाखा"}, "is_mandatory": True},
    ],
    "pmmvy": [
        {"name": {"en": "Aadhaar Card", "hi": "आधार कार्ड"}, "where_to_obtain": {"en": "UIDAI", "hi": "यूआईडीएआई"}, "is_mandatory": True},
        {"name": {"en": "MCP Card", "hi": "एमसीपी कार्ड (मातृ एवं शिशु सुरक्षा कार्ड)"}, "where_to_obtain": {"en": "Government Hospital", "hi": "सरकारी अस्पताल"}, "is_mandatory": True},
        {"name": {"en": "Bank Passbook", "hi": "बैंक पासबुक"}, "where_to_obtain": {"en": "Bank", "hi": "बैंक शाखा"}, "is_mandatory": True},
        {"name": {"en": "Pregnancy registration proof", "hi": "गर्भावस्था पंजीकरण प्रमाण"}, "where_to_obtain": {"en": "ANM/ASHA", "hi": "एएनएम / आशा कार्यकर्ता"}, "is_mandatory": True},
    ],
    "mgnrega": [
        {"name": {"en": "Job Card", "hi": "जॉब कार्ड"}, "where_to_obtain": {"en": "Gram Panchayat", "hi": "ग्राम पंचायत"}, "is_mandatory": True},
        {"name": {"en": "Aadhaar Card", "hi": "आधार कार्ड"}, "where_to_obtain": {"en": "UIDAI", "hi": "यूआईडीएआई"}, "is_mandatory": True},
        {"name": {"en": "Bank Passbook", "hi": "बैंक पासबुक"}, "where_to_obtain": {"en": "Bank", "hi": "बैंक शाखा"}, "is_mandatory": True},
    ],
    "pm-svanidhi": [
        {"name": {"en": "Vending Certificate or LoR from ULB", "hi": "यूएलबी से वेंडिंग प्रमाण पत्र या अनुशंसा पत्र"}, "where_to_obtain": {"en": "Municipal Corporation", "hi": "नगर निगम / नगर पालिका"}, "is_mandatory": True},
        {"name": {"en": "Aadhaar Card", "hi": "आधार कार्ड"}, "where_to_obtain": {"en": "UIDAI", "hi": "यूआईडीएआई"}, "is_mandatory": True},
        {"name": {"en": "Bank Passbook", "hi": "बैंक पासबुक"}, "where_to_obtain": {"en": "Bank", "hi": "बैंक शाखा"}, "is_mandatory": True},
        {"name": {"en": "Passport Photo", "hi": "पासपोर्ट फोटो"}, "where_to_obtain": {"en": "Studio", "hi": "फोटो स्टूडियो"}, "is_mandatory": True},
    ],
    "kanya-sumangala": [
        {"name": {"en": "Aadhaar Card", "hi": "आधार कार्ड"}, "where_to_obtain": {"en": "UIDAI", "hi": "यूआईडीएआई"}, "is_mandatory": True},
        {"name": {"en": "Birth Certificate of girl child", "hi": "बालिका का जन्म प्रमाण पत्र"}, "where_to_obtain": {"en": "Gram Panchayat/Hospital", "hi": "ग्राम पंचायत / अस्पताल"}, "is_mandatory": True},
        {"name": {"en": "Income Certificate", "hi": "आय प्रमाण पत्र"}, "where_to_obtain": {"en": "Tehsil", "hi": "तहसील"}, "is_mandatory": True},
        {"name": {"en": "Bank Passbook", "hi": "बैंक पासबुक"}, "where_to_obtain": {"en": "Bank", "hi": "बैंक शाखा"}, "is_mandatory": True},
        {"name": {"en": "Residence Proof", "hi": "निवास प्रमाण पत्र"}, "where_to_obtain": {"en": "Gram Panchayat", "hi": "ग्राम पंचायत / सक्षम प्राधिकारी"}, "is_mandatory": True},
    ],
    "krishak-durghatna": [
        {"name": {"en": "Aadhaar Card", "hi": "आधार कार्ड"}, "where_to_obtain": {"en": "UIDAI", "hi": "यूआईडीएआई"}, "is_mandatory": True},
        {"name": {"en": "Land Records", "hi": "भू-अभिलेख"}, "where_to_obtain": {"en": "Tehsil", "hi": "तहसील"}, "is_mandatory": True},
        {"name": {"en": "FIR or accident report", "hi": "एफआईआर या दुर्घटना रिपोर्ट"}, "where_to_obtain": {"en": "Police Station", "hi": "संबंधित थाना"}, "is_mandatory": True},
        {"name": {"en": "Death/Disability Certificate", "hi": "मृत्यु / दिव्यांगता प्रमाण पत्र"}, "where_to_obtain": {"en": "CMO", "hi": "मुख्य चिकित्सा अधिकारी (CMO)"}, "is_mandatory": True},
        {"name": {"en": "Bank Passbook", "hi": "बैंक पासबुक"}, "where_to_obtain": {"en": "Bank", "hi": "बैंक शाखा"}, "is_mandatory": True},
    ],
    "up-old-age-pension": [
        {"name": {"en": "Aadhaar Card", "hi": "आधार कार्ड"}, "where_to_obtain": {"en": "UIDAI", "hi": "यूआईडीएआई"}, "is_mandatory": True},
        {"name": {"en": "Age Proof", "hi": "आयु प्रमाण पत्र"}, "where_to_obtain": {"en": "Tehsil", "hi": "तहसील"}, "is_mandatory": True},
        {"name": {"en": "Income Certificate", "hi": "आय प्रमाण पत्र"}, "where_to_obtain": {"en": "Tehsildar", "hi": "तहसीलदार कार्यालय"}, "is_mandatory": True},
        {"name": {"en": "Bank Passbook", "hi": "बैंक पासबुक"}, "where_to_obtain": {"en": "Bank", "hi": "बैंक शाखा"}, "is_mandatory": True},
        {"name": {"en": "Residence Proof", "hi": "निवास प्रमाण पत्र"}, "where_to_obtain": {"en": "Gram Panchayat", "hi": "ग्राम पंचायत"}, "is_mandatory": True},
    ],
    "up-widow-pension": [
        {"name": {"en": "Aadhaar Card", "hi": "आधार कार्ड"}, "where_to_obtain": {"en": "UIDAI", "hi": "यूआईडीएआई"}, "is_mandatory": True},
        {"name": {"en": "Husband Death Certificate", "hi": "पति का मृत्यु प्रमाण पत्र"}, "where_to_obtain": {"en": "Municipality/Gram Panchayat", "hi": "नगर पालिका / ग्राम पंचायत"}, "is_mandatory": True},
        {"name": {"en": "Income Certificate", "hi": "आय प्रमाण पत्र"}, "where_to_obtain": {"en": "Tehsildar", "hi": "तहसीलदार कार्यालय"}, "is_mandatory": True},
        {"name": {"en": "Bank Passbook", "hi": "बैंक पासबुक"}, "where_to_obtain": {"en": "Bank", "hi": "बैंक शाखा"}, "is_mandatory": True},
    ],
    "up-divyang-pension": [
        {"name": {"en": "Aadhaar Card", "hi": "आधार कार्ड"}, "where_to_obtain": {"en": "UIDAI", "hi": "यूआईडीएआई"}, "is_mandatory": True},
        {"name": {"en": "Disability Certificate 40%+", "hi": "दिव्यांगता प्रमाण पत्र (40%+)"}, "where_to_obtain": {"en": "CMO Office", "hi": "सीएमओ कार्यालय"}, "is_mandatory": True},
        {"name": {"en": "Income Certificate", "hi": "आय प्रमाण पत्र"}, "where_to_obtain": {"en": "Tehsildar", "hi": "तहसीलदार कार्यालय"}, "is_mandatory": True},
        {"name": {"en": "Bank Passbook", "hi": "बैंक पासबुक"}, "where_to_obtain": {"en": "Bank", "hi": "बैंक शाखा"}, "is_mandatory": True},
    ],
    "up-samuhik-vivah": [
        {"name": {"en": "Aadhaar Card of both", "hi": "वर एवं वधू दोनों का आधार कार्ड"}, "where_to_obtain": {"en": "UIDAI", "hi": "यूआईडीएआई"}, "is_mandatory": True},
        {"name": {"en": "Age Proof of both", "hi": "दोनों का आयु प्रमाण पत्र"}, "where_to_obtain": {"en": "School/Hospital", "hi": "विद्यालय / अस्पताल"}, "is_mandatory": True},
        {"name": {"en": "Income Certificate", "hi": "आय प्रमाण पत्र"}, "where_to_obtain": {"en": "Tehsildar", "hi": "तहसीलदार कार्यालय"}, "is_mandatory": True},
        {"name": {"en": "Passport Photos", "hi": "पासपोर्ट साइज फोटो"}, "where_to_obtain": {"en": "Studio", "hi": "फोटो स्टूडियो"}, "is_mandatory": True},
    ],
    "up-abhyudaya": [
        {"name": {"en": "Aadhaar Card", "hi": "आधार कार्ड"}, "where_to_obtain": {"en": "UIDAI", "hi": "यूआईडीएआई"}, "is_mandatory": True},
        {"name": {"en": "Domicile Certificate of UP", "hi": "उत्तर प्रदेश निवास प्रमाण पत्र"}, "where_to_obtain": {"en": "Tehsil", "hi": "तहसील"}, "is_mandatory": True},
        {"name": {"en": "Exam registration proof", "hi": "परीक्षा पंजीकरण प्रमाण"}, "where_to_obtain": {"en": "relevant board", "hi": "संबंधित परीक्षा बोर्ड"}, "is_mandatory": True},
        {"name": {"en": "Passport Photo", "hi": "पासपोर्ट फोटो"}, "where_to_obtain": {"en": "Studio", "hi": "फोटो स्टूडियो"}, "is_mandatory": True},
    ],
    "up-yuva-swarozgar": [
        {"name": {"en": "Aadhaar Card", "hi": "आधार कार्ड"}, "where_to_obtain": {"en": "UIDAI", "hi": "यूआईडीएआई"}, "is_mandatory": True},
        {"name": {"en": "Class 8 or higher marksheet", "hi": "कक्षा 8 या उच्चतर अंकतालिका"}, "where_to_obtain": {"en": "School", "hi": "विद्यालय / बोर्ड"}, "is_mandatory": True},
        {"name": {"en": "Income Certificate", "hi": "आय प्रमाण पत्र"}, "where_to_obtain": {"en": "Tehsildar", "hi": "तहसीलदार कार्यालय"}, "is_mandatory": True},
        {"name": {"en": "Bank Passbook", "hi": "बैंक पासबुक"}, "where_to_obtain": {"en": "Bank", "hi": "बैंक शाखा"}, "is_mandatory": True},
        {"name": {"en": "Project report or business plan", "hi": "परियोजना रिपोर्ट / व्यवसाय योजना"}, "where_to_obtain": {"en": "Self-prepared", "hi": "स्वयं तैयार"}, "is_mandatory": True},
    ],
}


def clean_gov_url(url: str | None) -> str | None:
    if not url or not url.strip():
        return None
    url = url.strip()
    try:
        parsed = urlparse(url)
        if parsed.scheme != "https":
            return None
        host = (parsed.hostname or "").lower()
        allowed_suffixes = (".gov.in", ".nic.in", ".gov")
        if host in ("gov.in", "nic.in", "gov") or any(host.endswith(s) for s in allowed_suffixes):
            return url
    except Exception:
        return None
    return None


def seed_needs(session) -> None:
    # 1. Update existing needs to remove SAMPLE - prefix
    existing_updates = {
        "health": {"en": "Healthcare & Medical", "hi": "स्वास्थ्य एवं चिकित्सा"},
        "education": {"en": "Education & Scholarships", "hi": "शिक्षा एवं छात्रवृत्ति"},
        "farming": {"en": "Agriculture & Farming", "hi": "कृषि एवं किसानी"},
    }
    for slug, lbl in existing_updates.items():
        need = session.execute(select(Need).where(Need.slug == slug)).scalar_one_or_none()
        if need:
            need.label = lbl

    # 2. Add 6 new needs
    new_needs = [
        {"slug": "pension", "icon": "shield", "label": {"en": "Pension & Social Security", "hi": "पेंशन एवं सामाजिक सुरक्षा"}},
        {"slug": "housing", "icon": "home", "label": {"en": "Housing", "hi": "आवास"}},
        {"slug": "employment", "icon": "briefcase", "label": {"en": "Employment & Business", "hi": "रोजगार एवं व्यवसाय"}},
        {"slug": "women", "icon": "heart", "label": {"en": "Women & Child", "hi": "महिला एवं बाल"}},
        {"slug": "food", "icon": "wheat", "label": {"en": "Food Security", "hi": "खाद्य सुरक्षा"}},
        {"slug": "marriage", "icon": "star", "label": {"en": "Marriage Support", "hi": "विवाह सहायता"}},
    ]
    for nd in new_needs:
        existing = session.execute(select(Need).where(Need.slug == nd["slug"])).scalar_one_or_none()
        if existing:
            existing.icon = nd["icon"]
            existing.label = nd["label"]
        else:
            session.add(Need(slug=nd["slug"], icon=nd["icon"], label=nd["label"]))

    session.commit()


def seed_schemes() -> None:
    session = SessionLocal()
    try:
        seed_needs(session)

        if not SOURCES_CSV.exists():
            print(f"Error: {SOURCES_CSV} not found.")
            sys.exit(1)

        with open(SOURCES_CSV, encoding="utf-8") as f:
            reader = csv.DictReader(f)
            rows = list(reader)

        seeded_schemes_count = 0
        need_links_count = 0

        for row in rows:
            scheme_name = row["scheme_name"].strip()
            level = row["level"].strip().lower()
            raw_state = row["state"].strip()
            state = None if raw_state in ("All", "all", "", None) else raw_state
            ministry = row["ministry"].strip()
            source_url = clean_gov_url(row["source_url"])
            apply_url = clean_gov_url(row["apply_url"])
            need_slug = row["need_slug"].strip()
            file_key = row["file"].replace(".pdf", "").strip()

            last_verified_dt = None
            if row.get("last_verified"):
                try:
                    last_verified_dt = datetime.strptime(row["last_verified"].strip(), "%Y-%m-%d").date()
                except Exception:
                    pass

            # Match on name
            stmt = select(Scheme).where(Scheme.name == scheme_name)
            scheme = session.execute(stmt).scalar_one_or_none()

            if not scheme:
                # Also check by need_slug if present
                scheme = session.execute(select(Scheme).where(Scheme.need_slug == need_slug)).scalar_one_or_none()

            if scheme:
                scheme.name = scheme_name
                scheme.level = level
                scheme.state = state
                scheme.ministry = ministry
                scheme.source_url = source_url
                scheme.apply_url = apply_url
                scheme.last_verified = last_verified_dt
                scheme.is_sample = False
                scheme.is_active = True
                scheme.need_slug = need_slug
                if not scheme.benefit_summary:
                    scheme.benefit_summary = {"en": "", "hi": ""}
            else:
                scheme = Scheme(
                    name=scheme_name,
                    name_local={"en": scheme_name, "hi": scheme_name},
                    level=level,
                    state=state,
                    ministry=ministry,
                    source_url=source_url,
                    apply_url=apply_url,
                    last_verified=last_verified_dt,
                    is_sample=False,
                    is_active=True,
                    need_slug=need_slug,
                    benefit_summary={"en": "", "hi": ""},
                )
                session.add(scheme)

            # Update eligibility_summary
            elig_data = (
                SCHEME_ELIGIBILITY_SUMMARY.get(file_key)
                or SCHEME_ELIGIBILITY_SUMMARY.get(need_slug)
            )
            if elig_data:
                scheme.eligibility_summary = elig_data

            session.flush()
            seeded_schemes_count += 1

            # Upsert scheme_documents
            doc_specs = (
                SCHEME_DOCUMENTS.get(file_key)
                or SCHEME_DOCUMENTS.get(need_slug)
                or []
            )
            if doc_specs:
                existing_docs = session.execute(
                    select(SchemeDocument).where(SchemeDocument.scheme_id == scheme.id)
                ).scalars().all()
                existing_by_en = {
                    (d.document_name.get("en") if isinstance(d.document_name, dict) else str(d.document_name)): d
                    for d in existing_docs
                }
                for doc_spec in doc_specs:
                    en_name = doc_spec["name"]["en"]
                    if en_name in existing_by_en:
                        target_doc = existing_by_en[en_name]
                        target_doc.document_name = doc_spec["name"]
                        target_doc.where_to_obtain = doc_spec["where_to_obtain"]
                        target_doc.is_mandatory = doc_spec["is_mandatory"]
                    else:
                        new_doc = SchemeDocument(
                            scheme_id=scheme.id,
                            document_name=doc_spec["name"],
                            where_to_obtain=doc_spec["where_to_obtain"],
                            is_mandatory=doc_spec["is_mandatory"],
                        )
                        session.add(new_doc)
                session.flush()

            # Link scheme to its need in scheme_needs
            target_need_slug = SCHEME_NEED_MAP.get(need_slug) or SCHEME_NEED_MAP.get(file_key)
            if target_need_slug:
                need = session.execute(select(Need).where(Need.slug == target_need_slug)).scalar_one_or_none()
                if need:
                    link_exists = session.execute(
                        select(SchemeNeed).where(SchemeNeed.scheme_id == scheme.id, SchemeNeed.need_id == need.id)
                    ).scalar_one_or_none()
                    if not link_exists:
                        session.add(SchemeNeed(scheme_id=scheme.id, need_id=need.id))
                        session.flush()

        session.commit()

        # Count total need links for these 18 schemes
        total_links = session.execute(select(SchemeNeed)).scalars().all()
        need_links_count = len(total_links)

        print(f"Seeded {seeded_schemes_count} schemes, {need_links_count} need links.")

    finally:
        session.close()


if __name__ == "__main__":
    seed_schemes()

