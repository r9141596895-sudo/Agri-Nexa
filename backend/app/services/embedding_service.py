import hashlib
import logging
from typing import List, Union, Dict, Any
import numpy as np

from backend.app.core.config import settings

logger = logging.getLogger("krishi_mitra.embeddings")

# Cross-lingual agricultural concept bridge (Kannada / Hindi / English -> canonical concept token)
CROSS_LINGUAL_CONCEPTS: Dict[str, List[str]] = {
    "ragi": ["ragi", "finger", "millet", "ರಾಗಿ", "ರಾಗಿಬೆಳೆ", "रागी", "मंडुआ", "मडुआ"],
    "crop": ["crop", "crops", "plant", "ಬೆಳೆ", "ಬೆಳೆಗೆ", "ಗಿಡ", "फसल", "पौधा"],
    "fertilizer": ["fertilizer", "manure", "nutrient", "npk", "urea", "ಗೊಬ್ಬರ", "ರಸಗೊಬ್ಬರ", "ಕೊಟ್ಟಿಗೆ", "ಪೋಷಕಾಂಶ", "उर्वरक", "खाद", "पोषक"],
    "scientific": ["scientific", "agronomic", "ವೈಜ್ಞಾನಿಕ", "वैज्ञानिक"],
    "recommendation": ["recommend", "recommendation", "guideline", "advice", "ಶಿಫಾರಸು", "ಸಲಹೆ", "ಮಾರ್ಗದರ್ಶನ", "सिफारिश", "सलाह"],
    "tomato": ["tomato", "tomatoes", "ಟೊಮೆಟೊ", "ಟೊಮೇಟೊ", "ಟೊಮಾಟೊ", "टमाटर"],
    "disease": ["disease", "blight", "wilt", "rot", "spot", "curl", "virus", "ರೋಗ", "ಮಚ್ಚೆ", "ಸೊರಗು", "ಮುದುರು", "रोग", "झुलसा", "म्लानि"],
    "pest": ["pest", "borer", "insect", "whitefly", "ಕೀಟ", "ಹುಳು", "कीट", "इल्ली"],
    "paddy": ["paddy", "rice", "ಭತ್ತ", "ಭತ್ತದ", "धान", "चावल"],
    "soil": ["soil", "ph", "ಮಣ್ಣು", "ಮಣ್ಣಿನ", "मिट्टी", "मृदा"],
    "water": ["water", "irrigation", "drip", "ನೀರು", "ನೀರಾವರಿ", "ಸಿಂಪಡಿಸಿ", "पानी", "सिंचाई"],
    "yield": ["yield", "production", "harvest", "ಇಳುವರಿ", "ಉತ್ಪಾದನೆ", "उपज", "उत्पादन"],
    "redgram": ["redgram", "pigeonpea", "tur", "arhar", "ತೊಗರಿ", "अरहर", "तुर"],
    "maize": ["maize", "corn", "ಮೆಕ್ಕೆಜೋಳ", "मक्का"],
    "onion": ["onion", "ಈರುಳ್ಳಿ", "ಉಳ್ಳಾಗಡ್ಡಿ", "प्याज"],
    "chilli": ["chilli", "chili", "ಮೆಣಸಿನಕಾಯಿ", "ಮೆಣಸು", "मिर्च"],
    "okra": ["okra", "bhendi", "bhindi", "ಬೆಂಡೆ", "ಬೆಂಡೆಕಾಯಿ", "भिंडी"],
    "pomegranate": ["pomegranate", "ದಾಳಿಂಬೆ", "अनार"],
    "banana": ["banana", "ಬಾಳೆ", "केला"],
    "cotton": ["cotton", "ಹತ್ತಿ", "कपास"],
    "groundnut": ["groundnut", "peanut", "ಕಡಲೆಕಾಯಿ", "ಶೇಂಗಾ", "मूंगफली"],
    "management": ["control", "manage", "management", "treatment", "spray", "ನಿಯಂತ್ರಣ", "ಹತೋಟಿ", "ನಿರ್ವಹಣೆ", "नियंत्रण", "रोकथाम", "दवा"],
}


class LocalMultilingualVectorizer:
    """
    Deterministic multilingual character, subword, and cross-lingual concept vectorizer.
    Guarantees fast, robust, offline-capable 384-dimensional dense semantic embeddings
    for Kannada, Hindi, English, and agricultural terminology without network dependency.
    """

    def __init__(self, dimension: int = 384):
        self.dimension = dimension

    def _tokenize(self, text: str) -> List[str]:
        cleaned = text.lower().replace("\n", " ")
        tokens: List[str] = []
        words = [w.strip(".,?!;:()[]{}\"'") for w in cleaned.split() if w.strip()]
        for w in words:
            if not w:
                continue
            tokens.append(f"w_{w}")
            # Map to shared cross-lingual concept tokens
            for concept, variants in CROSS_LINGUAL_CONCEPTS.items():
                if any(v in w for v in variants):
                    # Weight canonical agricultural concept strongly across scripts
                    tokens.extend([f"c_{concept}"] * 3)
            # Character n-grams (3-gram and 4-gram)
            for n in (3, 4):
                if len(w) >= n:
                    for i in range(len(w) - n + 1):
                        tokens.append(f"ng_{w[i:i+n]}")
        return tokens

    def embed_text(self, text: str) -> List[float]:
        vec = np.zeros(self.dimension, dtype=np.float32)
        tokens = self._tokenize(text)
        if not tokens:
            return vec.tolist()

        for t in tokens:
            h = int(hashlib.md5(t.encode("utf-8")).hexdigest()[:8], 16)
            idx = h % self.dimension
            sign = 1.0 if ((h >> 16) & 1) == 0 else -1.0
            vec[idx] += sign

        norm = np.linalg.norm(vec)
        if norm > 1e-8:
            vec = vec / norm
        return vec.tolist()

    def embed_batch(self, texts: List[str]) -> List[List[float]]:
        return [self.embed_text(t) for t in texts]


class EmbeddingService:
    """
    Unified Embedding Service supporting FastEmbed with fallback to LocalMultilingualVectorizer.
    """

    def __init__(self):
        self.provider = settings.EMBEDDING_PROVIDER.lower()
        self.model_name = settings.EMBEDDING_MODEL_NAME
        self.dimension = settings.EMBEDDING_DIMENSION
        self.local_engine = LocalMultilingualVectorizer(dimension=self.dimension)
        self._fastembed_model = None
        self._init_attempted = False

    def _get_fastembed_model(self):
        if self.provider != "fastembed":
            return None
        if self._fastembed_model is not None:
            return self._fastembed_model
        if self._init_attempted:
            return None

        self._init_attempted = True
        try:
            from fastembed import TextEmbedding
            logger.info("Initializing FastEmbed with model: %s", self.model_name)
            self._fastembed_model = TextEmbedding(model_name=self.model_name)
            return self._fastembed_model
        except Exception as e:
            logger.warning("FastEmbed loading skipped (%s). Using local multilingual vectorizer.", str(e))
            return None

    def get_runtime_status(self) -> Dict[str, Any]:
        active_engine = "LocalMultilingualVectorizer"
        if self.provider == "fastembed" and self._get_fastembed_model() is not None:
            active_engine = f"FastEmbed ({self.model_name})"
        return {
            "provider": self.provider,
            "active_engine": active_engine,
            "model_name": self.model_name,
            "dimension": self.dimension,
        }

    def embed_text(self, text: str) -> List[float]:
        if not text or not text.strip():
            return [0.0] * self.dimension

        if self.provider == "fastembed":
            model = self._get_fastembed_model()
            if model:
                try:
                    embeddings = list(model.embed([text]))
                    vec = np.array(embeddings[0], dtype=np.float32)
                    norm = np.linalg.norm(vec)
                    if norm > 1e-8:
                        vec = vec / norm
                    return vec.tolist()
                except Exception as err:
                    logger.warning("FastEmbed embedding failed: %s. Falling back to local vectorizer.", str(err))

        return self.local_engine.embed_text(text)

    def embed_batch(self, texts: List[str]) -> List[List[float]]:
        if not texts:
            return []

        if self.provider == "fastembed":
            model = self._get_fastembed_model()
            if model:
                try:
                    raw_embs = list(model.embed(texts))
                    normalized_embs = []
                    for emb in raw_embs:
                        vec = np.array(emb, dtype=np.float32)
                        norm = np.linalg.norm(vec)
                        if norm > 1e-8:
                            vec = vec / norm
                        normalized_embs.append(vec.tolist())
                    return normalized_embs
                except Exception as err:
                    logger.warning("FastEmbed batch failed: %s. Falling back to local vectorizer.", str(err))

        return self.local_engine.embed_batch(texts)

    @staticmethod
    def compute_similarity(vec_a: Union[List[float], np.ndarray], vec_b: Union[List[float], np.ndarray]) -> float:
        a = np.array(vec_a, dtype=np.float32)
        b = np.array(vec_b, dtype=np.float32)
        norm_a = np.linalg.norm(a)
        norm_b = np.linalg.norm(b)
        if norm_a < 1e-8 or norm_b < 1e-8:
            return 0.0
        similarity = float(np.dot(a, b) / (norm_a * norm_b))
        return max(-1.0, min(1.0, similarity))


embedding_service = EmbeddingService()
