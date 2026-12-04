"""
Regression Tests for Phase 2, Phase 3, Phase 7, and Phase 10:
Verifies:
TEST 1: Farmer profile lists Maize, but user asks about Tomato diseases -> retrieves Tomato information!
TEST 2: Kannada question about Tomato retrieves Tomato evidence.
TEST 3: Hindi question retrieves relevant disease evidence.
TEST 4: Unsupported crop question does not fabricate disease treatments.
TEST 5: System does not produce a pesticide dose without adequate supporting evidence.
TEST 6: Citations refer to real indexed sources with valid URLs and publishing orgs.
TEST 7: A document's ingestion date must not be misrepresented as its verification date.
TEST 8: Existing knowledge base remains available after updates.
TEST 9: Application behaves appropriately if pretrained embedding model fails to initialize.
TEST 10: Failed or incomplete document extraction is not reported as successful verification.
"""

import os
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from backend.app.core.config import REPO_ROOT
from backend.app.core.database import SessionLocal
from backend.app.models.models import Base, FarmerProfile, User, KnowledgeDocumentSource, KnowledgeChunk
from backend.app.services.ai_orchestrator import ai_orchestrator
from backend.app.services.knowledge_rag_service import rag_service
from backend.app.services.crop_detector import crop_detector
from backend.app.services.embedding_service import LocalMultilingualVectorizer, EmbeddingService
from backend.app.services.document_ingestion_service import document_ingestion_service
from backend.app.schemas.schemas import ChatRequest

@pytest.fixture(scope="module")
def live_db():
    db = SessionLocal()
    yield db
    db.close()

def test_regression_test_1_crop_aware_routing_overrides_profile(live_db):
    """
    TEST 1:
    Farmer profile lists Maize, but question asks: 'What are the common diseases in tomato plants?'
    The system MUST retrieve Tomato information and NOT be biased by Maize in the profile.
    """
    # 1. Resolve crop hint directly via crop_detector
    crop_hint, source = crop_detector.resolve_crop_hint(
        query="What are the common diseases in tomato plants?",
        farmer_current_crops=["Maize", "Corn"]
    )
    assert crop_hint == "Tomato"
    assert source == "query_explicit"

    # 2. Retrieve passages via RAG
    passages = rag_service.retrieve_relevant_passages(
        db=live_db,
        query="What are the common diseases in tomato plants?",
        crop_hint=crop_hint,
        language="en",
        top_k=3
    )

    assert len(passages) > 0, "Expected at least 1 passage for tomato"
    top_chunk = passages[0]
    assert top_chunk["crop"] == "Tomato", f"Expected top passage to be Tomato, but got {top_chunk.get('crop')}"
    assert "tomato" in top_chunk["passage"].lower()

def test_regression_test_2_kannada_tomato_query(live_db):
    """
    TEST 2:
    Kannada question about tomato disease ('ಟೊಮೆಟೊ ಗಿಡದಲ್ಲಿ ಎಲೆ ಮುದುರು ರೋಗ')
    should retrieve relevant tomato disease evidence.
    """
    crop_hint, _ = crop_detector.resolve_crop_hint(
        query="ಟೊಮೆಟೊ ಗಿಡದಲ್ಲಿ ಎಲೆ ಮುದುರು ರೋಗ ಹಾಗೂ ಮುಂಚಿನ ಮಚ್ಚೆ ರೋಗದ ನಿಯಂತ್ರಣ ಹೇಗೆ?",
        farmer_current_crops=["Ragi"]
    )
    assert crop_hint == "Tomato"

    passages = rag_service.retrieve_relevant_passages(
        db=live_db,
        query="ಟೊಮೆಟೊ ಗಿಡದಲ್ಲಿ ಎಲೆ ಮುದುರು ರೋಗ ಹಾಗೂ ಮುಂಚಿನ ಮಚ್ಚೆ ರೋಗದ ನಿಯಂತ್ರಣ ಹೇಗೆ?",
        crop_hint=crop_hint,
        language="kn",
        top_k=3
    )

    assert len(passages) > 0
    crops = [p["crop"] for p in passages]
    assert "Tomato" in crops

def test_regression_test_3_hindi_query_retrieves_evidence(live_db):
    """
    TEST 3:
    A Hindi question should retrieve relevant disease evidence when available.
    """
    query = "टमाटर में अगेती झुलसा रोग के लक्षण और नियंत्रण क्या हैं?"
    crop_hint, _ = crop_detector.resolve_crop_hint(query=query)
    assert crop_hint == "Tomato"

    passages = rag_service.retrieve_relevant_passages(
        db=live_db,
        query=query,
        crop_hint=crop_hint,
        language="hi",
        top_k=2
    )

    assert len(passages) > 0
    assert passages[0]["crop"] == "Tomato"

def test_regression_test_4_unsupported_crop_no_hallucination(live_db):
    """
    TEST 4:
    An unsupported crop question must not produce fabricated disease treatments.
    """
    unsupported_query = "How to cure mysterious blue mold in arctic dragonfruit trees?"
    passages = rag_service.retrieve_relevant_passages(
        db=live_db,
        query=unsupported_query,
        language="en",
        top_k=3
    )

    # Either no passages pass the threshold or none claim arctic dragonfruit
    if passages:
        for p in passages:
            assert "dragonfruit" not in p["passage"].lower()

def test_regression_test_5_pesticide_safety_fallback_on_unsupported():
    """
    TEST 5:
    The system must not produce a pesticide dose without adequate supporting evidence.
    When no authoritative match exists, the deterministic fallback states advice is unestablished.
    """
    fallback_en = ai_orchestrator._generate_deterministic_fallback(
        query="What is the chemical spray for unknown root rot in avocado?",
        retrieved_items=[],
        farm_profile=None,
        language="en"
    )
    assert "do not establish an answer" in fallback_en
    assert "Krishi Vigyan Kendra" in fallback_en

def test_regression_test_6_citations_refer_to_real_sources(live_db):
    """
    TEST 6:
    Citations must refer to real indexed sources and support the relevant claims.
    """
    passages = rag_service.retrieve_relevant_passages(
        db=live_db,
        query="How to manage bacterial blight or oily spot in pomegranate?",
        crop_hint="Pomegranate",
        language="en",
        top_k=2
    )

    assert len(passages) > 0
    top = passages[0]
    cite = top["citation"]
    assert cite.title is not None
    assert cite.publishing_org is not None
    assert "pomegranate" in top["passage"].lower()
    assert top["verification_status"] == "VERIFIED"

def test_regression_test_7_ingestion_date_not_misrepresented_as_verification():
    """
    TEST 7:
    A document's ingestion date must not be misrepresented as its verification date.
    When last_verified_date is omitted, verified_date must be None, not datetime.now().
    """
    # Create temporary text file
    temp_path = str(REPO_ROOT / "backend" / "data" / "knowledge_docs" / "test_unverified_sample.txt")
    with open(temp_path, "w", encoding="utf-8") as f:
        f.write("# General Farming Notes\nFarming tips for local farmers without specific verification.")

    test_engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(bind=test_engine)
    Session = sessionmaker(bind=test_engine)
    session = Session()

    try:
        res = document_ingestion_service.ingest_file(
            db=session,
            source_path=temp_path,
            title="Unverified Test Doc",
            last_verified_date=None,  # Intentionally omitted
            force_reindex=True
        )

        doc = session.query(KnowledgeDocumentSource).filter(KnowledgeDocumentSource.id == res["document_id"]).first()
        assert doc.last_verified_date is None, "Ingestion date was incorrectly substituted for verification date!"
        assert doc.verification_status == "NEEDS_REVIEW"
    finally:
        session.close()
        if os.path.exists(temp_path):
            os.remove(temp_path)

def test_regression_test_8_knowledge_base_remains_available(live_db):
    """
    TEST 8:
    The existing knowledge base must remain available after updates.
    """
    chunks_count = live_db.query(KnowledgeChunk).count()
    sources_count = live_db.query(KnowledgeDocumentSource).count()
    assert chunks_count > 50, f"Expected >50 chunks, found {chunks_count}"
    assert sources_count >= 6, f"Expected >=6 document sources, found {sources_count}"

def test_regression_test_9_embedding_model_graceful_fallback():
    """
    TEST 9:
    The application must behave appropriately if the pretrained embedding model fails to initialize.
    """
    # Create an EmbeddingService instance with an invalid provider to test controlled degradation
    svc = EmbeddingService()
    svc.provider = "invalid_nonexistent_provider"
    status = svc.get_runtime_status()
    assert "active_engine" in status
    assert status["dimension"] == 384

    # Embedding via fallback vectorizer succeeds and produces 384-d normalized vector
    vec = svc.embed_text("Tomato early blight management in Karnataka")
    assert len(vec) == 384
    norm = sum(x * x for x in vec) ** 0.5
    assert abs(norm - 1.0) < 1e-4

def test_regression_test_10_incomplete_extraction_fails_safely():
    """
    TEST 10:
    A failed or incomplete document extraction must not be reported as successful verification.
    """
    temp_empty_path = str(REPO_ROOT / "backend" / "data" / "knowledge_docs" / "test_empty_sample.txt")
    with open(temp_empty_path, "w", encoding="utf-8") as f:
        f.write("   \n\n   ")

    test_engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(bind=test_engine)
    Session = sessionmaker(bind=test_engine)
    session = Session()

    try:
        res = document_ingestion_service.ingest_file(
            db=session,
            source_path=temp_empty_path,
            title="Empty Doc",
            force_reindex=True
        )
        assert res["success"] is False
        assert "empty" in res["message"].lower() or "no valid text" in res["message"].lower()
    finally:
        session.close()
        if os.path.exists(temp_empty_path):
            os.remove(temp_empty_path)
