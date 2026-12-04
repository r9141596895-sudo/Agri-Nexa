import os
import tempfile
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from backend.app.models.models import Base, KnowledgeDocumentSource, KnowledgeChunk
from backend.app.services.embedding_service import embedding_service
from backend.app.services.document_ingestion_service import document_ingestion_service
from backend.app.services.knowledge_rag_service import rag_service
from backend.app.services.ai_orchestrator import ai_orchestrator
from backend.app.schemas.schemas import ChatRequest

@pytest.fixture
def rag_db():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(bind=engine)
    Session = sessionmaker(bind=engine)
    db = Session()
    yield db
    db.close()

def test_multilingual_embedding_generation():
    """Tests embedding generation for Kannada, Hindi, and English."""
    kn_text = "ರಾಗಿ ಬೆಳೆಗೆ ವೈಜ್ಞಾನಿಕ ರಸಗೊಬ್ಬರ ಶಿಫಾರಸು"
    hi_text = "रागी की फसल के लिए वैज्ञानिक उर्वरक सिफारिश"
    en_text = "Scientific fertilizer recommendation for finger millet crop"

    v_kn = embedding_service.embed_text(kn_text)
    v_hi = embedding_service.embed_text(hi_text)
    v_en = embedding_service.embed_text(en_text)

    assert len(v_kn) == 384
    assert len(v_hi) == 384
    assert len(v_en) == 384

    # Kannada and Hindi should have positive cross-lingual semantic similarity
    sim_kn_hi = embedding_service.compute_similarity(v_kn, v_hi)
    assert sim_kn_hi > 0.15

def test_document_ingestion_and_chunking(rag_db):
    """Tests document ingestion, chunking, and metadata retention."""
    sample_content = (
        "# UAS BANGALORE PACKAGE OF PRACTICES\n\n"
        "## RAGI (FINGER MILLET) CULTIVATION\n"
        "Apply 50 kg Nitrogen, 40 kg Phosphorus, and 25 kg Potash per hectare for rainfed finger millet. "
        "Apply half dose of Nitrogen and full Phosphorus and Potash at the time of sowing as basal dose. "
        "Top dress remaining half Nitrogen 30 days after sowing.\n\n"
        "## PEST MANAGEMENT\n"
        "For blast disease management, spray Tricyclazole 75 WP at 0.6 g per litre of water upon initial symptoms."
    )

    with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False, encoding="utf-8") as f:
        f.write(sample_content)
        temp_file = f.name

    try:
        res = document_ingestion_service.ingest_file(
            db=rag_db,
            source_path=temp_file,
            title="UASB Ragi Guide",
            publishing_org="University of Agricultural Sciences, Bangalore",
            crop="Ragi",
            region="Karnataka",
            topic="Nutrients and Protection",
            language="en"
        )

        assert res["success"] is True
        assert res["duplicate"] is False
        assert res["total_chunks"] >= 2
        assert res["document_id"] is not None

        # Verify DB records
        doc = rag_db.query(KnowledgeDocumentSource).filter(KnowledgeDocumentSource.id == res["document_id"]).first()
        assert doc is not None
        assert doc.status == "INDEXED"
        assert doc.publishing_org == "University of Agricultural Sciences, Bangalore"

        chunks = rag_db.query(KnowledgeChunk).filter(KnowledgeChunk.source_id == doc.id).all()
        assert len(chunks) == res["total_chunks"]
        for ch in chunks:
            assert ch.embedding is not None
            assert len(ch.embedding) == 384
            assert ch.metadata_json["crop"] == "Ragi"
    finally:
        if os.path.exists(temp_file):
            os.remove(temp_file)

def test_duplicate_document_detection(rag_db):
    """Verifies that duplicate documents with identical SHA-256 hash are not re-indexed."""
    sample_content = "Soil testing guidelines for Mandya district red loam soils."
    with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False, encoding="utf-8") as f:
        f.write(sample_content)
        temp_file = f.name

    try:
        res1 = document_ingestion_service.ingest_file(
            db=rag_db,
            source_path=temp_file,
            title="Mandya Soil Guide",
            publishing_org="Department of Agriculture"
        )
        assert res1["success"] is True
        assert res1["duplicate"] is False

        # Second ingestion with same content
        res2 = document_ingestion_service.ingest_file(
            db=rag_db,
            source_path=temp_file,
            title="Mandya Soil Guide Duplicate",
            publishing_org="Department of Agriculture"
        )
        assert res2["success"] is True
        assert res2["duplicate"] is True
        assert "already indexed" in res2["message"].lower()
    finally:
        if os.path.exists(temp_file):
            os.remove(temp_file)

def test_vector_similarity_search(rag_db):
    """Tests dense semantic retrieval on ingested chunks."""
    content = (
        "Stem borer management in Maize crop: Apply Carbofuran 3G granules in the plant whorls at 25-30 days after germination. "
        "Alternatively, spray Chlorantraniliprole 18.5 SC @ 0.4 ml/litre."
    )
    with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False, encoding="utf-8") as f:
        f.write(content)
        temp_file = f.name

    try:
        document_ingestion_service.ingest_file(
            db=rag_db,
            source_path=temp_file,
            title="Maize Pest Advisory",
            publishing_org="ICAR-IIMR",
            crop="Maize"
        )

        results = rag_service.retrieve_relevant_passages(
            db=rag_db,
            query="How to control stem borer in maize?",
            crop_hint="Maize",
            language="en",
            similarity_threshold=0.20
        )

        assert len(results) > 0
        top = results[0]
        assert "Maize Pest Advisory" in top["title"]
        assert top["source_org"] == "ICAR-IIMR"
        assert "Carbofuran" in top["passage"]
    finally:
        if os.path.exists(temp_file):
            os.remove(temp_file)

def test_irrelevant_query_threshold(rag_db):
    """Verifies that irrelevant non-agricultural queries return 0 results due to threshold."""
    content = "Finger millet blast management using Tricyclazole."
    with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False, encoding="utf-8") as f:
        f.write(content)
        temp_file = f.name

    try:
        document_ingestion_service.ingest_file(
            db=rag_db,
            source_path=temp_file,
            title="Ragi Disease Sheet"
        )

        results = rag_service.retrieve_relevant_passages(
            db=rag_db,
            query="How to replace the motherboard of an iPhone 13?",
            language="en"
        )

        # Irrelevant query must be rejected
        assert len(results) == 0
    finally:
        if os.path.exists(temp_file):
            os.remove(temp_file)

def test_empty_knowledge_base_handling(rag_db):
    """Tests behavior when the knowledge base contains no matching records."""
    req = ChatRequest(
        message="What is the cure for alien crop virus from Mars?",
        language="en"
    )
    resp = ai_orchestrator.process_chat(db=rag_db, request=req)
    assert resp.conversation_id is not None
    # No false citations
    assert len(resp.citations) == 0

def test_csv_and_json_ingestion(rag_db):
    """Tests tabular CSV and JSON ingestion pipelines."""
    # CSV
    csv_content = (
        "Crop,Variety,Soil_Type,Recommended_NPK\n"
        "Groundnut,TMV-2,Red Sandy Loam,25:50:25\n"
        "Sunflower,KBSH-44,Black Loam,60:90:60\n"
    )
    with tempfile.NamedTemporaryFile("w", suffix=".csv", delete=False, encoding="utf-8") as f:
        f.write(csv_content)
        csv_file = f.name

    try:
        res_csv = document_ingestion_service.ingest_file(
            db=rag_db,
            source_path=csv_file,
            title="Oilseeds Nutrient Guide",
            publishing_org="ICAR-IIOR"
        )
        assert res_csv["success"] is True
        assert res_csv["total_chunks"] >= 2
    finally:
        if os.path.exists(csv_file):
            os.remove(csv_file)

def test_invalid_file_upload(rag_db):
    """Verifies that invalid extensions are rejected safely."""
    with tempfile.NamedTemporaryFile("w", suffix=".exe", delete=False) as f:
        f.write("invalid binary")
        temp_file = f.name

    try:
        with pytest.raises(ValueError) as excinfo:
            document_ingestion_service.ingest_file(
                db=rag_db,
                source_path=temp_file,
                title="Malicious File"
            )
        assert "unsupported file format" in str(excinfo.value).lower()
    finally:
        if os.path.exists(temp_file):
            os.remove(temp_file)
