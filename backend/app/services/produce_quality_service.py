import logging
import re
import secrets
from datetime import date, datetime, timedelta, timezone
from typing import Any, Dict, List, Optional, Tuple
from xml.sax.saxutils import escape

from reportlab.graphics.barcode import qrencoder
from sqlalchemy import or_
from sqlalchemy.orm import Session

from backend.app.core.config import settings
from backend.app.models.models import MarketObservation, ProduceLot, UploadedDocument

logger = logging.getLogger("krishi_mitra.produce_quality")

SHARE_AUTHENTICITY_DISCLAIMER = (
    "QR code and share link provide access to this lot record only; "
    "they do not independently prove physical authenticity, food safety, or third-party certification."
)

MARKET_CONTEXT_DISCLAIMER = (
    "Market context only (AGMARKNET / Karnataka APMC): regional mandi prices reflect historical wholesale averages "
    "and are NOT proof of an individual lot's quality or grade."
)

EVIDENCE_LABELS = {
    "SELF_REPORTED": "Self-Reported by Farmer (Not Independently Inspected)",
    "DOCUMENT_SUPPORTED": "Self-Reported with Farmer-Uploaded Document (Not Independently Verified)",
    "INDEPENDENTLY_VERIFIED": "Independently Inspected / Verified",
    "VERIFIED": "Independently Inspected / Verified",
}

ALLOWED_SHARE_ORIGINS = {
    "https://agri-nexa-mu.vercel.app",
    "https://farmbridge-ai-mu.vercel.app",
    "https://farmbridge-ai.vercel.app",
    "http://localhost:5173",
    "http://127.0.0.1:5173",
}


def _opt(value: str, en: str, kn: str, hi: str) -> Dict[str, str]:
    return {"value": value, "label_en": en, "label_kn": kn, "label_hi": hi}


# Authoritative published grading standards for fresh fruits & vegetables in FarmBridge AI.
# Grounded in:
# 1. DMI / AGMARK Fruits and Vegetables Grading and Marking Rules, 2004 (G.S.R. 220, 2004-06-26;
#    amended through G.S.R. 480(E), 2024) — https://dmi.gov.in/GradesStandard.aspx
# 2. FAO/WHO Codex Alimentarius Standards — https://www.fao.org/fao-who-codexalimentarius/codex-texts/list-standards
COMMODITY_STANDARDS: Dict[str, Dict[str, Any]] = {
    "Tomato": {
        "commodity": "Tomato",
        "commodity_kn": "ಟೊಮೆಟೊ",
        "commodity_hi": "टमाटर",
        "commodity_type": "Vegetable",
        "standard_code": "AGMARK-FV-2004 / CXS 293-2008",
        "standard_title": "Fruits and Vegetables Grading and Marking Rules, 2004 (Tomatoes) & Codex Standard CXS 293-2008",
        "issuing_body": "Directorate of Marketing and Inspection (DMI), MoA&FW, Govt. of India; FAO/WHO Codex Alimentarius",
        "publication_date": "2004-06-26 (AGMARK G.S.R. 220) / 2008 (CXS 293-2008)",
        "last_amended_or_verified": "2024 (G.S.R. 480(E) Amendment) / Verified 2026-12-25",
        "source_url": "https://dmi.gov.in/GradesStandard.aspx",
        "secondary_source_url": "https://www.fao.org/fao-who-codexalimentarius/codex-texts/list-standards",
        "license_info": "Govt. of India Statutory Gazette Rules (DMI); Codex text © FAO/WHO (CC BY-NC-SA 3.0 IGO)",
        "notes_en": "Covers fresh commercial tomatoes (Round, Ribbed, Oblong, Cherry). Minimum equatorial diameter: 35 mm (Round/Ribbed), 30 mm (Oblong), 15 mm (Cherry).",
        "notes_kn": "ತಾಜಾ ಟೊಮೆಟೊ (ರೌಂಡ್, ರಿಬ್ಡ್, ಓಬ್ಲಾಂಗ್, ಚೆರಿ) ಗ್ರೇಡಿಂಗ್ ಮಾನದಂಡಗಳು. ಕನಿಷ್ಠ ವ್ಯಾಸ: 35 ಮಿಮೀ (ರೌಂಡ್/ರಿಬ್ಡ್), 30 ಮಿಮೀ (ಓಬ್ಲಾಂಗ್), 15 ಮಿಮೀ (ಚೆರಿ).",
        "notes_hi": "ताजा टमाटर (गोल, रिब्ड, ओब्लोंग, चेरी) ग्रेडिंग मानक। न्यूनतम व्यास: 35 मिमी (गोल/रिब्ड), 30 मिमी (ओब्लोंग), 15 मिमी (चेरी)।",
        "criteria": [
            {
                "key": "commercial_type",
                "label_en": "Commercial Type",
                "label_kn": "ವಾಣಿಜ್ಯ ಪ್ರಕಾರ",
                "label_hi": "वाणिज्यिक प्रकार",
                "input_type": "select",
                "options": [
                    _opt("round", "Round / Ribbed", "ರೌಂಡ್ / ರಿಬ್ಡ್", "गोल / रिब्ड"),
                    _opt("oblong", "Oblong / Elongated", "ಉದ್ದನೆಯ (ಓಬ್ಲಾಂಗ್)", "लंबा (ओब्लोंग)"),
                    _opt("cherry", "Cherry / Cocktail", "ಚೆರಿ ಟೊಮೆಟೊ", "चेरी टमाटर"),
                ],
                "required": True,
                "standard_clause_ref": "CXS 293-2008 Sec. 1 & 3 / AGMARK FV Rules 2004",
                "guidance_en": "Determines minimum equatorial diameter threshold (35 mm Round/Ribbed, 30 mm Oblong, 15 mm Cherry).",
                "guidance_kn": "ಕನಿಷ್ಠ ವ್ಯಾಸದ ಮಿತಿಯನ್ನು ನಿರ್ಧರಿಸುತ್ತದೆ (35 ಮಿಮೀ ರೌಂಡ್/ರಿಬ್ಡ್, 30 ಮಿಮೀ ಓಬ್ಲಾಂಗ್, 15 ಮಿಮೀ ಚೆರಿ).",
                "guidance_hi": "न्यूनतम व्यास सीमा तय करता है (गोल 35 मिमी, लंबा 30 मिमी, चेरी 15 मिमी)।",
            },
            {
                "key": "equatorial_diameter_mm",
                "label_en": "Typical Equatorial Diameter (mm)",
                "label_kn": "ಸರಾಸರಿ ವ್ಯಾಸ (ಮಿಮೀ)",
                "label_hi": "औसत व्यास (मिमी)",
                "input_type": "number",
                "unit": "mm",
                "min_value": 10.0,
                "max_value": 150.0,
                "required": True,
                "standard_clause_ref": "CXS 293-2008 Sec. 3 (Sizing Codes 1-8)",
                "guidance_en": "Maximum equatorial section diameter in millimeters (Size Codes: 30-35, 35-40, 40-47, 47-57, 57-67, 67-82, 82-102, 102+ mm).",
                "guidance_kn": "ಮಿಲಿಮೀಟರ್‌ಗಳಲ್ಲಿ ಹಣ್ಣಿನ ಗರಿಷ್ಠ ಅಡ್ಡ ವ್ಯಾಸ (ಸೈಜ್ ಕೋಡ್‌ಗಳು: 30-102+ ಮಿಮೀ).",
                "guidance_hi": "मिलीमीटर में फल का अधिकतम व्यास (साइज कोड: 30-102+ मिमी)।",
            },
            {
                "key": "firmness_soundness",
                "label_en": "Firmness & Soundness",
                "label_kn": "ಗಟ್ಟಿತನ ಮತ್ತು ಆರೋಗ್ಯಕರ ಸ್ಥಿತಿ",
                "label_hi": "मजबूती और स्वस्थ स्थिति",
                "input_type": "select",
                "options": [
                    _opt("firm_sound", "Firm, Sound & Characteristic", "ಗಟ್ಟಿ ಮತ್ತು ಆರೋಗ್ಯಕರ (Extra Class ಗುಣಮಟ್ಟ)", "मजबूत और उत्तम"),
                    _opt("reasonably_firm", "Reasonably Firm (Good Quality)", "ಸಾಧಾರಣ ಗಟ್ಟಿತನ (Class I / II)", "सामान्य मजबूत"),
                    _opt("soft_damaged", "Soft / Overripe / Bruised", "ಮೆತ್ತಗಾದ ಅಥವಾ ಹಾನಿಗೊಳಗಾದ", "नरम या क्षतिग्रस्त"),
                ],
                "required": True,
                "standard_clause_ref": "CXS 293-2008 Sec. 2.1-2.2 / AGMARK FV Rules 2004",
                "guidance_en": "Extra Class requires firm flesh; Class I/II must remain reasonably firm and transport-worthy.",
                "guidance_kn": "ಎಕ್ಸ್‌ಟ್ರಾ ಕ್ಲಾಸ್‌ಗೆ ಗಟ್ಟಿಯಾದ ತಿರುಳು ಅಗತ್ಯ; ಕ್ಲಾಸ್ I/II ಸಾಗಾಣಿಕೆಗೆ ಯೋಗ್ಯವಾಗಿರಬೇಕು.",
                "guidance_hi": "एक्स्ट्रा क्लास के लिए फल मजबूत होना आवश्यक है; क्लास I/II परिवहन योग्य होना चाहिए।",
            },
            {
                "key": "cracking_defects",
                "label_en": "Cracking, Green Backs & Surface Defects",
                "label_kn": "ಸೀಳುವಿಕೆ, ಹಸಿರು ಭಾಗ ಮತ್ತು ಮೇಲ್ಮೈ ದೋಷಗಳು",
                "label_hi": "दरारें, हरा भाग और सतही दोष",
                "input_type": "select",
                "options": [
                    _opt("none_superficial", "Free of cracks & green backs (negligible superficial marks)", "ಸೀಳುವಿಕೆ/ಹಸಿರು ಭಾಗವಿಲ್ಲ (Extra Class)", "कोई दरार या हरा भाग नहीं"),
                    _opt("slight_no_cracks", "Slight shape/color defects, no cracks or green backs", "ಸಣ್ಣ ಆಕಾರ/ಬಣ್ಣ ವ್ಯತ್ಯಾಸ, ಸೀಳುವಿಕೆ ಇಲ್ಲ (Class I)", "हल्का आकार/रंग अंतर, दरार नहीं"),
                    _opt("healed_cracks_3cm", "Minor defects or healed cracks <= 3 cm (no unhealed cracks)", "ಮಾಗಿದ ಸೀಳುವಿಕೆ <= 3 ಸೆಂ.ಮೀ (Class II)", "भरी हुई दरारें <= 3 सेमी"),
                    _opt("unhealed_or_rot", "Unhealed cracks, sunscald, or decay present", "ತೆರೆದ ಸೀಳುವಿಕೆ ಅಥವಾ ಕೊಳೆತವಿದೆ", "खुली दरारें या सड़न"),
                ],
                "required": True,
                "standard_clause_ref": "CXS 293-2008 Sec. 2.2 (Classification)",
                "guidance_en": "Unhealed cracks and decay disqualify produce from Extra, Class I, and Class II.",
                "guidance_kn": "ತೆರೆದ ಸೀಳುವಿಕೆ ಅಥವಾ ಕೊಳೆತವಿದ್ದರೆ ಶ್ರೇಣೀಕರಣಕ್ಕೆ ಅನರ್ಹವಾಗುತ್ತದೆ.",
                "guidance_hi": "खुली दरारें या सड़न होने पर मानक श्रेणी में शामिल नहीं किया जा सकता।",
            },
            {
                "key": "ripeness_stage",
                "label_en": "Ripeness / Color Uniformity",
                "label_kn": "ಹಣ್ಣಾಗುವಿಕೆ / ಬಣ್ಣದ ಏಕರೂಪತೆ",
                "label_hi": "पकने और रंग की एकरूपता",
                "input_type": "select",
                "options": [
                    _opt("mature_green", "Mature Green / Breaker", "ಬಲಿತ ಹಸಿರು / ಆರಂಭಿಕ ಬಣ್ಣ", "परिपक्व हरा / ब्रेकर"),
                    _opt("turning_pink", "Turning / Pink (Uniform)", "ತಿಳಿ ಗುಲಾಬಿ / ಕೆಂಪಾಗುತ್ತಿದೆ", "गुलाबी / पकता हुआ"),
                    _opt("red_ripe", "Light Red / Red Ripe (Uniform)", "ಸಂಪೂರ್ಣ ಕೆಂಪು (ಏಕರೂಪ)", "लाल पका हुआ (समान)"),
                    _opt("mixed", "Mixed Maturity Stages", "ಮಿಶ್ರ ಹಣ್ಣಾಗುವಿಕೆ", "मिश्रित पकाव"),
                ],
                "required": False,
                "standard_clause_ref": "CXS 293-2008 Sec. 5.1 (Uniformity)",
                "guidance_en": "Helps buyers assess transit window and local vs distant market suitability.",
                "guidance_kn": "ಸಾಗಾಣಿಕೆ ಅವಧಿ ಮತ್ತು ಮಾರುಕಟ್ಟೆ ಸೂಕ್ತತೆಯನ್ನು ಖರೀದಿದಾರರು ಅಂದಾಜಿಸಲು ಸಹಾಯವಾಗುತ್ತದೆ.",
                "guidance_hi": "खरीदारों को परिवहन अवधि और मंडी उपयुक्तता समझने में मदद करता है।",
            },
            {
                "key": "clean_pest_free",
                "label_en": "Clean, Whole & Practically Free of Pests/Foreign Moisture",
                "label_kn": "ಸ್ವಚ್ಛ, ಅಖಂಡ ಮತ್ತು ಕೀಟ/ಹೊರ ತೇವಾಂಶ ಮುಕ್ತ",
                "label_hi": "स्वच्छ, साबुत तथा कीट व बाहरी नमी से मुक्त",
                "input_type": "boolean",
                "required": True,
                "standard_clause_ref": "CXS 293-2008 Sec. 2.1 (Minimum Requirements)",
                "guidance_en": "Baseline minimum requirement under both AGMARK and Codex.",
                "guidance_kn": "ಅಗ್ಮಾರ್ಕ್ ಮತ್ತು ಕೋಡೆಕ್ಸ್ ಅಡಿಯಲ್ಲಿ ಕನಿಷ್ಠ ಮೂಲಭೂತ ಅವಶ್ಯಕತೆ.",
                "guidance_hi": "एगमार्क और कोडेक्स दोनों के अंतर्गत अनिवार्य न्यूनतम शर्त।",
            },
        ],
    },
    "Onion": {
        "commodity": "Onion",
        "commodity_kn": "ಈರುಳ್ಳಿ",
        "commodity_hi": "प्याज",
        "commodity_type": "Vegetable",
        "standard_code": "AGMARK-FV-2004 (Schedule XIX)",
        "standard_title": "Fruits and Vegetables Grading and Marking Rules, 2004 — Schedule XIX (Onions)",
        "issuing_body": "Directorate of Marketing and Inspection (DMI), MoA&FW, Govt. of India",
        "publication_date": "2004-06-26 (G.S.R. 220)",
        "last_amended_or_verified": "2024 (G.S.R. 480(E) Amendment) / Verified 2026-12-25",
        "source_url": "https://dmi.gov.in/GradesStandard.aspx",
        "secondary_source_url": None,
        "license_info": "Government of India Statutory Gazette Rules (DMI / MoA&FW)",
        "notes_en": "Schedule XIX covers Allium cepa bulbs. Bulbs must be firm, compact, unsprouted (no externally visible shoots), with trimmed neck and >= 10 mm equatorial diameter.",
        "notes_kn": "ಷೆಡ್ಯೂಲ್ XIX ಈರುಳ್ಳಿ ಮಾನದಂಡಗಳು: ಗಡ್ಡೆಗಳು ಗಟ್ಟಿ, ಸಾಂದ್ರವಾಗಿರಬೇಕು, ಮೊಳಕೆ ಒಡೆದಿರಬಾರದು ಮತ್ತು ಕನಿಷ್ಠ 10 ಮಿಮೀ ವ್ಯಾಸ ಹೊಂದಿರಬೇಕು.",
        "notes_hi": "अनुसूची XIX प्याज मानक: कंद सख्त, ठोस, अंकुरण रहित (बाहरी अंकुर नहीं) और न्यूनतम 10 मिमी व्यास के होने चाहिए।",
        "criteria": [
            {
                "key": "equatorial_diameter_mm",
                "label_en": "Equatorial Bulb Diameter (mm)",
                "label_kn": "ಈರುಳ್ಳಿ ಗಡ್ಡೆ ವ್ಯಾಸ (ಮಿಮೀ)",
                "label_hi": "प्याज का व्यास (मिमी)",
                "input_type": "number",
                "unit": "mm",
                "min_value": 5.0,
                "max_value": 150.0,
                "required": True,
                "standard_clause_ref": "AGMARK FV Rules 2004 Schedule XIX (Sizing)",
                "guidance_en": "Minimum 10 mm for standard grading; >= 40 mm typical for Extra/export lots.",
                "guidance_kn": "ಕನಿಷ್ಠ 10 ಮಿಮೀ ವ್ಯಾಸ; ರಫ್ತು/ಎಕ್ಸ್‌ಟ್ರಾ ದರ್ಜೆಗೆ ಸಾಮಾನ್ಯವಾಗಿ >= 40 ಮಿಮೀ.",
                "guidance_hi": "न्यूनतम 10 मिमी व्यास; एक्स्ट्रा/निर्यात ग्रेड के लिए सामान्यतः >= 40 मिमी।",
            },
            {
                "key": "bulb_firmness",
                "label_en": "Bulb Firmness & Compactness",
                "label_kn": "ಗಡ್ಡೆಯ ಗಟ್ಟಿತನ ಮತ್ತು ಸಾಂದ್ರತೆ",
                "label_hi": "कंद की मजबूती और ठोसपन",
                "input_type": "select",
                "options": [
                    _opt("firm_compact", "Firm, Compact & Well-Formed", "ಗಟ್ಟಿ ಮತ್ತು ಸಾಂದ್ರ (Extra Class)", "सख्त और सुडौल"),
                    _opt("moderately_firm", "Reasonably Firm (Minor Shape Variation)", "ಸಾಧಾರಣ ಗಟ್ಟಿತನ (Class I / II)", "सामान्य मजबूत"),
                    _opt("soft_spongy", "Soft / Spongy / Hollow", "ಮೆತ್ತಗಾದ ಅಥವಾ ಟೊಳ್ಳು", "नरम या स्पंजी"),
                ],
                "required": True,
                "standard_clause_ref": "AGMARK FV Rules 2004 Schedule XIX (Quality)",
                "guidance_en": "Firm, compact bulbs indicate proper curing and storage life.",
                "guidance_kn": "ಗಟ್ಟಿಯಾದ ಗಡ್ಡೆಗಳು ಉತ್ತಮ ಒಣಗಿಸುವಿಕೆ ಮತ್ತು ಸಂಗ್ರಹಣಾ ಸಾಮರ್ಥ್ಯವನ್ನು ಸೂಚಿಸುತ್ತವೆ.",
                "guidance_hi": "सख्त और ठोस कंद उचित क्योरिंग और भंडारण क्षमता को दर्शाते हैं।",
            },
            {
                "key": "sprouting_status",
                "label_en": "Sprouting / Shoot Growth",
                "label_kn": "ಮೊಳಕೆ ಸ್ಥಿತಿ",
                "label_hi": "अंकुरण की स्थिति",
                "input_type": "select",
                "options": [
                    _opt("unsprouted", "Unsprouted (No Visible External Shoots)", "ಮೊಳಕೆಯಿಲ್ಲದ ಗಡ್ಡೆಗಳು", "बिना अंकुरित (कोई बाहरी अंकुर नहीं)"),
                    _opt("visible_sprouts", "Externally Visible Sprouts Present", "ಮೊಳಕೆ ಕಾಣಿಸುತ್ತಿದೆ", "बाहरी अंकुर दिखाई दे रहे हैं"),
                ],
                "required": True,
                "standard_clause_ref": "AGMARK FV Rules 2004 Schedule XIX (Minimum Requirements)",
                "guidance_en": "Extra Class, Class I, and Class II require bulbs free of externally visible shoots.",
                "guidance_kn": "ಎಲ್ಲಾ ಪ್ರಮಾಣಿತ ದರ್ಜೆಗಳಿಗೆ ಬಾಹ್ಯ ಮೊಳಕೆ ಮುಕ್ತವಾಗಿರಬೇಕು.",
                "guidance_hi": "सभी मानक श्रेणियों में बाहरी अंकुर नहीं होने चाहिए।",
            },
            {
                "key": "skin_neck_condition",
                "label_en": "Outer Skin & Neck Condition",
                "label_kn": "ಹೊರ ಸಿಪ್ಪೆ ಮತ್ತು ಕುತ್ತಿಗೆ ಭಾಗದ ಸ್ಥಿತಿ",
                "label_hi": "बाहरी छिलका और गर्दन की स्थिति",
                "input_type": "select",
                "options": [
                    _opt("intact_trimmed", "Intact dry outer skin & cleanly trimmed neck", "ಸಂಪೂರ್ಣ ಒಣ ಸಿಪ್ಪೆ ಮತ್ತು ಕತ್ತರಿಸಿದ ಕುತ್ತಿಗೆ (Extra)", "साबुत सूखा छिलका और कटी गर्दन"),
                    _opt("minor_peeling", "Minor missing outer skin (<= 1/3 bulb surface)", "ಸ್ವಲ್ಪ ಸಿಪ್ಪೆ ತೆಗೆದಿರುವುದು (<= 1/3 ಭಾಗ, Class I/II)", "हल्का उतरा छिलका (<= 1/3 भाग)"),
                    _opt("thick_neck_peeled", "Thick neck, double bulbs, or > 1/3 skin missing", "ದಪ್ಪ ಕುತ್ತಿಗೆ ಅಥವಾ > 1/3 ಸಿಪ್ಪೆ ಇಲ್ಲದಿರುವುದು", "मोटी गर्दन या > 1/3 छिलका गायब"),
                ],
                "required": True,
                "standard_clause_ref": "AGMARK FV Rules 2004 Schedule XIX",
                "guidance_en": "Missing outer scales above one-third of bulb surface lowers grade or fails standard.",
                "guidance_kn": "ಮೂರನೇ ಒಂದು ಭಾಗಕ್ಕಿಂತ ಹೆಚ್ಚು ಸಿಪ್ಪೆ ಇಲ್ಲದಿದ್ದರೆ ದರ್ಜೆ ಕಡಿಮೆಯಾಗುತ್ತದೆ.",
                "guidance_hi": "एक तिहाई से अधिक छिलका न होने पर श्रेणी कम हो जाती है।",
            },
            {
                "key": "clean_pest_free",
                "label_en": "Clean, Dry & Free from Rot / Pests",
                "label_kn": "ಸ್ವಚ್ಛ, ಒಣ ಮತ್ತು ಕೊಳೆತ/ಕೀಟ ಮುಕ್ತ",
                "label_hi": "स्वच्छ, सूखा और सड़न/कीट से मुक्त",
                "input_type": "boolean",
                "required": True,
                "standard_clause_ref": "AGMARK FV Rules 2004 Schedule XIX (Minimum Requirements)",
                "guidance_en": "Must be free of neck rot, black mould, or abnormal external moisture.",
                "guidance_kn": "ಕುತ್ತಿಗೆ ಕೊಳೆತ, ಕಪ್ಪು ಬೂಷ್ಟು ಅಥವಾ ಹೆಚ್ಚುವರಿ ತೇವಾಂಶದಿಂದ ಮುಕ್ತವಾಗಿರಬೇಕು.",
                "guidance_hi": "गर्दन सड़न, काली फफूंद या अतिरिक्त नमी से मुक्त होना आवश्यक है।",
            },
        ],
    },
    "Mango": {
        "commodity": "Mango",
        "commodity_kn": "ಮಾವು",
        "commodity_hi": "आम",
        "commodity_type": "Fruit",
        "standard_code": "AGMARK-FV-2004 / CXS 184-1993",
        "standard_title": "Fruits and Vegetables Grading and Marking Rules, 2004 (Mangoes) & Codex Standard CXS 184-1993",
        "issuing_body": "Directorate of Marketing and Inspection (DMI), MoA&FW, Govt. of India; FAO/WHO Codex Alimentarius",
        "publication_date": "2004-06-26 (AGMARK G.S.R. 220) / 1993 (CXS 184-1993)",
        "last_amended_or_verified": "2024 (G.S.R. 480(E) Amendment) / Verified 2026-12-25",
        "source_url": "https://dmi.gov.in/GradesStandard.aspx",
        "secondary_source_url": "https://www.fao.org/fao-who-codexalimentarius/codex-texts/list-standards",
        "license_info": "Govt. of India Statutory Gazette Rules (DMI); Codex text © FAO/WHO (CC BY-NC-SA 3.0 IGO)",
        "notes_en": "AGMARK mango size codes by individual fruit weight: A (100-200 g), B (201-350 g), C (351-550 g), D (551-800 g). Minimum weight 100 g.",
        "notes_kn": "ಅಗ್ಮಾರ್ಕ್ ಮಾವು ತೂಕದ ಕೋಡ್‌ಗಳು: A (100-200 ಗ್ರಾಂ), B (201-350 ಗ್ರಾಂ), C (351-550 ಗ್ರಾಂ), D (551-800 ಗ್ರಾಂ). ಕನಿಷ್ಠ ತೂಕ 100 ಗ್ರಾಂ.",
        "notes_hi": "एगमार्क आम वजन कोड: A (100-200 ग्रा), B (201-350 ग्रा), C (351-550 ग्रा), D (551-800 ग्रा)। न्यूनतम वजन 100 ग्रा।",
        "criteria": [
            {
                "key": "average_fruit_weight_g",
                "label_en": "Average Fruit Weight (grams)",
                "label_kn": "ಸರಾಸರಿ ಹಣ್ಣಿನ ತೂಕ (ಗ್ರಾಂ)",
                "label_hi": "औसत फल वजन (ग्राम)",
                "input_type": "number",
                "unit": "g",
                "min_value": 50.0,
                "max_value": 1500.0,
                "required": True,
                "standard_clause_ref": "AGMARK FV Rules 2004 (Mango Size Codes A-D)",
                "guidance_en": "Minimum 100 g for standard commercial mango grading (A: 100-200 g, B: 201-350 g, C: 351-550 g, D: 551-800 g).",
                "guidance_kn": "ಪ್ರಮಾಣಿತ ಗ್ರೇಡಿಂಗ್‌ಗೆ ಕನಿಷ್ಠ 100 ಗ್ರಾಂ ತೂಕ ಇರಬೇಕು.",
                "guidance_hi": "मानक ग्रेडिंग के लिए न्यूनतम वजन 100 ग्राम होना चाहिए।",
            },
            {
                "key": "maturity_firmness",
                "label_en": "Maturity & Firmness Stage",
                "label_kn": "ಪಕ್ವತೆ ಮತ್ತು ಗಟ್ಟಿತನ",
                "label_hi": "परिपक्वता और मजबूती",
                "input_type": "select",
                "options": [
                    _opt("mature_characteristic", "Mature, Firm & Characteristic Variety Shape", "ಪಕ್ವ, ಗಟ್ಟಿ ಮತ್ತು ತಳಿಗೆ ತಕ್ಕ ಆಕಾರ (Extra)", "परिपक्व, मजबूत व किस्म के अनुरूप"),
                    _opt("mature_slight_var", "Mature & Sound (Slight Shape/Color Variation)", "ಪಕ್ವ ಮತ್ತು ಆರೋಗ್ಯಕರ (ಸಣ್ಣ ವ್ಯತ್ಯಾಸ, Class I/II)", "परिपक्व व स्वस्थ (हल्का अंतर)"),
                    _opt("immature_or_overripe", "Immature / Shriveled / Overripe Soft", "ಅಪಕ್ವ ಅಥವಾ ಅತಿಯಾಗಿ ಮಾಗಿದ", "अपरिपक्व या अधिक पका"),
                ],
                "required": True,
                "standard_clause_ref": "CXS 184-1993 Sec. 2.1.1 / AGMARK FV Rules 2004",
                "guidance_en": "Mangoes must be sufficiently developed to complete normal ripening after harvest.",
                "guidance_kn": "ಕೊಯ್ಲಿನ ನಂತರ ಸರಿಯಾಗಿ ಮಾಗುವಷ್ಟು ಬೆಳವಣಿಗೆ ಹೊಂದಿರಬೇಕು.",
                "guidance_hi": "कटाई के बाद ठीक से पकने के लिए पर्याप्त परिपक्वता होनी चाहिए।",
            },
            {
                "key": "skin_sap_defects",
                "label_en": "Skin Blemishes, Sap Burn & Bruises",
                "label_kn": "ಸಿಪ್ಪೆ ಕಲೆ, ಸೊನೆ ಸುಟ್ಟ ಗುರುತು ಮತ್ತು ಜಜ್ಜುವಿಕೆ",
                "label_hi": "छिलके के दाग, रस के धब्बे और चोट",
                "input_type": "select",
                "options": [
                    _opt("virtually_free", "Virtually free of blemishes/sap burn", "ಕಲೆ/ಸೊನೆ ಗುರುತು ಇಲ್ಲದಿರುವುದು (Extra)", "दाग व रस के धब्बों से मुक्त"),
                    _opt("slight_marks", "Slight rubbing/sunburn marks within Class I limits", "ಸಣ್ಣ ಸೂರ್ಯ ಸುಟ್ಟ/ಉಜ್ಜಿದ ಗುರುತು (Class I)", "हल्के रगड़ या धूप के निशान"),
                    _opt("healed_within_4_7sqcm", "Healed marks/blemishes within 4-7 sq cm tolerance", "ಮಾಗಿದ ಕಲೆಗಳು 4-7 ಚ.ಸೆಂ.ಮೀ ಒಳಗೆ (Class II)", "4-7 वर्ग सेमी के भीतर भरे निशान"),
                    _opt("unhealed_or_spongy", "Unhealed cuts, rot, or spongy tissue", "ತೆರೆದ ಗಾಯ, ಕೊಳೆತ ಅಥವಾ ಸ್ಪಂಜಿ ಅಂಗಾಂಶ", "खुले घाव, सड़न या स्पंजी ऊतक"),
                ],
                "required": True,
                "standard_clause_ref": "AGMARK FV Rules 2004 / CXS 184-1993 Sec. 2.2",
                "guidance_en": "Spongy tissue, unhealed cuts, and active rot fail minimum quality requirements.",
                "guidance_kn": "ಸ್ಪಂಜಿ ಅಂಗಾಂಶ ಅಥವಾ ಕೊಳೆತವಿದ್ದರೆ ಕನಿಷ್ಠ ಗುಣಮಟ್ಟಕ್ಕೆ ಅನರ್ಹ.",
                "guidance_hi": "स्पंजी ऊतक या सड़न होने पर न्यूनतम मानक पूरा नहीं होता।",
            },
            {
                "key": "clean_pest_free",
                "label_en": "Clean, Whole & Free of Pests/Latex Stains",
                "label_kn": "ಸ್ವಚ್ಛ, ಅಖಂಡ ಮತ್ತು ಕೀಟ/ಸೊನೆ ಕಲೆ ಮುಕ್ತ",
                "label_hi": "स्वच्छ, साबुत और कीट/लेटेक्स दाग से मुक्त",
                "input_type": "boolean",
                "required": True,
                "standard_clause_ref": "CXS 184-1993 Sec. 2.1",
                "guidance_en": "Baseline minimum requirement; stem trimmed cleanly to prevent sap burn.",
                "guidance_kn": "ಸೊನೆ ಹರಿಯದಂತೆ ತೊಟ್ಟು ಸರಿಯಾಗಿ ಕತ್ತರಿಸಿರಬೇಕು.",
                "guidance_hi": "डंठल साफ कटा होना चाहिए ताकि रस से दाग न पड़े।",
            },
        ],
    },
    "Banana": {
        "commodity": "Banana",
        "commodity_kn": "ಬಾಳೆ",
        "commodity_hi": "केला",
        "commodity_type": "Fruit",
        "standard_code": "AGMARK-FV-2004 / CXS 205-1997",
        "standard_title": "Fruits and Vegetables Grading and Marking Rules, 2004 (Bananas) & Codex Standard CXS 205-1997",
        "issuing_body": "Directorate of Marketing and Inspection (DMI), MoA&FW, Govt. of India; FAO/WHO Codex Alimentarius",
        "publication_date": "2004-06-26 (AGMARK G.S.R. 220) / 1997 (CXS 205-1997)",
        "last_amended_or_verified": "2024 (G.S.R. 480(E) Amendment) / Verified 2026-12-25",
        "source_url": "https://dmi.gov.in/GradesStandard.aspx",
        "secondary_source_url": "https://www.fao.org/fao-who-codexalimentarius/codex-texts/list-standards",
        "license_info": "Govt. of India Statutory Gazette Rules (DMI); Codex text © FAO/WHO (CC BY-NC-SA 3.0 IGO)",
        "notes_en": "Applies to commercial Musa spp. hands/clusters. Evaluates finger fullness, freedom from bruising/crown rot, and hand attachment.",
        "notes_kn": "ವಾಣಿಜ್ಯ ಬಾಳೆ ಹಣ್ಣುಗಳ (Musa spp.) ಮಾನದಂಡಗಳು: ಕಾಯಿ ತುಂಬಿರುವಿಕೆ, ಜಜ್ಜುವಿಕೆ ರಹಿತ ಸ್ಥಿತಿ ಮತ್ತು ಗೊನೆ/ಬೆರಳುಗಳ ಜೋಡಣೆ.",
        "notes_hi": "वाणिज्यिक केला मानक: फलियों का भरावन, चोट व क्राउन रॉट से मुक्ति और पंजे का जुड़ाव।",
        "criteria": [
            {
                "key": "maturity_fullness",
                "label_en": "Maturity & Finger Fullness",
                "label_kn": "ಪಕ್ವತೆ ಮತ್ತು ಕಾಯಿ ತುಂಬಿರುವಿಕೆ",
                "label_hi": "परिपक्वता और फली का भरावन",
                "input_type": "select",
                "options": [
                    _opt("mature_well_filled", "Mature Green, Well-Filled Fingers", "ಪಕ್ವ ಹಸಿರು, ಚೆನ್ನಾಗಿ ತುಂಬಿದ ಕಾಯಿಗಳು", "परिपक्व हरा, अच्छी तरह भरी फलियां"),
                    _opt("moderately_filled", "Mature, Moderately Filled", "ಸಾಧಾರಣ ತುಂಬಿದ ಕಾಯಿಗಳು", "सामान्य भरी हुई"),
                    _opt("immature_overripe", "Immature Thin / Split / Overripe", "ಅಪಕ್ವ ಅಥವಾ ಅತಿಯಾಗಿ ಮಾಗಿದ", "अपरिपक्व या अधिक पका"),
                ],
                "required": True,
                "standard_clause_ref": "CXS 205-1997 Sec. 2.1 / AGMARK FV Rules 2004",
                "guidance_en": "Harvested at proper physiological maturity without flower remains or split skin.",
                "guidance_kn": "ಸರಿಯಾದ ಬೆಳವಣಿಗೆಯ ಹಂತದಲ್ಲಿ ಕೊಯ್ಲು ಮಾಡಿರಬೇಕು.",
                "guidance_hi": "उचित परिपक्वता अवस्था में कटाई की गई होनी चाहिए।",
            },
            {
                "key": "bruising_blemishes",
                "label_en": "Bruising & Surface Blemishes",
                "label_kn": "ಜಜ್ಜುವಿಕೆ ಮತ್ತು ಮೇಲ್ಮೈ ಕಲೆಗಳು",
                "label_hi": "चोट और सतही धब्बे",
                "input_type": "select",
                "options": [
                    _opt("free_superficial", "Free of bruises (negligible superficial marks)", "ಜಜ್ಜುವಿಕೆ ಮುಕ್ತ (Extra Class)", "चोट से मुक्त (एक्स्ट्रा क्लास)"),
                    _opt("slight_skin_marks", "Slight superficial skin marks (flesh intact)", "ಸಣ್ಣ ಮೇಲ್ಮೈ ಗುರುತುಗಳು (Class I)", "हल्के सतही निशान (क्लास I)"),
                    _opt("moderate_blemishes", "Moderate skin blemishes (flesh unaffected)", "ಮಧ್ಯಮ ಸಿಪ್ಪೆ ಕಲೆಗಳು (Class II)", "मध्यम छिलके के दाग (क्लास II)"),
                    _opt("deep_bruising_rot", "Deep bruising, broken pulp, or crown rot", "ಆಳವಾದ ಜಜ್ಜುವಿಕೆ ಅಥವಾ ತೊಟ್ಟು ಕೊಳೆತ", "गहरी चोट या क्राउन सड़न"),
                ],
                "required": True,
                "standard_clause_ref": "CXS 205-1997 Sec. 2.2",
                "guidance_en": "Flesh must remain sound and unbruised across all marketable classes.",
                "guidance_kn": "ಎಲ್ಲಾ ಶ್ರೇಣಿಗಳಲ್ಲೂ ಒಳಗಿನ ಹಣ್ಣು ಗಟ್ಟಿ ಮತ್ತು ಹಾನಿರಹಿತವಾಗಿರಬೇಕು.",
                "guidance_hi": "सभी श्रेणियों में अंदर का गूदा स्वस्थ और सुरक्षित रहना चाहिए।",
            },
            {
                "key": "hand_presentation",
                "label_en": "Hand / Cluster Attachment",
                "label_kn": "ಹಣ್ಣುಗಳ ಗೊನೆ/ಬೆರಳು ಜೋಡಣೆ",
                "label_hi": "पंजे और फलियों का जुड़ाव",
                "input_type": "select",
                "options": [
                    _opt("uniform_firm", "Uniform hands, firmly attached to crown", "ಏಕರೂಪ ಮತ್ತು ಗಟ್ಟಿಯಾಗಿ ಜೋಡಣೆಯಾದ (Extra/I)", "समान और मजबूती से जुड़े पंजे"),
                    _opt("minor_variation", "Minor finger size variation, intact crown", "ಸಣ್ಣ ಗಾತ್ರ ವ್ಯತ್ಯಾಸ (Class II)", "हल्का आकार अंतर"),
                    _opt("loose_broken", "Loose / torn fingers or damaged crown", "ಸಡಿಲವಾದ ಅಥವಾ ಮುರಿದ ಬೆರಳುಗಳು", "ढीली या टूटी फलियां"),
                ],
                "required": True,
                "standard_clause_ref": "CXS 205-1997 Sec. 5.2 (Presentation)",
                "guidance_en": "Cleanly cut crown without fungal rot or torn pedicels.",
                "guidance_kn": "ಶಿಲೀಂಧ್ರ ಕೊಳೆತವಿಲ್ಲದ ಸ್ವಚ್ಛವಾಗಿ ಕತ್ತರಿಸಿದ ತೊಟ್ಟು.",
                "guidance_hi": "फफूंद रहित और साफ कटा हुआ डंठल।",
            },
            {
                "key": "clean_pest_free",
                "label_en": "Clean & Practically Free of Pests/Foreign Moisture",
                "label_kn": "ಸ್ವಚ್ಛ ಮತ್ತು ಕೀಟ/ಹೊರ ತೇವಾಂಶ ಮುಕ್ತ",
                "label_hi": "स्वच्छ और कीट/बाहरी नमी से मुक्त",
                "input_type": "boolean",
                "required": True,
                "standard_clause_ref": "CXS 205-1997 Sec. 2.1",
                "guidance_en": "Baseline minimum requirement under AGMARK and Codex.",
                "guidance_kn": "ಅಗ್ಮಾರ್ಕ್ ಮತ್ತು ಕೋಡೆಕ್ಸ್ ಅಡಿಯಲ್ಲಿ ಕನಿಷ್ಠ ಮೂಲಭೂತ ಅವಶ್ಯಕತೆ.",
                "guidance_hi": "एगमार्क और कोडेक्स के अंतर्गत अनिवार्य न्यूनतम शर्त।",
            },
        ],
    },
    "Pomegranate": {
        "commodity": "Pomegranate",
        "commodity_kn": "ದಾಳಿಂಬೆ",
        "commodity_hi": "अनार",
        "commodity_type": "Fruit",
        "standard_code": "AGMARK-FV-2004 (Schedule V) / CXS 310-2013",
        "standard_title": "Fruits and Vegetables Grading and Marking Rules, 2004 (Schedule V) & Codex Standard CXS 310-2013",
        "issuing_body": "Directorate of Marketing and Inspection (DMI), MoA&FW, Govt. of India; FAO/WHO Codex Alimentarius",
        "publication_date": "2004-06-26 (AGMARK G.S.R. 220) / 2013 (CXS 310-2013)",
        "last_amended_or_verified": "2024 (G.S.R. 480(E) Amendment) / Verified 2026-12-25",
        "source_url": "https://dmi.gov.in/GradesStandard.aspx",
        "secondary_source_url": "https://www.fao.org/fao-who-codexalimentarius/codex-texts/list-standards",
        "license_info": "Govt. of India Statutory Gazette Rules (DMI); Codex text © FAO/WHO (CC BY-NC-SA 3.0 IGO)",
        "notes_en": "Evaluates characteristic rind color, freedom from splitting/bacterial blight (telya), intact crown/calyx, and surface blemish tolerance.",
        "notes_kn": "ದಾಳಿಂಬೆ ಶ್ರೇಣೀಕರಣ: ತಳಿಯ ಸಹಜ ಬಣ್ಣ, ಸೀಳುವಿಕೆ/ತೆಲ್ಯ ರೋಗ ಮುಕ್ತ, ತೊಟ್ಟು/ಕಿರೀಟ ರಕ್ಷಣೆ ಮತ್ತು ಮೇಲ್ಮೈ ಕಲೆ ಮಿತಿ.",
        "notes_hi": "अनार मानक: किस्म के अनुरूप छिलके का रंग, फटने/तेल्या रोग से मुक्ति और सतही दाग सीमा।",
        "criteria": [
            {
                "key": "skin_color_shape",
                "label_en": "Rind Coloration & Shape",
                "label_kn": "ಸಿಪ್ಪೆಯ ಬಣ್ಣ ಮತ್ತು ಆಕಾರ",
                "label_hi": "छिलके का रंग और आकार",
                "input_type": "select",
                "options": [
                    _opt("characteristic_full", "Characteristic full variety color & well-formed shape", "ತಳಿಗೆ ತಕ್ಕ ಪೂರ್ಣ ಬಣ್ಣ ಮತ್ತು ಉತ್ತಮ ಆಕಾರ (Extra)", "किस्म के अनुरूप पूर्ण रंग व सुडौल आकार"),
                    _opt("slight_variation", "Slight color or shape variation", "ಬಣ್ಣ ಅಥವಾ ಆಕಾರದಲ್ಲಿ ಸಣ್ಣ ವ್ಯತ್ಯಾಸ (Class I)", "रंग या आकार में हल्का अंतर"),
                    _opt("pronounced_variation", "Pronounced color/shape variation (arils sound)", "ಹೆಚ್ಚು ಬಣ್ಣ/ಆಕಾರ ವ್ಯತ್ಯಾಸ, ಒಳಗಿನ ಬೀಜ ಉತ್ತಮ (Class II)", "अधिक रंग/आकार अंतर (दाने स्वस्थ)"),
                ],
                "required": True,
                "standard_clause_ref": "CXS 310-2013 Sec. 2.2 / AGMARK Schedule V",
                "guidance_en": "Extra Class requires uniform variety coloration.",
                "guidance_kn": "ಎಕ್ಸ್‌ಟ್ರಾ ಕ್ಲಾಸ್‌ಗೆ ತಳಿಗೆ ತಕ್ಕ ಏಕರೂಪ ಬಣ್ಣ ಅಗತ್ಯ.",
                "guidance_hi": "एक्स्ट्रा क्लास के लिए किस्म के अनुरूप समान रंग आवश्यक है।",
            },
            {
                "key": "surface_defects",
                "label_en": "Surface Blemishes & Cracking",
                "label_kn": "ಮೇಲ್ಮೈ ಕಲೆಗಳು ಮತ್ತು ಸೀಳುವಿಕೆ",
                "label_hi": "सतही दाग और फटना",
                "input_type": "select",
                "options": [
                    _opt("under_5pct_no_split", "<= 5% superficial marks, no splitting", "<= 5% ಮೇಲ್ಮೈ ಗುರುತು, ಸೀಳುವಿಕೆ ಇಲ್ಲ (Extra)", "<= 5% सतही निशान, कोई फटाव नहीं"),
                    _opt("slight_scratches", "Slight healed scratches/russeting (arils unaffected)", "ಸಣ್ಣ ಮಾಗಿದ ಗೀರುಗಳು (Class I)", "हल्की भरी खरोंच (दाने सुरक्षित)"),
                    _opt("healed_blemishes", "Healed surface blemishes/sunburn (no deep cracks)", "ಮಾಗಿದ ಮೇಲ್ಮೈ ಕಲೆಗಳು, ಆಳ ಸೀಳುವಿಕೆ ಇಲ್ಲ (Class II)", "भरे सतही दाग, गहरी दरार नहीं"),
                    _opt("splitting_blight_rot", "Fruit splitting, bacterial blight (telya), or rot", "ಹಣ್ಣು ಸೀಳುವಿಕೆ, ತೆಲ್ಯ ಚುಕ್ಕೆ ಅಥವಾ ಕೊಳೆತ", "फल फटना, तेल्या रोग या सड़न"),
                ],
                "required": True,
                "standard_clause_ref": "AGMARK FV Rules 2004 Schedule V / CXS 310-2013",
                "guidance_en": "Split fruits or active bacterial blight lesions are excluded from Extra, Class I, and Class II.",
                "guidance_kn": "ಸೀಳಿದ ಹಣ್ಣುಗಳು ಅಥವಾ ತೆಲ್ಯ ರೋಗದ ಹಣ್ಣುಗಳು ಪ್ರಮಾಣಿತ ದರ್ಜೆಗೆ ಅನರ್ಹ.",
                "guidance_hi": "फटे फल या सक्रिय जीवाणु झुलसा (तेल्या) मानक श्रेणियों से बाहर हैं।",
            },
            {
                "key": "clean_pest_free",
                "label_en": "Clean, Whole, Intact Calyx & Free of Pests",
                "label_kn": "ಸ್ವಚ್ಛ, ಅಖಂಡ ಕಿರೀಟ ಮತ್ತು ಕೀಟ ಮುಕ್ತ",
                "label_hi": "स्वच्छ, साबुत कैलिक्स और कीट मुक्त",
                "input_type": "boolean",
                "required": True,
                "standard_clause_ref": "CXS 310-2013 Sec. 2.1",
                "guidance_en": "Baseline minimum requirement; fruit should be sound and hand-harvested cleanly.",
                "guidance_kn": "ಹಣ್ಣು ಅಖಂಡವಾಗಿರಬೇಕು ಮತ್ತು ಕೀಟ/ಕೊಳೆತದಿಂದ ಮುಕ್ತವಾಗಿರಬೇಕು.",
                "guidance_hi": "फल साबुत व कीट/सड़न से मुक्त होना आवश्यक है।",
            },
        ],
    },
    "Table Grapes": {
        "commodity": "Table Grapes",
        "commodity_kn": "ದ್ರಾಕ್ಷಿ",
        "commodity_hi": "अंगूर",
        "commodity_type": "Fruit",
        "standard_code": "AGMARK-FV-2004 (Schedule II) / CXS 255-2007",
        "standard_title": "Fruits and Vegetables Grading and Marking Rules, 2004 (Schedule II) & Codex Standard CXS 255-2007",
        "issuing_body": "Directorate of Marketing and Inspection (DMI), MoA&FW, Govt. of India; FAO/WHO Codex Alimentarius",
        "publication_date": "2004-06-26 (AGMARK G.S.R. 220) / 2007 (CXS 255-2007)",
        "last_amended_or_verified": "2024 (G.S.R. 480(E) Amendment) / Verified 2026-12-25",
        "source_url": "https://dmi.gov.in/GradesStandard.aspx",
        "secondary_source_url": "https://www.fao.org/fao-who-codexalimentarius/codex-texts/list-standards",
        "license_info": "Govt. of India Statutory Gazette Rules (DMI); Codex text © FAO/WHO (CC BY-NC-SA 3.0 IGO)",
        "notes_en": "Schedule II covers Vitis vinifera L. table grapes. Evaluates berry firmness, intact waxy bloom, bunch uniformity, and maturity (18:1 sugar-acid benchmark).",
        "notes_kn": "ಷೆಡ್ಯೂಲ್ II ದ್ರಾಕ್ಷಿ ಮಾನದಂಡಗಳು: ಗಟ್ಟಿಯಾದ ಹಣ್ಣುಗಳು, ನೈಸರ್ಗಿಕ ಮೇಣದ ಪದರ (bloom), ಗೊಂಚಲು ಏಕರೂಪತೆ ಮತ್ತು ಪಕ್ವತೆ.",
        "notes_hi": "अनुसूची II अंगूर मानक: सख्त दाने, प्राकृतिक वैक्स ब्लूम, गुच्छे की एकरूपता और परिपक्वता (18:1 शर्करा-अम्ल मानक)।",
        "criteria": [
            {
                "key": "berry_attachment_bloom",
                "label_en": "Berry Firmness, Stalk Attachment & Bloom",
                "label_kn": "ಹಣ್ಣಿನ ಗಟ್ಟಿತನ, ತೊಟ್ಟು ಜೋಡಣೆ ಮತ್ತು ಮೇಣದ ಪದರ",
                "label_hi": "दाने की मजबूती, डंठल जुड़ाव और ब्लूम",
                "input_type": "select",
                "options": [
                    _opt("firm_bloom_intact", "Firm berries, firmly attached, natural bloom intact", "ಗಟ್ಟಿ ಹಣ್ಣು, ಬಲವಾದ ತೊಟ್ಟು ಮತ್ತು ನೈಸರ್ಗಿಕ ಪದರ (Extra)", "सख्त दाने, मजबूत जुड़ाव, प्राकृतिक ब्लूम"),
                    _opt("firm_bloom_mostly", "Firm berries, bloom mostly intact", "ಗಟ್ಟಿ ಹಣ್ಣು, ಬಹುತೇಕ ಪದರ ರಕ್ಷಿತ (Class I)", "सख्त दाने, ब्लूम लगभग सुरक्षित"),
                    _opt("loose_no_bloom", "Loose/shattering berries or bruised skin", "ಸಡಿಲವಾದ ಅಥವಾ ಜಜ್ಜಿದ ಹಣ್ಣುಗಳು", "ढीले झड़ते दाने या क्षतिग्रस्त छिलका"),
                ],
                "required": True,
                "standard_clause_ref": "CXS 255-2007 Sec. 2.2 / AGMARK Schedule II",
                "guidance_en": "Extra Class requires intact waxy bloom and firm stalk attachment.",
                "guidance_kn": "ಎಕ್ಸ್‌ಟ್ರಾ ಕ್ಲಾಸ್‌ಗೆ ಹಣ್ಣಿನ ಮೇಲಿನ ನೈಸರ್ಗಿಕ ಮೇಣದ ಪದರ ರಕ್ಷಣೆ ಮುಖ್ಯ.",
                "guidance_hi": "एक्स्ट्रा क्लास में दानों पर प्राकृतिक वैक्स ब्लूम सुरक्षित रहना आवश्यक है।",
            },
            {
                "key": "sugar_acid_maturity",
                "label_en": "Maturity & Sugar-Acid Benchmark",
                "label_kn": "ಪಕ್ವತೆ ಮತ್ತು ಸಿಹಿ-ಹುಳಿ ಸಮತೋಲನ",
                "label_hi": "परिपक्वता और शर्करा-अम्ल संतुलन",
                "input_type": "select",
                "options": [
                    _opt("meets_benchmark", "Mature, characteristic sweetness (meets >= 18:1 sugar-acid / variety Brix)", "ಸಂಪೂರ್ಣ ಪಕ್ವ ಮತ್ತು ಸಿಹಿ (ಮಾನದಂಡಕ್ಕೆ ಅನುಗುಣ)", "परिपक्व और मानक मिठास (18:1 अनुरूप)"),
                    _opt("marginal", "Marginally mature / uneven sweetness", "ಮಧ್ಯಮ ಪಕ್ವತೆ", "मध्यम परिपक्वता"),
                    _opt("immature_sour", "Immature / Sour", "ಅಪಕ್ವ / ಹುಳಿ", "अपरिपक्व / खट्टा"),
                ],
                "required": True,
                "standard_clause_ref": "AGMARK FV Rules 2004 Schedule II / CXS 255-2007 Sec. 2.1.1",
                "guidance_en": "Grapes must be harvested after reaching minimum varietal maturity.",
                "guidance_kn": "ತಳಿಗೆ ತಕ್ಕ ಕನಿಷ್ಠ ಸಿಹಿ ಮತ್ತು ಪಕ್ವತೆ ತಲುಪಿದ ನಂತರವೇ ಕೊಯ್ಲು ಮಾಡಬೇಕು.",
                "guidance_hi": "अंगूर किस्म के अनुसार न्यूनतम परिपक्वता प्राप्त करने के बाद ही तोड़े जाने चाहिए।",
            },
            {
                "key": "bunch_defects",
                "label_en": "Bunch Presentation & Berry Defects",
                "label_kn": "ಗೊಂಚಲು ವಿನ್ಯಾಸ ಮತ್ತು ದೋಷಗಳು",
                "label_hi": "गुच्छे का स्वरूप और दोष",
                "input_type": "select",
                "options": [
                    _opt("uniform_clean", "Evenly spaced berries, virtually defect-free", "ಸಮ ಪ್ರಮಾಣದ ಗೊಂಚಲು, ದೋಷರಹಿತ (Extra)", "समान गुच्छे, लगभग दोष रहित"),
                    _opt("slight_irregularity", "Slight bunch irregularity or minor skin marks", "ಸಣ್ಣ ಆಕಾರ ವ್ಯತ್ಯಾಸ / ಕಲೆ (Class I)", "हल्की अनियमितता या दाग"),
                    _opt("compact_minor_blemish", "Unevenly spaced/compact bunches with minor blemishes", "ದಟ್ಟ ಗೊಂಚಲು / ಸಣ್ಣ ಕಲೆಗಳು (Class II)", "असमान गुच्छे व हल्के दाग"),
                    _opt("split_mouldy", "Split, crushed, or mouldy berries present", "ಸೀಳಿದ, ಜಜ್ಜಿದ ಅಥವಾ ಬೂಷ್ಟು ಹಣ್ಣುಗಳಿವೆ", "फटे, कुचले या फफूंद लगे दाने"),
                ],
                "required": True,
                "standard_clause_ref": "CXS 255-2007 Sec. 2.2",
                "guidance_en": "Split or mould-affected berries disqualify the bunch from standard grades.",
                "guidance_kn": "ಸೀಳಿದ ಅಥವಾ ಬೂಷ್ಟು ಹಿಡಿದ ಹಣ್ಣುಗಳು ಗುಣಮಟ್ಟದ ಶ್ರೇಣಿಗೆ ಅನರ್ಹ.",
                "guidance_hi": "फटे या फफूंद लगे दाने मानक श्रेणियों के लिए अमान्य हैं।",
            },
            {
                "key": "clean_pest_free",
                "label_en": "Clean, Sound & Free of Pests/Abnormal Moisture",
                "label_kn": "ಸ್ವಚ್ಛ, ಆರೋಗ್ಯಕರ ಮತ್ತು ಕೀಟ/ಹೆಚ್ಚುವರಿ ತೇವಾಂಶ ಮುಕ್ತ",
                "label_hi": "स्वच्छ, स्वस्थ और कीट/अतिरिक्त नमी से मुक्त",
                "input_type": "boolean",
                "required": True,
                "standard_clause_ref": "CXS 255-2007 Sec. 2.1",
                "guidance_en": "Baseline minimum requirement under AGMARK and Codex.",
                "guidance_kn": "ಅಗ್ಮಾರ್ಕ್ ಮತ್ತು ಕೋಡೆಕ್ಸ್ ಅಡಿಯಲ್ಲಿ ಕನಿಷ್ಠ ಮೂಲಭೂತ ಅವಶ್ಯಕತೆ.",
                "guidance_hi": "एगमार्क और कोडेक्स के अंतर्गत अनिवार्य न्यूनतम शर्त।",
            },
        ],
    },
}

COMMODITY_ALIASES: Dict[str, str] = {
    "tomato": "Tomato",
    "tomatoes": "Tomato",
    "onion": "Onion",
    "onions": "Onion",
    "mango": "Mango",
    "mangoes": "Mango",
    "banana": "Banana",
    "bananas": "Banana",
    "pomegranate": "Pomegranate",
    "pomegranates": "Pomegranate",
    "grapes": "Table Grapes",
    "table grapes": "Table Grapes",
    "grape": "Table Grapes",
}

_TIER_ORDER = {
    "PASS_EXTRA": 3,
    "PASS_CLASS_I": 2,
    "PASS_CLASS_II": 1,
    "BELOW_MINIMUM": 0,
    "NOT_PROVIDED": -1,
}


def resolve_commodity_name(commodity: str) -> str:
    cleaned = (commodity or "").strip()
    if cleaned in COMMODITY_STANDARDS:
        return cleaned
    aliased = COMMODITY_ALIASES.get(cleaned.lower())
    if aliased:
        return aliased
    raise ValueError(
        f"Unsupported commodity '{commodity}' for produce quality grading. "
        f"Supported commodities: {', '.join(COMMODITY_STANDARDS.keys())}."
    )


def validate_harvest_date(harvest_date_str: str) -> str:
    cleaned = (harvest_date_str or "").strip()
    try:
        parsed = date.fromisoformat(cleaned)
    except ValueError as exc:
        raise ValueError("harvest_date must be in YYYY-MM-DD format.") from exc

    today_utc = datetime.now(timezone.utc).date()
    if parsed > today_utc + timedelta(days=1):
        raise ValueError("harvest_date cannot be in the future.")
    if parsed < today_utc - timedelta(days=365):
        raise ValueError("harvest_date cannot be older than 365 days.")
    return parsed.isoformat()


def _criterion_result(
    crit: Dict[str, Any],
    observed: Any,
    tier: str,
    en: str,
    kn: str,
    hi: str,
) -> Dict[str, Any]:
    return {
        "key": crit["key"],
        "label_en": crit["label_en"],
        "label_kn": crit["label_kn"],
        "label_hi": crit["label_hi"],
        "observed_value": observed,
        "tier_result": tier,
        "standard_clause_ref": crit["standard_clause_ref"],
        "explanation_en": en,
        "explanation_kn": kn,
        "explanation_hi": hi,
    }


def _evaluate_clean_boolean(crit: Dict[str, Any], val: Any) -> Dict[str, Any]:
    if val is None:
        return _criterion_result(
            crit, None, "NOT_PROVIDED",
            "Observation not provided.", "ಮಾಹಿತಿ ನೀಡಲಾಗಿಲ್ಲ.", "जानकारी नहीं दी गई।",
        )
    if bool(val) is True:
        return _criterion_result(
            crit, True, "PASS_EXTRA",
            "Meets baseline cleanliness and pest-free minimum requirement.",
            "ಸ್ವಚ್ಛತೆ ಮತ್ತು ಕೀಟಮುಕ್ತ ಕನಿಷ್ಠ ಮಾನದಂಡವನ್ನು ಪೂರೈಸುತ್ತದೆ.",
            "स्वच्छता और कीट-मुक्त न्यूनतम मानक को पूरा करता है।",
        )
    return _criterion_result(
        crit, False, "BELOW_MINIMUM",
        "Does not meet baseline cleanliness / pest-free minimum requirement.",
        "ಕನಿಷ್ಠ ಸ್ವಚ್ಛತೆ / ಕೀಟಮುಕ್ತ ಮಾನದಂಡವನ್ನು ಪೂರೈಸುವುದಿಲ್ಲ.",
        "न्यूनतम स्वच्छता / कीट-मुक्त मानक को पूरा नहीं करता।",
    )


def _evaluate_select_tier(
    crit: Dict[str, Any],
    val: Any,
    tier_map: Dict[str, Tuple[str, str, str, str]],
) -> Dict[str, Any]:
    if val is None or str(val).strip() == "":
        return _criterion_result(
            crit, None, "NOT_PROVIDED",
            "Observation not provided.", "ಮಾಹಿತಿ ನೀಡಲಾಗಿಲ್ಲ.", "जानकारी नहीं दी गई।",
        )
    key = str(val).strip()
    if key not in tier_map:
        allowed = ", ".join(tier_map.keys())
        raise ValueError(f"Invalid value '{key}' for '{crit['key']}'. Allowed values: {allowed}.")
    tier, en, kn, hi = tier_map[key]
    return _criterion_result(crit, key, tier, en, kn, hi)


def evaluate_lot_against_standard(
    commodity: str,
    observations: Dict[str, Any],
) -> Tuple[str, Dict[str, Any], List[Dict[str, Any]], str, Dict[str, Any]]:
    canonical = resolve_commodity_name(commodity)
    std = COMMODITY_STANDARDS[canonical]
    obs = dict(observations or {})
    results: List[Dict[str, Any]] = []

    if canonical == "Tomato":
        ctype_map = {
            "round": ("PASS_EXTRA", "Round/Ribbed commercial type (min diameter 35 mm).", "ರೌಂಡ್/ರಿಬ್ಡ್ ಪ್ರಕಾರ (ಕನಿಷ್ಠ 35 ಮಿಮೀ).", "गोल/रिब्ड प्रकार (न्यूनतम 35 मिमी)।"),
            "oblong": ("PASS_EXTRA", "Oblong commercial type (min diameter 30 mm).", "ಓಬ್ಲಾಂಗ್ ಪ್ರಕಾರ (ಕನಿಷ್ಠ 30 ಮಿಮೀ).", "ओब्लोंग प्रकार (न्यूनतम 30 मिमी)।"),
            "cherry": ("PASS_EXTRA", "Cherry/Cocktail commercial type (min diameter 15 mm).", "ಚೆರಿ ಪ್ರಕಾರ (ಕನಿಷ್ಠ 15 ಮಿಮೀ).", "चेरी प्रकार (न्यूनतम 15 मिमी)।"),
        }
        c_type = obs.get("commercial_type")
        results.append(_evaluate_select_tier(std["criteria"][0], c_type, ctype_map))

        diam_crit = std["criteria"][1]
        raw_diam = obs.get("equatorial_diameter_mm")
        if raw_diam is None or raw_diam == "":
            results.append(_criterion_result(diam_crit, None, "NOT_PROVIDED", "Diameter not provided.", "ವ್ಯಾಸ ನೀಡಿಲ್ಲ.", "व्यास नहीं दिया गया।"))
        else:
            try:
                diam = float(raw_diam)
            except (TypeError, ValueError) as exc:
                raise ValueError("equatorial_diameter_mm must be a number.") from exc
            if diam <= 0 or diam > 250:
                raise ValueError("equatorial_diameter_mm must be between 1 and 250 mm.")
            obs["equatorial_diameter_mm"] = diam
            min_req = 30.0 if c_type == "oblong" else (15.0 if c_type == "cherry" else 35.0)
            if diam < min_req:
                results.append(_criterion_result(
                    diam_crit, diam, "BELOW_MINIMUM",
                    f"{diam:.1f} mm is below {min_req:.0f} mm minimum for {c_type or 'round'} tomatoes.",
                    f"{diam:.1f} ಮಿಮೀ ಕನಿಷ್ಠ {min_req:.0f} ಮಿಮೀಗಿಂತ ಕಡಿಮೆಯಿದೆ.",
                    f"{diam:.1f} मिमी न्यूनतम {min_req:.0f} मिमी से कम है।",
                ))
            else:
                results.append(_criterion_result(
                    diam_crit, diam, "PASS_EXTRA",
                    f"{diam:.1f} mm meets >= {min_req:.0f} mm Codex/AGMARK minimum threshold.",
                    f"{diam:.1f} ಮಿಮೀ >= {min_req:.0f} ಮಿಮೀ ಕನಿಷ್ಠ ಮಾನದಂಡವನ್ನು ಪೂರೈಸುತ್ತದೆ.",
                    f"{diam:.1f} मिमी >= {min_req:.0f} मिमी न्यूनतम मानक को पूरा करता है।",
                ))

        results.append(_evaluate_select_tier(std["criteria"][2], obs.get("firmness_soundness"), {
            "firm_sound": ("PASS_EXTRA", "Firm & sound (meets Extra Class firmness).", "ಗಟ್ಟಿ ಮತ್ತು ಆರೋಗ್ಯಕರ (Extra Class).", "मजबूत और उत्तम (एक्स्ट्रा क्लास)।"),
            "reasonably_firm": ("PASS_CLASS_I", "Reasonably firm (meets Class I / Class II firmness).", "ಸಾಧಾರಣ ಗಟ್ಟಿತನ (Class I / II).", "सामान्य मजबूत (क्लास I / II)।"),
            "soft_damaged": ("BELOW_MINIMUM", "Soft or bruised produce fails minimum soundness.", "ಮೆತ್ತಗಾದ ಅಥವಾ ಹಾನಿಗೊಳಗಾದ ಹಣ್ಣು ಕನಿಷ್ಠ ಮಟ್ಟಕ್ಕಿಂತ ಕಡಿಮೆ.", "नरम या क्षतिग्रस्त फल न्यूनतम मानक से नीचे।"),
        }))
        results.append(_evaluate_select_tier(std["criteria"][3], obs.get("cracking_defects"), {
            "none_superficial": ("PASS_EXTRA", "Virtually free of defects and cracks (Extra Class).", "ಸೀಳುವಿಕೆ ಮತ್ತು ದೋಷ ಮುಕ್ತ (Extra Class).", "दरार और दोष से मुक्त (एक्स्ट्रा क्लास)।"),
            "slight_no_cracks": ("PASS_CLASS_I", "Slight shape/color defects without cracks (Class I).", "ಸಣ್ಣ ವ್ಯತ್ಯಾಸ, ಸೀಳುವಿಕೆ ಇಲ್ಲ (Class I).", "हल्के दोष, दरार नहीं (क्लास I)।"),
            "healed_cracks_3cm": ("PASS_CLASS_II", "Healed cracks <= 3 cm / minor blemishes (Class II).", "ಮಾಗಿದ ಸೀಳುವಿಕೆ <= 3 ಸೆಂ.ಮೀ (Class II).", "भरी दरारें <= 3 सेमी (क्लास II)।"),
            "unhealed_or_rot": ("BELOW_MINIMUM", "Unhealed cracks or decay fail minimum standard.", "ತೆರೆದ ಸೀಳುವಿಕೆ ಅಥವಾ ಕೊಳೆತ ಅನರ್ಹ.", "खुली दरारें या सड़न अमान्य।"),
        }))
        results.append(_evaluate_select_tier(std["criteria"][4], obs.get("ripeness_stage"), {
            "mature_green": ("PASS_EXTRA", "Uniform mature green / breaker stage.", "ಏಕರೂಪ ಬಲಿತ ಹಸಿರು ಹಂತ.", "समान परिपक्व हरा स्तर।"),
            "turning_pink": ("PASS_EXTRA", "Uniform turning / pink stage.", "ಏಕರೂಪ ತಿಳಿ ಗುಲಾಬಿ ಹಂತ.", "समान गुलाबी स्तर।"),
            "red_ripe": ("PASS_EXTRA", "Uniform light-red / red ripe stage.", "ಏಕರೂಪ ಕೆಂಪು ಹಂತ.", "समान लाल पका स्तर।"),
            "mixed": ("PASS_CLASS_II", "Mixed ripeness reduces uniformity (Class II presentation).", "ಮಿಶ್ರ ಪಕ್ವತೆ (Class II ಏಕರೂಪತೆ).", "मिश्रित पकाव (क्लास II)।"),
        }))
        results.append(_evaluate_clean_boolean(std["criteria"][5], obs.get("clean_pest_free")))

    elif canonical == "Onion":
        diam_crit = std["criteria"][0]
        raw_diam = obs.get("equatorial_diameter_mm")
        if raw_diam is None or raw_diam == "":
            results.append(_criterion_result(diam_crit, None, "NOT_PROVIDED", "Bulb diameter not provided.", "ವ್ಯಾಸ ನೀಡಿಲ್ಲ.", "व्यास नहीं दिया गया।"))
        else:
            try:
                diam = float(raw_diam)
            except (TypeError, ValueError) as exc:
                raise ValueError("equatorial_diameter_mm must be a number.") from exc
            if diam <= 0 or diam > 250:
                raise ValueError("equatorial_diameter_mm must be between 1 and 250 mm.")
            obs["equatorial_diameter_mm"] = diam
            if diam < 10.0:
                results.append(_criterion_result(diam_crit, diam, "BELOW_MINIMUM", f"{diam:.1f} mm is below 10 mm Schedule XIX minimum.", f"{diam:.1f} ಮಿಮೀ ಕನಿಷ್ಠ 10 ಮಿಮೀಗಿಂತ ಕಡಿಮೆ.", f"{diam:.1f} मिमी न्यूनतम 10 मिमी से कम है।"))
            elif diam >= 40.0:
                results.append(_criterion_result(diam_crit, diam, "PASS_EXTRA", f"{diam:.1f} mm meets >= 40 mm commercial/Extra sizing.", f"{diam:.1f} ಮಿಮೀ >= 40 ಮಿಮೀ ವಾಣಿಜ್ಯ ಗಾತ್ರ ಪೂರೈಸುತ್ತದೆ.", f"{diam:.1f} मिमी >= 40 मिमी वाणिज्यिक आकार पूरा करता है।"))
            else:
                results.append(_criterion_result(diam_crit, diam, "PASS_CLASS_I", f"{diam:.1f} mm meets >= 10 mm Schedule XIX minimum (small/medium size).", f"{diam:.1f} ಮಿಮೀ >= 10 ಮಿಮೀ ಕನಿಷ್ಠ ಗಾತ್ರ ಪೂರೈಸುತ್ತದೆ.", f"{diam:.1f} मिमी >= 10 मिमी न्यूनतम आकार पूरा करता है।"))

        results.append(_evaluate_select_tier(std["criteria"][1], obs.get("bulb_firmness"), {
            "firm_compact": ("PASS_EXTRA", "Firm & compact bulbs (Extra Class).", "ಗಟ್ಟಿ ಮತ್ತು ಸಾಂದ್ರ ಗಡ್ಡೆಗಳು (Extra Class).", "सख्त और ठोस कंद (एक्स्ट्रा क्लास)।"),
            "moderately_firm": ("PASS_CLASS_I", "Reasonably firm bulbs (Class I / II).", "ಸಾಧಾರಣ ಗಟ್ಟಿತನ (Class I / II).", "सामान्य मजबूत कंद (क्लास I / II)।"),
            "soft_spongy": ("BELOW_MINIMUM", "Soft or spongy bulbs fail minimum firmness.", "ಮೆತ್ತಗಾದ ಅಥವಾ ಟೊಳ್ಳು ಗಡ್ಡೆಗಳು ಅನರ್ಹ.", "नरम या स्पंजी कंद न्यूनतम मानक से नीचे।"),
        }))
        results.append(_evaluate_select_tier(std["criteria"][2], obs.get("sprouting_status"), {
            "unsprouted": ("PASS_EXTRA", "Unsprouted — meets Schedule XIX requirement.", "ಮೊಳಕೆಯಿಲ್ಲದ ಗಡ್ಡೆಗಳು — ಮಾನದಂಡಕ್ಕೆ ಅನುಗುಣ.", "बिना अंकुरित — अनुसूची XIX मानक के अनुरूप।"),
            "visible_sprouts": ("BELOW_MINIMUM", "Visible external sprouts are not permitted in standard grades.", "ಬಾಹ್ಯ ಮೊಳಕೆ ಇರುವ ಗಡ್ಡೆಗಳು ಪ್ರಮಾಣಿತ ದರ್ಜೆಗೆ ಅನರ್ಹ.", "बाहरी अंकुर मानक श्रेणियों में मान्य नहीं हैं।"),
        }))
        results.append(_evaluate_select_tier(std["criteria"][3], obs.get("skin_neck_condition"), {
            "intact_trimmed": ("PASS_EXTRA", "Intact dry skin and cleanly trimmed neck (Extra Class).", "ಸಂಪೂರ್ಣ ಒಣ ಸಿಪ್ಪೆ ಮತ್ತು ಕತ್ತರಿಸಿದ ಕುತ್ತಿಗೆ (Extra).", "साबुत सूखा छिलका और कटी गर्दन (एक्स्ट्रा)।"),
            "minor_peeling": ("PASS_CLASS_II", "Minor missing outer skin <= 1/3 surface (Class I / II).", "ಸ್ವಲ್ಪ ಸಿಪ್ಪೆ ಇಲ್ಲದಿರುವುದು <= 1/3 ಭಾಗ (Class I/II).", "हल्का उतरा छिलका <= 1/3 भाग (क्लास I/II)।"),
            "thick_neck_peeled": ("BELOW_MINIMUM", "Thick neck or > 1/3 missing skin fails standard.", "ದಪ್ಪ ಕುತ್ತಿಗೆ ಅಥವಾ > 1/3 ಸಿಪ್ಪೆ ಇಲ್ಲದಿರುವುದು ಅನರ್ಹ.", "मोटी गर्दन या > 1/3 छिलका गायब होना अमान्य।"),
        }))
        results.append(_evaluate_clean_boolean(std["criteria"][4], obs.get("clean_pest_free")))

    elif canonical == "Mango":
        wt_crit = std["criteria"][0]
        raw_wt = obs.get("average_fruit_weight_g")
        if raw_wt is None or raw_wt == "":
            results.append(_criterion_result(wt_crit, None, "NOT_PROVIDED", "Fruit weight not provided.", "ಹಣ್ಣಿನ ತೂಕ ನೀಡಿಲ್ಲ.", "फल का वजन नहीं दिया गया।"))
        else:
            try:
                wt = float(raw_wt)
            except (TypeError, ValueError) as exc:
                raise ValueError("average_fruit_weight_g must be a number.") from exc
            if wt <= 0 or wt > 3000:
                raise ValueError("average_fruit_weight_g must be between 1 and 3000 g.")
            obs["average_fruit_weight_g"] = wt
            if wt < 100.0:
                results.append(_criterion_result(wt_crit, wt, "BELOW_MINIMUM", f"{wt:.0f} g is below 100 g AGMARK minimum fruit weight.", f"{wt:.0f} ಗ್ರಾಂ ಕನಿಷ್ಠ 100 ಗ್ರಾಂ ಗಿಂತ ಕಡಿಮೆಯಿದೆ.", f"{wt:.0f} ग्रा न्यूनतम 100 ग्रा से कम है।"))
            else:
                if wt <= 200.0:
                    size_code = "Code A (100-200 g)"
                elif wt <= 350.0:
                    size_code = "Code B (201-350 g)"
                elif wt <= 550.0:
                    size_code = "Code C (351-550 g)"
                elif wt <= 800.0:
                    size_code = "Code D (551-800 g)"
                else:
                    size_code = "Above Code D (>800 g)"
                results.append(_criterion_result(wt_crit, wt, "PASS_EXTRA", f"{wt:.0f} g meets >= 100 g minimum — AGMARK Size {size_code}.", f"{wt:.0f} ಗ್ರಾಂ >= 100 ಗ್ರಾಂ ಕನಿಷ್ಠ ತೂಕ (ಗಾತ್ರ {size_code}).", f"{wt:.0f} ग्रा >= 100 ग्रा न्यूनतम वजन (आकार {size_code})।"))

        results.append(_evaluate_select_tier(std["criteria"][1], obs.get("maturity_firmness"), {
            "mature_characteristic": ("PASS_EXTRA", "Mature, firm & characteristic shape (Extra Class).", "ಪಕ್ವ, ಗಟ್ಟಿ ಮತ್ತು ತಳಿಯ ಸಹಜ ಆಕಾರ (Extra).", "परिपक्व, मजबूत व किस्म के अनुरूप (एक्स्ट्रा)।"),
            "mature_slight_var": ("PASS_CLASS_I", "Mature & sound with slight variation (Class I/II).", "ಪಕ್ವ ಮತ್ತು ಆರೋಗ್ಯಕರ (Class I/II).", "परिपक्व व स्वस्थ (क्लास I/II)।"),
            "immature_or_overripe": ("BELOW_MINIMUM", "Immature or overripe fruit fails minimum standard.", "ಅಪಕ್ವ ಅಥವಾ ಅತಿಯಾಗಿ ಮಾಗಿದ ಹಣ್ಣು ಅನರ್ಹ.", "अपरिपक्व या अधिक पका फल अमान्य।"),
        }))
        results.append(_evaluate_select_tier(std["criteria"][2], obs.get("skin_sap_defects"), {
            "virtually_free": ("PASS_EXTRA", "Virtually free of skin blemishes and sap burn (Extra Class).", "ಕಲೆ ಮತ್ತು ಸೊನೆ ಸುಟ್ಟ ಗುರುತು ರಹಿತ (Extra).", "दाग व रस के धब्बों से मुक्त (एक्स्ट्रा)।"),
            "slight_marks": ("PASS_CLASS_I", "Slight rubbing/sunburn within Class I limits.", "ಸಣ್ಣ ಉಜ್ಜಿದ/ಬಿಸಿಲು ಕಲೆ (Class I).", "हल्के रगड़/धूप के निशान (क्लास I)।"),
            "healed_within_4_7sqcm": ("PASS_CLASS_II", "Healed marks within 4-7 sq cm Class II tolerance.", "4-7 ಚ.ಸೆಂ.ಮೀ ಒಳಗಿನ ಮಾಗಿದ ಕಲೆ (Class II).", "4-7 वर्ग सेमी के भीतर भरे दाग (क्लास II)।"),
            "unhealed_or_spongy": ("BELOW_MINIMUM", "Unhealed cuts, rot, or spongy tissue fail standard.", "ತೆರೆದ ಗಾಯ, ಕೊಳೆತ ಅಥವಾ ಸ್ಪಂಜಿ ಅಂಗಾಂಶ ಅನರ್ಹ.", "खुले घाव, सड़न या स्पंजी ऊतक अमान्य।"),
        }))
        results.append(_evaluate_clean_boolean(std["criteria"][3], obs.get("clean_pest_free")))

    elif canonical == "Banana":
        results.append(_evaluate_select_tier(std["criteria"][0], obs.get("maturity_fullness"), {
            "mature_well_filled": ("PASS_EXTRA", "Mature green & well-filled fingers (Extra Class).", "ಪಕ್ವ ಹಸಿರು, ಚೆನ್ನಾಗಿ ತುಂಬಿದ ಕಾಯಿ (Extra).", "परिपक्व हरा, भरी हुई फलियां (एक्स्ट्रा)।"),
            "moderately_filled": ("PASS_CLASS_I", "Mature, moderately filled fingers (Class I/II).", "ಸಾಧಾರಣ ತುಂಬಿದ ಕಾಯಿ (Class I/II).", "सामान्य भरी फलियां (क्लास I/II)।"),
            "immature_overripe": ("BELOW_MINIMUM", "Immature, split, or overripe fingers fail standard.", "ಅಪಕ್ವ ಅಥವಾ ಅತಿಯಾಗಿ ಮಾಗಿದ ಕಾಯಿ ಅನರ್ಹ.", "अपरिपक्व या अधिक पके केले अमान्य।"),
        }))
        results.append(_evaluate_select_tier(std["criteria"][1], obs.get("bruising_blemishes"), {
            "free_superficial": ("PASS_EXTRA", "Free of bruises (Extra Class).", "ಜಜ್ಜುವಿಕೆ ಮುಕ್ತ (Extra).", "चोट से मुक्त (एक्स्ट्रा)।"),
            "slight_skin_marks": ("PASS_CLASS_I", "Slight superficial skin marks, flesh intact (Class I).", "ಸಣ್ಣ ಮೇಲ್ಮೈ ಗುರುತು, ತಿರುಳು ಸುರಕ್ಷಿತ (Class I).", "हल्के सतही निशान, गूदा सुरक्षित (क्लास I)।"),
            "moderate_blemishes": ("PASS_CLASS_II", "Moderate skin blemishes, flesh unaffected (Class II).", "ಮಧ್ಯಮ ಸಿಪ್ಪೆ ಕಲೆ, ತಿರುಳು ಸುರಕ್ಷಿತ (Class II).", "मध्यम छिलके के दाग (क्लास II)।"),
            "deep_bruising_rot": ("BELOW_MINIMUM", "Deep bruising or crown rot fails minimum standard.", "ಆಳ ಜಜ್ಜುವಿಕೆ ಅಥವಾ ಕೊಳೆತ ಅನರ್ಹ.", "गहरी चोट या क्राउन सड़न अमान्य।"),
        }))
        results.append(_evaluate_select_tier(std["criteria"][2], obs.get("hand_presentation"), {
            "uniform_firm": ("PASS_EXTRA", "Uniform hands firmly attached to crown (Extra/Class I).", "ಏಕರೂಪ ಗೊನೆ ಜೋಡಣೆ (Extra/Class I).", "समान और मजबूत पंजे (एक्स्ट्रा/क्लास I)।"),
            "minor_variation": ("PASS_CLASS_II", "Minor finger variation, intact crown (Class II).", "ಸಣ್ಣ ಗಾತ್ರ ವ್ಯತ್ಯಾಸ (Class II).", "हल्का आकार अंतर (क्लास II)।"),
            "loose_broken": ("BELOW_MINIMUM", "Loose/torn fingers fail standard presentation.", "ಸಡಿಲವಾದ ಅಥವಾ ಮುರಿದ ಬೆರಳುಗಳು ಅನರ್ಹ.", "ढीली या टूटी फलियां अमान्य।"),
        }))
        results.append(_evaluate_clean_boolean(std["criteria"][3], obs.get("clean_pest_free")))

    elif canonical == "Pomegranate":
        results.append(_evaluate_select_tier(std["criteria"][0], obs.get("skin_color_shape"), {
            "characteristic_full": ("PASS_EXTRA", "Characteristic full variety color & shape (Extra Class).", "ತಳಿಗೆ ತಕ್ಕ ಪೂರ್ಣ ಬಣ್ಣ ಮತ್ತು ಆಕಾರ (Extra).", "किस्म के अनुरूप पूर्ण रंग व आकार (एक्स्ट्रा)।"),
            "slight_variation": ("PASS_CLASS_I", "Slight color/shape variation (Class I).", "ಸಣ್ಣ ಬಣ್ಣ/ಆಕಾರ ವ್ಯತ್ಯಾಸ (Class I).", "हल्का रंग/आकार अंतर (क्लास I)।"),
            "pronounced_variation": ("PASS_CLASS_II", "Pronounced color/shape variation, arils sound (Class II).", "ಹೆಚ್ಚು ಬಣ್ಣ/ಆಕಾರ ವ್ಯತ್ಯಾಸ, ಬೀಜ ಉತ್ತಮ (Class II).", "अधिक रंग/आकार अंतर, दाने स्वस्थ (क्लास II)।"),
        }))
        results.append(_evaluate_select_tier(std["criteria"][1], obs.get("surface_defects"), {
            "under_5pct_no_split": ("PASS_EXTRA", "<= 5% superficial marks, no splitting (Extra Class).", "<= 5% ಮೇಲ್ಮೈ ಗುರುತು, ಸೀಳುವಿಕೆ ಇಲ್ಲ (Extra).", "<= 5% सतही निशान, फटाव नहीं (एक्स्ट्रा)।"),
            "slight_scratches": ("PASS_CLASS_I", "Slight healed scratches/russeting (Class I).", "ಸಣ್ಣ ಮಾಗಿದ ಗೀರುಗಳು (Class I).", "हल्की भरी खरोंच (क्लास I)।"),
            "healed_blemishes": ("PASS_CLASS_II", "Healed blemishes without deep cracks (Class II).", "ಮಾಗಿದ ಮೇಲ್ಮೈ ಕಲೆಗಳು (Class II).", "भरे सतही दाग (क्लास II)।"),
            "splitting_blight_rot": ("BELOW_MINIMUM", "Splitting, bacterial blight (telya), or rot fails minimum standard.", "ಸೀಳುವಿಕೆ, ತೆಲ್ಯ ಚುಕ್ಕೆ ಅಥವಾ ಕೊಳೆತ ಅನರ್ಹ.", "फल फटना, तेल्या रोग या सड़न अमान्य।"),
        }))
        results.append(_evaluate_clean_boolean(std["criteria"][2], obs.get("clean_pest_free")))

    elif canonical == "Table Grapes":
        results.append(_evaluate_select_tier(std["criteria"][0], obs.get("berry_attachment_bloom"), {
            "firm_bloom_intact": ("PASS_EXTRA", "Firm berries, firmly attached, bloom intact (Extra Class).", "ಗಟ್ಟಿ ಹಣ್ಣು, ಬಲವಾದ ತೊಟ್ಟು ಮತ್ತು ನೈಸರ್ಗಿಕ ಪದರ (Extra).", "सख्त दाने, मजबूत जुड़ाव, ब्लूम सुरक्षित (एक्स्ट्रा)।"),
            "firm_bloom_mostly": ("PASS_CLASS_I", "Firm berries, bloom mostly intact (Class I).", "ಗಟ್ಟಿ ಹಣ್ಣು, ಬಹುತೇಕ ಪದರ ರಕ್ಷಿತ (Class I).", "सख्त दाने, ब्लूम लगभग सुरक्षित (क्लास I)।"),
            "loose_no_bloom": ("BELOW_MINIMUM", "Loose/shattering berries fail standard requirements.", "ಸಡಿಲವಾದ ಹಣ್ಣುಗಳು ಅನರ್ಹ.", "ढीले या झड़ते दाने अमान्य।"),
        }))
        results.append(_evaluate_select_tier(std["criteria"][1], obs.get("sugar_acid_maturity"), {
            "meets_benchmark": ("PASS_EXTRA", "Mature & meets >= 18:1 sugar-acid benchmark.", "ಪಕ್ವ ಮತ್ತು >= 18:1 ಸಿಹಿ-ಹುಳಿ ಮಾನದಂಡ ಪೂರೈಸುತ್ತದೆ.", "परिपक्व और >= 18:1 शर्करा-अम्ल मानक पूरा करता है।"),
            "marginal": ("PASS_CLASS_II", "Marginally mature / uneven sweetness.", "ಮಧ್ಯಮ ಪಕ್ವತೆ.", "मध्यम परिपक्वता।"),
            "immature_sour": ("BELOW_MINIMUM", "Immature or sour grapes fail minimum maturity.", "ಅಪಕ್ವ / ಹುಳಿ ದ್ರಾಕ್ಷಿ ಅನರ್ಹ.", "अपरिपक्व / खट्टे अंगूर अमान्य।"),
        }))
        results.append(_evaluate_select_tier(std["criteria"][2], obs.get("bunch_defects"), {
            "uniform_clean": ("PASS_EXTRA", "Evenly spaced bunches, virtually defect-free (Extra Class).", "ಸಮ ಗೊಂಚಲು, ದೋಷರಹಿತ (Extra).", "समान गुच्छे, दोष रहित (एक्स्ट्रा)।"),
            "slight_irregularity": ("PASS_CLASS_I", "Slight bunch irregularity / minor marks (Class I).", "ಸಣ್ಣ ಆಕಾರ ವ್ಯತ್ಯಾಸ / ಕಲೆ (Class I).", "हल्की अनियमितता / निशान (क्लास I)।"),
            "compact_minor_blemish": ("PASS_CLASS_II", "Uneven/compact bunches with minor blemishes (Class II).", "ದಟ್ಟ ಗೊಂಚಲು / ಸಣ್ಣ ಕಲೆಗಳು (Class II).", "असमान गुच्छे व हल्के दाग (क्लास II)।"),
            "split_mouldy": ("BELOW_MINIMUM", "Split, crushed, or mouldy berries fail minimum standard.", "ಸೀಳಿದ ಅಥವಾ ಬೂಷ್ಟು ಹಣ್ಣುಗಳು ಅನರ್ಹ.", "फटे या फफूंद लगे दाने अमान्य।"),
        }))
        results.append(_evaluate_clean_boolean(std["criteria"][3], obs.get("clean_pest_free")))

    # Determine indicative grade deterministically from evaluated criteria
    required_keys = {c["key"] for c in std["criteria"] if c.get("required", True)}
    required_tiers = [_TIER_ORDER[r["tier_result"]] for r in results if r["key"] in required_keys]
    all_provided_tiers = [_TIER_ORDER[r["tier_result"]] for r in results if r["tier_result"] != "NOT_PROVIDED"]

    if any(t == 0 for t in all_provided_tiers):
        indicative_grade = "Below Minimum Standard (Sorting Required)"
    elif any(t < 0 for t in required_tiers):
        indicative_grade = "Incomplete Observations"
    else:
        min_tier = min(all_provided_tiers) if all_provided_tiers else -1
        if min_tier == 3:
            indicative_grade = "Extra Class (Indicative)"
        elif min_tier == 2:
            indicative_grade = "Class I (Indicative)"
        elif min_tier == 1:
            indicative_grade = "Class II (Indicative)"
        else:
            indicative_grade = "Incomplete Observations"

    return canonical, std, results, indicative_grade, obs


def get_evidence_label(evidence_status: str) -> str:
    return EVIDENCE_LABELS.get(evidence_status, EVIDENCE_LABELS["SELF_REPORTED"])


def generate_lot_code_and_token(db: Session) -> Tuple[str, str]:
    year = datetime.now(timezone.utc).year
    for _ in range(10):
        suffix = secrets.token_hex(3).upper()
        lot_code = f"LOT-{year}-{suffix}"
        share_token = secrets.token_urlsafe(12)
        exists = db.query(ProduceLot).filter(
            or_(ProduceLot.lot_code == lot_code, ProduceLot.share_token == share_token)
        ).first()
        if not exists:
            return lot_code, share_token
    raise RuntimeError("Unable to allocate unique lot code and share token.")


def build_market_context_snapshot(
    db: Session,
    commodity: str,
    district: str,
) -> Dict[str, Any]:
    search_token = commodity.replace("Table ", "").strip()
    obs_list = (
        db.query(MarketObservation)
        .filter(MarketObservation.commodity_name.ilike(f"%{search_token}%"))
        .order_by(MarketObservation.observation_date.desc())
        .all()
    )
    if not obs_list:
        return {
            "context_only": True,
            "disclaimer": MARKET_CONTEXT_DISCLAIMER,
            "commodity_matched": None,
            "district": district,
            "market_center": None,
            "min_price": None,
            "max_price": None,
            "modal_price": None,
            "price_unit": None,
            "observation_date": None,
            "source": "AGMARKNET & Karnataka APMC (No matching observation)",
        }

    district_match = next(
        (m for m in obs_list if district.lower() in (m.district or "").lower()),
        obs_list[0],
    )
    return {
        "context_only": True,
        "disclaimer": MARKET_CONTEXT_DISCLAIMER,
        "commodity_matched": district_match.commodity_name,
        "district": district_match.district,
        "market_center": district_match.market_center,
        "min_price": district_match.min_price,
        "max_price": district_match.max_price,
        "modal_price": district_match.modal_price,
        "price_unit": district_match.price_unit,
        "observation_date": district_match.observation_date,
        "source": district_match.source,
    }


def resolve_supporting_document(
    db: Session,
    user_id: int,
    supporting_document_id: Optional[int],
) -> Tuple[Optional[UploadedDocument], str]:
    if supporting_document_id is None:
        return None, "SELF_REPORTED"

    doc = (
        db.query(UploadedDocument)
        .filter(
            UploadedDocument.id == supporting_document_id,
            UploadedDocument.user_id == user_id,
        )
        .first()
    )
    if not doc:
        raise LookupError("Supporting document not found for this farmer account.")
    return doc, "DOCUMENT_SUPPORTED"


def apply_independent_verification(
    lot: ProduceLot,
    verifier_name: str,
    verifier_role: str,
    verification_reference: str,
) -> ProduceLot:
    """
    Transitions a produce lot to INDEPENDENTLY_VERIFIED only when verifiable third-party
    inspector metadata is supplied via a defined verification workflow.
    """
    v_name = (verifier_name or "").strip()
    v_role = (verifier_role or "").strip()
    v_ref = (verification_reference or "").strip()
    if not v_name or not v_role or not v_ref:
        raise ValueError(
            "Independent verification requires verifier_name, verifier_role, and verification_reference."
        )
    lot.evidence_status = "INDEPENDENTLY_VERIFIED"
    lot.verified_by_name = v_name
    lot.verified_by_role = v_role
    lot.verification_reference = v_ref
    lot.verified_at = datetime.now(timezone.utc)
    return lot


def resolve_allowed_share_origin(requested_origin: Optional[str] = None) -> str:
    allowed = set(ALLOWED_SHARE_ORIGINS)
    if settings.FRONTEND_URL:
        allowed.add(settings.FRONTEND_URL.strip().rstrip("/"))
    if settings.CORS_ORIGINS:
        for item in settings.CORS_ORIGINS.split(","):
            cleaned = item.strip().rstrip("/")
            if cleaned:
                allowed.add(cleaned)

    if requested_origin:
        cand = requested_origin.strip().rstrip("/")
        if cand in allowed or re.fullmatch(
            r"https://(?:(?:agri-nexa|farmbridge-ai)[a-z0-9-]*|farmbridge-[a-z0-9]+-rajat-e502)\.vercel\.app",
            cand,
        ):
            return cand
    return (settings.FRONTEND_URL or "https://agri-nexa-mu.vercel.app").strip().rstrip("/")


def build_share_url(share_token: str, requested_origin: Optional[str] = None) -> str:
    origin = resolve_allowed_share_origin(requested_origin)
    return f"{origin}/?lot={share_token}"


def generate_qr_svg(payload_url: str, box_size: int = 8, border: int = 4) -> str:
    """Generates a self-contained ISO/IEC 18004 QR code SVG using ReportLab's qrencoder."""
    qr = qrencoder.QRCode(None, qrencoder.QRErrorCorrectLevel.M)
    qr.addData(payload_url)
    qr.make()
    count = qr.getModuleCount()
    total_modules = count + (border * 2)
    size_px = total_modules * box_size

    rects: List[str] = [
        f'<rect width="{size_px}" height="{size_px}" fill="#FFFFFF"/>'
    ]
    for r in range(count):
        for c in range(count):
            if qr.isDark(r, c):
                x = (c + border) * box_size
                y = (r + border) * box_size
                rects.append(f'<rect x="{x}" y="{y}" width="{box_size}" height="{box_size}" fill="#0A0F0D"/>')

    safe_title = escape(payload_url)
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {size_px} {size_px}" '
        f'width="{size_px}" height="{size_px}" role="img" aria-label="QR code for {safe_title}">'
        f'<title>{safe_title}</title>'
        f'{"".join(rects)}'
        f'</svg>'
    )


def serialize_private_lot(
    lot: ProduceLot,
    doc_name: Optional[str] = None,
    share_origin: Optional[str] = None,
) -> Dict[str, Any]:
    share_url = build_share_url(lot.share_token, share_origin)
    return {
        "id": lot.id,
        "lot_code": lot.lot_code,
        "share_token": lot.share_token,
        "is_public": bool(lot.is_public),
        "commodity": lot.commodity,
        "variety": lot.variety,
        "harvest_date": lot.harvest_date,
        "quantity_value": lot.quantity_value,
        "quantity_unit": lot.quantity_unit,
        "approximate_origin_state": lot.approximate_origin_state,
        "approximate_origin_district": lot.approximate_origin_district,
        "standard_code": lot.standard_code,
        "standard_title": lot.standard_title,
        "standard_version": lot.standard_version,
        "standard_source_url": lot.standard_source_url,
        "quality_observations": lot.quality_observations or {},
        "criteria_evaluation": lot.criteria_evaluation or [],
        "indicative_grade": lot.indicative_grade,
        "evidence_status": lot.evidence_status,
        "evidence_label": get_evidence_label(lot.evidence_status),
        "evidence_notes": lot.evidence_notes,
        "supporting_document_id": lot.supporting_document_id,
        "supporting_document_name": doc_name,
        "verified_by_name": lot.verified_by_name,
        "verified_by_role": lot.verified_by_role,
        "verification_reference": lot.verification_reference,
        "verified_at": lot.verified_at,
        "market_context_snapshot": lot.market_context_snapshot,
        "qr_svg": generate_qr_svg(share_url),
        "share_disclaimer": SHARE_AUTHENTICITY_DISCLAIMER,
        "created_at": lot.created_at,
        "updated_at": lot.updated_at,
    }


def serialize_public_lot(
    lot: ProduceLot,
    doc_category: Optional[str] = None,
    share_origin: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Privacy-preserving serializer for shareable lot links / QR scans.
    Explicitly omits farmer user_id, phone_or_email, full_name, village, and exact GPS coordinates.
    """
    std = COMMODITY_STANDARDS.get(lot.commodity, {})
    share_url = build_share_url(lot.share_token, share_origin)
    is_verified = lot.evidence_status in ("INDEPENDENTLY_VERIFIED", "VERIFIED")
    return {
        "lot_code": lot.lot_code,
        "share_token": lot.share_token,
        "commodity": lot.commodity,
        "variety": lot.variety,
        "harvest_date": lot.harvest_date,
        "quantity_value": lot.quantity_value,
        "quantity_unit": lot.quantity_unit,
        "approximate_origin_label": f"{lot.approximate_origin_district}, {lot.approximate_origin_state}",
        "approximate_origin_district": lot.approximate_origin_district,
        "approximate_origin_state": lot.approximate_origin_state,
        "standard_code": lot.standard_code,
        "standard_title": lot.standard_title,
        "standard_version": lot.standard_version,
        "standard_source_url": lot.standard_source_url,
        "standard_license_info": std.get(
            "license_info",
            "Govt. of India Statutory Gazette Rules (DMI); FAO/WHO Codex Alimentarius",
        ),
        "quality_observations": lot.quality_observations or {},
        "criteria_evaluation": lot.criteria_evaluation or [],
        "indicative_grade": lot.indicative_grade,
        "evidence_status": "INDEPENDENTLY_VERIFIED" if is_verified else lot.evidence_status,
        "evidence_label": get_evidence_label(lot.evidence_status),
        "evidence_notes": lot.evidence_notes,
        "has_supporting_document": lot.supporting_document_id is not None,
        "supporting_document_category": doc_category,
        "verified_by_name": lot.verified_by_name if is_verified else None,
        "verified_by_role": lot.verified_by_role if is_verified else None,
        "verification_reference": lot.verification_reference if is_verified else None,
        "verified_at": lot.verified_at if is_verified else None,
        "market_context_snapshot": lot.market_context_snapshot,
        "qr_svg": generate_qr_svg(share_url),
        "share_disclaimer": SHARE_AUTHENTICITY_DISCLAIMER,
        "created_at": lot.created_at,
        "updated_at": lot.updated_at,
    }


def list_standards() -> List[Dict[str, Any]]:
    return list(COMMODITY_STANDARDS.values())
