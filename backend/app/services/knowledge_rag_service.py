import logging
from typing import List, Dict, Any, Optional
from sqlalchemy.orm import Session
from backend.app.models.models import (
    AgriculturalSource,
    KnowledgeDocument,
    KnowledgeDocumentSource,
    KnowledgeChunk,
)
from backend.app.schemas.schemas import CitationItem
from backend.app.services.embedding_service import embedding_service
from backend.app.services.crop_detector import crop_detector

logger = logging.getLogger("krishi_mitra.rag")


class KnowledgeRAGService:
    """
    Authoritative Agricultural Knowledge Retrieval Service (RAG).
    Uses dense multilingual vector cosine similarity + crop-aware routing over
    indexed KnowledgeChunks, with graceful fallback to KnowledgeDocuments.
    """

    def retrieve_relevant_passages(
        self,
        db: Session,
        query: str,
        crop_hint: Optional[str] = None,
        district_hint: Optional[str] = None,
        topic_hint: Optional[str] = None,
        language: str = "kn",
        top_k: int = 3,
        similarity_threshold: float = 0.18,
    ) -> List[Dict[str, Any]]:
        if not query or not query.strip():
            return []

        # Detect crops directly mentioned in query if crop_hint wasn't provided
        detected_crops = crop_detector.detect_crops_in_text(query)
        effective_crop = crop_hint or (detected_crops[0] if len(detected_crops) == 1 else None)

        # 1. Search indexed KnowledgeChunk vector store
        chunks = (
            db.query(KnowledgeChunk)
            .join(KnowledgeDocumentSource)
            .filter(KnowledgeDocumentSource.status == "INDEXED")
            .all()
        )

        if chunks:
            query_vec = embedding_service.embed_text(query)
            scored_chunks: List[Dict[str, Any]] = []
            q_lower = query.lower()
            q_terms = [t.strip(".,?!'\"") for t in q_lower.split() if len(t.strip(".,?!'\"")) > 2]

            for ch in chunks:
                meta = ch.metadata_json or {}
                chunk_crop = meta.get("crop") or ch.source.crop
                # Infer crop from heading/content if source is a multi-crop handbook
                if not chunk_crop and ch.heading:
                    heading_crops = crop_detector.detect_crops_in_text(ch.heading)
                    if heading_crops:
                        chunk_crop = heading_crops[0]

                # Dense vector similarity
                vec_sim = 0.0
                if ch.embedding:
                    vec_sim = embedding_service.compute_similarity(query_vec, ch.embedding)

                # Lexical overlap boost (for exact terms/chemicals/disease names)
                content_lower = ch.content.lower()
                heading_lower = (ch.heading or "").lower()
                lexical_hits = sum(1 for t in q_terms if t in content_lower or t in heading_lower)
                lexical_bonus = min(0.25, lexical_hits * 0.05)

                score = vec_sim + lexical_bonus

                # Crop-aware routing boost or filter
                if effective_crop:
                    if chunk_crop and chunk_crop.lower() == effective_crop.lower():
                        score += 0.20
                    elif effective_crop.lower() in content_lower or effective_crop.lower() in heading_lower:
                        score += 0.15
                    elif chunk_crop and chunk_crop.lower() != effective_crop.lower():
                        # Penalize chunks explicitly tagged for a different crop
                        score -= 0.25

                if score >= similarity_threshold:
                    source_org = meta.get("publishing_org") or ch.source.publishing_org
                    source_url = meta.get("source_url") or ch.source.source_url
                    last_ver = meta.get("last_verified_date") or ch.source.last_verified_date
                    ver_status = meta.get("verification_status") or ch.source.verification_status or (
                        "VERIFIED" if last_ver else "NEEDS_REVIEW"
                    )
                    title = meta.get("document_title") or ch.source.title
                    if ch.heading and ch.heading not in title:
                        display_title = f"{title} — {ch.heading}"
                    else:
                        display_title = title

                    scored_chunks.append({
                        "score": float(score),
                        "doc_id": ch.source_id,
                        "chunk_id": ch.id,
                        "title": display_title,
                        "topic": meta.get("topic") or ch.source.topic,
                        "crop": chunk_crop,
                        "source_org": source_org,
                        "url": source_url,
                        "last_verified": last_ver,
                        "verification_status": ver_status,
                        "passage": ch.content[:950],
                        "citation": CitationItem(
                            title=display_title,
                            publishing_org=source_org,
                            url=source_url,
                            passage=ch.content[:250] + ("..." if len(ch.content) > 250 else ""),
                            last_verified=last_ver,
                        ),
                    })

            scored_chunks.sort(key=lambda x: x["score"], reverse=True)
            if scored_chunks:
                return scored_chunks[:top_k]

        # 2. Fallback to legacy KnowledgeDocument table (for lightweight unit tests / direct entries)
        query_lower = query.lower()
        terms = [t.strip() for t in query_lower.split() if len(t.strip()) > 2]
        docs = db.query(KnowledgeDocument).join(AgriculturalSource).all()
        scored_results = []

        for doc in docs:
            score = 0.0
            title_text = doc.title.lower()
            content_text = (doc.content_kn if language == "kn" else doc.content_en).lower()
            keywords = [k.lower() for k in (doc.keywords or [])]

            for term in terms:
                if term in title_text:
                    score += 0.30
                if any(term in k for k in keywords):
                    score += 0.25
                if term in content_text:
                    score += 0.15

            if effective_crop and doc.source.crop:
                if effective_crop.lower() in doc.source.crop.lower():
                    score += 0.30

            if topic_hint and topic_hint.lower() in doc.topic.lower():
                score += 0.20

            if score >= similarity_threshold:
                passage_text = doc.content_kn if language == "kn" else doc.content_en
                scored_results.append({
                    "score": float(score),
                    "doc_id": doc.id,
                    "title": doc.title,
                    "topic": doc.topic,
                    "crop": doc.source.crop,
                    "source_org": doc.source.publishing_org,
                    "url": doc.source.url,
                    "last_verified": doc.source.last_verified_date,
                    "verification_status": "VERIFIED" if doc.source.last_verified_date else "NEEDS_REVIEW",
                    "passage": passage_text[:800],
                    "citation": CitationItem(
                        title=doc.title,
                        publishing_org=doc.source.publishing_org,
                        url=doc.source.url,
                        passage=passage_text[:250] + "...",
                        last_verified=doc.source.last_verified_date,
                    ),
                })

        scored_results.sort(key=lambda x: x["score"], reverse=True)
        return scored_results[:top_k]


rag_service = KnowledgeRAGService()
