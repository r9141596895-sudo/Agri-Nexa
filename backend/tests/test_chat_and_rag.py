import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from backend.app.models.models import Base, AgriculturalSource, KnowledgeDocument
from backend.app.services.knowledge_rag_service import rag_service
from backend.app.services.ai_orchestrator import ai_orchestrator
from backend.app.schemas.schemas import ChatRequest

@pytest.fixture
def test_db_rag():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(bind=engine)
    Session = sessionmaker(bind=engine)
    db = Session()

    source = AgriculturalSource(
        title="UASB Ragi Cultivation Guidelines",
        publishing_org="UAS Bangalore",
        url="https://uasbangalore.edu.in",
        topic="Nutrients",
        language="kn"
    )
    db.add(source)
    db.commit()
    db.refresh(source)

    doc = KnowledgeDocument(
        source_id=source.id,
        topic="Ragi Fertilizer",
        title="ರಾಗಿ ಗೊಬ್ಬರ ನಿರ್ವಹಣೆ",
        content_en="Apply 5 tons of FYM and recommended NPK for ragi.",
        content_kn="ರಾಗಿ ಬೆಳೆಗೆ 5 ಟನ್ ಕೊಟ್ಟಿಗೆ ಗೊಬ್ಬರ ಮತ್ತು ಶಿಫಾರಸು ಮಾಡಿದ ರಸಗೊಬ್ಬರ ನೀಡಿ.",
        keywords=["ರಾಗಿ", "ragi", "ಗೊಬ್ಬರ"]
    )
    db.add(doc)
    db.commit()

    yield db
    db.close()

def test_rag_retrieval(test_db_rag):
    results = rag_service.retrieve_relevant_passages(
        db=test_db_rag,
        query="ರಾಗಿ ಬೆಳೆಗೆ ಎಷ್ಟು ಗೊಬ್ಬರ ಹಾಕಬೇಕು?",
        language="kn"
    )

    assert len(results) > 0
    top = results[0]
    assert top["source_org"] == "UAS Bangalore"
    assert "ರಾಗಿ" in top["title"]
    assert top["citation"].title == "ರಾಗಿ ಗೊಬ್ಬರ ನಿರ್ವಹಣೆ"

def test_ai_orchestrator_chat_fallback(test_db_rag):
    req = ChatRequest(
        message="ರಾಗಿ ಬೆಳೆಗೆ ಯಾವ ಗೊಬ್ಬರ ಉತ್ತಮ?",
        language="kn"
    )
    resp = ai_orchestrator.process_chat(db=test_db_rag, request=req)

    assert resp.conversation_id is not None
    assert len(resp.citations) > 0
    assert resp.citations[0].publishing_org == "UAS Bangalore"
    assert len(resp.follow_up_questions) > 0
    assert resp.language == "kn"
