"""
Crop Detector Service for FarmBridge AI.
Provides robust, maintainable multilingual crop extraction across Kannada, Hindi, and English.
Ensures user question intent always takes priority over farmer profile defaults.
"""

import re
from typing import List, Dict, Optional, Tuple, Set

# Comprehensive Multilingual Crop Dictionary
# Maps canonical English crop name -> list of aliases/synonyms in English, Kannada, and Hindi.
CROP_TAXONOMY: Dict[str, Dict[str, List[str]]] = {
    # --- Vegetables ---
    "Tomato": {
        "en": ["tomato", "tomatoes", "solanum lycopersicum"],
        "kn": ["ಟೊಮೆಟೊ", "ಟೊಮೇಟೊ", "ಟೊಮಾಟೊ", "ತೊಮೆತೊ", "ಟೊಮ್ಯಾಟೊ", "ತೊಮಾಟೊ"],
        "hi": ["टमाटर", "टोमैटो"]
    },
    "Brinjal": {
        "en": ["brinjal", "eggplant", "aubergine", "solanum melongena"],
        "kn": ["ಬದನೆ", "ಬದನೆಕಾಯಿ", "ಬದನೆಗಿಡ", "ಗುಳ್ಳ"],
        "hi": ["बैंगन", "भाटा", "बैंगन का पौधा"]
    },
    "Chilli": {
        "en": ["chilli", "chili", "chillies", "chilies", "hot pepper", "capsicum annuum"],
        "kn": ["ಮೆಣಸಿನಕಾಯಿ", "ಮೆಣಸು", "ಹಸಿಮೆಣಸಿನಕಾಯಿ", "ಖಾರದ ಮೆಣಸು", "ಬ್ಯಾಡಗಿ ಮೆಣಸಿನಕಾಯಿ"],
        "hi": ["मिर्च", "हरी मिर्च", "लाल मिर्च"]
    },
    "Capsicum": {
        "en": ["capsicum", "bell pepper", "sweet pepper"],
        "kn": ["ದಪ್ಪ ಮೆಣಸಿನಕಾಯಿ", "ದಪ್ಪಮೆಣಸು", "ಕ್ಯಾಪ್ಸಿಕಂ", "ಶಿಮ್ಲಾ ಮಿರ್ಚಿ"],
        "hi": ["शिमला मिर्च", "कैप्सिकम"]
    },
    "Okra": {
        "en": ["okra", "ladyfinger", "lady's finger", "bhendi", "bhindi", "abelmoschus esculentus"],
        "kn": ["ಬೆಂಡೆ", "ಬೆಂಡೆಕಾಯಿ", "ಬೆಂಡೆಗಿಡ"],
        "hi": ["भिंडी", "ओकरा"]
    },
    "Onion": {
        "en": ["onion", "onions", "allium cepa", "shallot"],
        "kn": ["ಈರುಳ್ಳಿ", "ಉಳ್ಳಾಗಡ್ಡಿ", "ಉಳ್ಳಾಗಡ್ಡೆ", "ಪ್ಯಾಜ್"],
        "hi": ["प्याज", "कांदा"]
    },
    "Potato": {
        "en": ["potato", "potatoes", "solanum tuberosum"],
        "kn": ["ಆಲೂಗಡ್ಡೆ", "ಆಲೂಗೆಡ್ಡೆ", "ಆಲೂ", "ಆಲುಗಡ್ಡೆ"],
        "hi": ["आलू"]
    },
    "Cabbage": {
        "en": ["cabbage", "brassica oleracea var capitata"],
        "kn": ["ಎಲೆಕೋಸು", "ಕೋಸು"],
        "hi": ["पत्तागोभी", "पत्ता गोभी", "बंदगोभी", "कर्मकल्ला"]
    },
    "Cauliflower": {
        "en": ["cauliflower", "brassica oleracea var botrytis"],
        "kn": ["ಹೂಕೋಸು", "ಹೂವುಕೋಸು"],
        "hi": ["फूलगोभी", "फूल गोभी"]
    },
    "Cucumber": {
        "en": ["cucumber", "cucumis sativus"],
        "kn": ["ಸೌತೆಕಾಯಿ", "ಸೌತೆ", "ಸೌತೆಗಿಡ"],
        "hi": ["खीरा", "ककड़ी"]
    },
    "Bitter Gourd": {
        "en": ["bitter gourd", "bittergourd", "momordica charantia", "karela"],
        "kn": ["ಹಾಗಲಕಾಯಿ", "ಹಾಗಲ", "ಹಾಗಲಗಿಡ"],
        "hi": ["करेला"]
    },
    "Bottle Gourd": {
        "en": ["bottle gourd", "bottlegourd", "lagenaria siceraria", "lauki"],
        "kn": ["ಸೋರೆಕಾಯಿ", "ಸೋರೆ", "ಸೋರೆಗಿಡ"],
        "hi": ["लौकी", "घिया", "कद्दू सफेद"]
    },
    "Pumpkin": {
        "en": ["pumpkin", "cucurbita moschata", "squash"],
        "kn": ["ಕುಂಬಳಕಾಯಿ", "ಕುಂಬಳ", "ಸಿಹಿ ಕುಂಬಳ", "ಬೂದು ಕುಂಬಳ"],
        "hi": ["कद्दू", "सीताफल", "काशीफल"]
    },
    "Beans": {
        "en": ["beans", "french bean", "french beans", "field bean", "phaseolus vulgaris"],
        "kn": ["ಹುರುಳಿ", "ಹುರುಳಿಕಾಯಿ", "ಚಪ್ಪರದ ಅವರೆ", "ಅವರೆಕಾಯಿ", "ತಿಂಗಳಾವರೆ", "ಫ್ರೆಂಚ್ ಬೀನ್ಸ್"],
        "hi": ["बीन्स", "सेम", "फलियां", "राजमा"]
    },
    "Leafy Vegetables": {
        "en": ["leafy vegetable", "leafy vegetables", "spinach", "amaranth", "coriander", "fenugreek"],
        "kn": ["ಸೊಪ್ಪು", "ಪಾಲಕ್ ಸೊಪ್ಪು", "ದಂಟು ಸೊಪ್ಪು", "ಕೊತ್ತಂಬರಿ", "ಮೆಂತೆ ಸೊಪ್ಪು", "ಹರಿವೆ ಸೊಪ್ಪು"],
        "hi": ["पत्तेदार सब्जियां", "पालक", "चौलाई", "धनिया", "मेथी"]
    },

    # --- Field Crops ---
    "Ragi": {
        "en": ["ragi", "finger millet", "eleusine coracana", "mandua"],
        "kn": ["ರಾಗಿ", "ರಾಗಿಬೆಳೆ", "ರಾಗಿ ತೆನೆ", "ಮುದ್ದೆ ರಾಗಿ"],
        "hi": ["रागी", "मंडुआ", "मडुआ"]
    },
    "Red Gram": {
        "en": ["red gram", "redgram", "pigeon pea", "pigeonpea", "cajanus cajan", "tur", "arhar"],
        "kn": ["ತೊಗರಿ", "ತೊಗರಿಬೇಳೆ", "ತೊಗರಿಕಾಳು", "ತೊಗರಿಗಿಡ"],
        "hi": ["अरहर", "तुर", "तुअर", "लाल चना"]
    },
    "Paddy": {
        "en": ["paddy", "rice", "oryza sativa", "dhan"],
        "kn": ["ಭತ್ತ", "ಭತ್ತದ ಬೆಳೆ", "ಅಕ್ಕಿ", "ನೆಲ್ಲು"],
        "hi": ["धान", "चावल"]
    },
    "Maize": {
        "en": ["maize", "corn", "sweet corn", "zea mays", "makka"],
        "kn": ["ಮೆಕ್ಕೆಜೋಳ", "ಮುಸುಕಿನ ಜೋಳ", "ಮಕ್ಕೆಜೋಳ", "ಜೋಳದ ತೆನೆ"],
        "hi": ["मक्का", "भुट्टा"]
    },
    "Soybean": {
        "en": ["soybean", "soya", "soyabean", "glycine max"],
        "kn": ["ಸೋಯಾಬೀನ್", "ಸೋಯಾ ಅವರೇಕಾಳು", "ಸೋಯಾ"],
        "hi": ["सोयाबीन", "सोया"]
    },
    "Cotton": {
        "en": ["cotton", "gossypium", "kapas"],
        "kn": ["ಹತ್ತಿ", "ಹತ್ತಿ ಬೆಳೆ", "ಕಪಾಸ್"],
        "hi": ["कपास", "रूई"]
    },
    "Groundnut": {
        "en": ["groundnut", "peanut", "peanuts", "arachis hypogaea", "earthnut"],
        "kn": ["ಕಡಲೆಕಾಯಿ", "ನೆಲಗಡಲೆ", "ಶೇಂಗಾ", "ಕಡ್ಲೆಕಾಯಿ"],
        "hi": ["मूंगफली", "मूँगफली", "सिंगदाना"]
    },
    "Chickpea": {
        "en": ["chickpea", "bengal gram", "cicer arietinum", "chana", "gram"],
        "kn": ["ಕಡಲೆ", "ಕಡಲೆಕಾಳು", "ಕಡ್ಲೆ", "ಕಡಲೆಬೇಳೆ"],
        "hi": ["चना", "छोला", "बंगाल ग्राम"]
    },
    "Green Gram": {
        "en": ["green gram", "greengram", "mung", "moong", "vigna radiata"],
        "kn": ["ಹೆಸರುಕಾಳು", "ಹೆಸರು", "ಹೆಸರುಬೇಳೆ"],
        "hi": ["मूंग", "मूँग", "हरी मूंग"]
    },
    "Black Gram": {
        "en": ["black gram", "blackgram", "urad", "vigna mungo"],
        "kn": ["ಉದ್ದಿನಕಾಳು", "ಉದ್ದು", "ಉದ್ದಿನಬೇಳೆ"],
        "hi": ["उड़द", "उडद", "माह"]
    },
    "Sorghum": {
        "en": ["sorghum", "jowar", "great millet", "sorghum bicolor"],
        "kn": ["ಜೋಳ", "ಬಿಳಿ ಜೋಳ", "ತೆಳ್ಳಂಜೋಳ"],
        "hi": ["ज्वार", "चरी"]
    },

    # --- Fruit Crops ---
    "Banana": {
        "en": ["banana", "plantain", "musa", "kela"],
        "kn": ["ಬಾಳೆ", "ಬಾಳೆಹಣ್ಣು", "ಬಾಳೆಗಿಡ", "ಬಾಳೆತೋಟ", "ಏಲಕ್ಕಿ ಬಾಳೆ"],
        "hi": ["केला", "केले का पेड़"]
    },
    "Mango": {
        "en": ["mango", "mangoes", "mangifera indica", "aam"],
        "kn": ["ಮಾವಿನಹಣ್ಣು", "ಮಾವು", "ಮಾವಿನ ಮರ", "ಮಾವಿನತೋಟ", "ಬಾದಾಮಿ ಮಾವು"],
        "hi": ["आम", "आम का पेड़"]
    },
    "Papaya": {
        "en": ["papaya", "pawpaw", "carica papaya", "papita"],
        "kn": ["ಪಪ್ಪಾಯಿ", "ಪರಂಗಿಹಣ್ಣು", "ಪಪ್ಪಾಯ", "ಪರಂಗಿ"],
        "hi": ["पपीता"]
    },
    "Grapes": {
        "en": ["grape", "grapes", "grapevine", "vitis vinifera", "angur"],
        "kn": ["ದ್ರಾಕ್ಷಿ", "ದ್ರಾಕ್ಷಾತೋಟ", "ದ್ರಾಕ್ಷಿ ಹಣ್ಣು", "ಅಂಗೂರ್"],
        "hi": ["अंगूर", "द्राक्षा"]
    },
    "Citrus": {
        "en": ["citrus", "lemon", "lime", "acid lime", "sweet orange", "mosambi", "nimbu"],
        "kn": ["ಲಿಂಬೆ", "ನಿಂಬೆ", "ನಿಂಬೆಹಣ್ಣು", "ಮೋಸಂಬಿ", "ಕಿತ್ತಳೆ", "ನಿಂಬೆಗಿಡ"],
        "hi": ["नींबू", "निम्बू", "मौसमी", "संतरा", "नीम्बू"]
    },
    "Pomegranate": {
        "en": ["pomegranate", "punica granatum", "anar", "dalimbe"],
        "kn": ["ದಾಳಿಂಬೆ", "ದಾಳಿಂಬೆತೋಟ", "ದಾಳಿಂಬೆಹಣ್ಣು", "ದಾಳಿಂಬಿ"],
        "hi": ["अनार"]
    }
}

class CropDetector:
    """
    Multilingual Crop Detection and Context Resolution Engine.
    Identifies crop entities mentioned in text and resolves retrieval priorities.
    """

    def __init__(self):
        # Build normalized lookup patterns for rapid matching
        self._patterns: List[Tuple[str, re.Pattern]] = []
        for canonical, lang_map in CROP_TAXONOMY.items():
            all_aliases: Set[str] = set()
            for aliases in lang_map.values():
                for a in aliases:
                    all_aliases.add(a.strip().lower())

            # Sort by length descending to match longest phrases first (e.g., 'sweet corn' before 'corn')
            sorted_aliases = sorted(all_aliases, key=len, reverse=True)
            # Create regex with boundary handling for English and direct substring for Indic
            escaped = [re.escape(a) for a in sorted_aliases]
            # Pattern matches word boundaries for ascii, and plain boundaries for unicode
            regex_str = r"(?:(?<=[\s\b\p{P}]|^)|(?<=[^\w]))(?:" + "|".join(escaped) + r")(?:(?=[\s\b\p{P}]|$)|(?=[^\w]))"
            # Fallback simple boundary regex compatible with standard python re
            simple_regex = r"(?:\b|\b|^|\s)(" + "|".join(escaped) + r")(?:\b|\b|$|\s|[.,?!;:])"
            try:
                compiled = re.compile(simple_regex, re.IGNORECASE)
                self._patterns.append((canonical, compiled))
            except Exception:
                # Direct case-insensitive match
                pass

    def detect_crops_in_text(self, text: str) -> List[str]:
        """
        Detects all distinct canonical crops explicitly mentioned in the input text.
        Returns a list of canonical English crop names in order of appearance.
        """
        if not text or not text.strip():
            return []

        cleaned = text.strip().lower()
        detected: List[str] = []

        for canonical, lang_map in CROP_TAXONOMY.items():
            matched = False
            for lang, aliases in lang_map.items():
                for alias in aliases:
                    alias_lower = alias.lower()
                    # Check substring or regex match
                    if len(alias_lower) <= 3:
                        # Short word requires word boundary to prevent false positives (e.g. 'tur' in 'return')
                        pattern = r"\b" + re.escape(alias_lower) + r"\b"
                        if re.search(pattern, cleaned, re.IGNORECASE):
                            matched = True
                            break
                    else:
                        if alias_lower in cleaned:
                            matched = True
                            break
                if matched:
                    break

            if matched and canonical not in detected:
                detected.append(canonical)

        return detected

    def resolve_crop_hint(
        self,
        query: str,
        farmer_current_crops: Optional[List[str]] = None
    ) -> Tuple[Optional[str], str]:
        """
        Resolves the appropriate crop hint for RAG retrieval.
        Returns:
            (crop_hint, source)
            where source is one of:
            - 'query_explicit': The user explicitly asked about this crop in their query.
            - 'query_multi': Multiple crops detected in query; no single crop bias is forced.
            - 'profile_fallback': No crop mentioned in query, so farmer's profile crop is used.
            - 'none': No crop detected in query or profile.
        """
        detected_in_query = self.detect_crops_in_text(query)

        # 1. Explicit single crop in query ALWAYS wins
        if len(detected_in_query) == 1:
            return detected_in_query[0], "query_explicit"

        # 2. Multiple crops in query: do not bias retrieval toward just one
        if len(detected_in_query) > 1:
            return None, "query_multi"

        # 3. No crop in query: fallback to farmer's primary current crop if available
        if farmer_current_crops and len(farmer_current_crops) > 0:
            primary_crop = farmer_current_crops[0].strip()
            # Normalize to canonical if possible
            canonical_candidates = self.detect_crops_in_text(primary_crop)
            if canonical_candidates:
                return canonical_candidates[0], "profile_fallback"
            return primary_crop, "profile_fallback"

        return None, "none"

crop_detector = CropDetector()
