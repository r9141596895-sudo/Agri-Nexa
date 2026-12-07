from pathlib import Path
from unittest.mock import patch
from fastapi.testclient import TestClient

from backend.app.core.config import REPO_ROOT, Settings, settings
from backend.app.core.database import SessionLocal
from backend.app.core.security import create_access_token
from backend.app.main import app
from backend.app.models.models import UploadedDocument, User
from backend.app.schemas.schemas import ChatRequest
from backend.app.services.ai_orchestrator import ai_orchestrator

client = TestClient(app)


def test_repo_root_anchored_paths():
    """Relative config paths resolve to REPO_ROOT regardless of process working directory."""
    custom = Settings(
        KNOWLEDGE_STORAGE_PATH="backend/data/knowledge_storage",
        ML_ARTIFACTS_PATH="backend/ml/artifacts",
        UPLOADS_PATH="uploads",
        DATABASE_URL="sqlite:///./krishi_mitra.db",
    )
    assert Path(custom.KNOWLEDGE_STORAGE_PATH) == (REPO_ROOT / "backend" / "data" / "knowledge_storage").resolve()
    assert Path(custom.ML_ARTIFACTS_PATH) == (REPO_ROOT / "backend" / "ml" / "artifacts").resolve()
    assert Path(custom.UPLOADS_PATH) == (REPO_ROOT / "uploads").resolve()
    assert custom.DATABASE_URL == f"sqlite:///{(REPO_ROOT / 'krishi_mitra.db').resolve()}"


def test_chat_requires_explicit_opt_in_before_calling_groq():
    """Default chat requests must stay on local RAG/fallback even when Groq is configured."""
    db = SessionLocal()
    try:
        with patch("backend.app.services.ai_orchestrator.groq_service.is_configured", return_value=True), \
             patch("backend.app.services.ai_orchestrator.groq_service.generate_chat_completion") as mock_groq:
            # 1. Default (allow_external_llm=False) -> zero external Groq calls
            default_req = ChatRequest(
                message="What are symptoms of early blight in tomato?",
                language="en",
            )
            local_resp = ai_orchestrator.process_chat(db=db, request=default_req)
            mock_groq.assert_not_called()
            assert local_resp.provider in ("rag_verified", "local_fallback")

            # 2. Explicit opt-in (allow_external_llm=True) -> calls Groq once
            mock_groq.return_value = {
                "success": True,
                "content": "Consult local KVK for early blight spray timing.",
                "provider": "groq",
            }
            opt_in_req = ChatRequest(
                message="What are symptoms of early blight in tomato?",
                language="en",
                allow_external_llm=True,
            )
            cloud_resp = ai_orchestrator.process_chat(db=db, request=opt_in_req)
            mock_groq.assert_called_once()
            assert cloud_resp.provider == "groq"
    finally:
        db.close()


def _create_user_headers(phone: str) -> tuple[int, dict]:
    db = SessionLocal()
    try:
        user = db.query(User).filter(User.phone_or_email == phone).first()
        if not user:
            user = User(
                phone_or_email=phone,
                hashed_password="test_hashed_password",
                full_name="Privacy Test Farmer",
                preferred_language="en",
                is_active=True,
            )
            db.add(user)
            db.commit()
            db.refresh(user)
        token = create_access_token({"sub": str(user.id), "phone": user.phone_or_email})
        return user.id, {"Authorization": f"Bearer {token}"}
    finally:
        db.close()


def test_document_upload_opt_in_size_limit_and_isolated_delete():
    """Document uploads avoid external Groq calls by default, enforce size caps, and isolate deletion by owner."""
    _, headers_owner = _create_user_headers("9990001111")
    _, headers_other = _create_user_headers("9990002222")

    # 1. Empty upload rejected cleanly
    empty_resp = client.post(
        "/api/v1/documents/upload",
        files={"file": ("empty_shc.txt", b"", "text/plain")},
        data={"document_category": "Soil Health Card", "language": "en"},
        headers=headers_owner,
    )
    assert empty_resp.status_code == 400

    # 2. Oversized upload rejected cleanly with 413
    with patch.object(settings, "MAX_UPLOAD_BYTES", 16):
        big_resp = client.post(
            "/api/v1/documents/upload",
            files={"file": ("oversize_shc.txt", b"x" * 64, "text/plain")},
            data={"document_category": "Soil Health Card", "language": "en"},
            headers=headers_owner,
        )
        assert big_resp.status_code == 413

    # 3. Default upload runs locally without calling Groq
    shc_bytes = b"SOIL HEALTH CARD\npH: 6.7\nAvailable Nitrogen (N): 90 kg/ha\n"
    with patch("backend.app.services.document_service.groq_service.is_configured", return_value=True), \
         patch("backend.app.services.document_service.groq_service.generate_chat_completion") as mock_doc_groq:
        upload_resp = client.post(
            "/api/v1/documents/upload",
            files={"file": ("privacy_shc.txt", shc_bytes, "text/plain")},
            data={"document_category": "Soil Health Card", "language": "en"},
            headers=headers_owner,
        )
        assert upload_resp.status_code == 200, upload_resp.text
        mock_doc_groq.assert_not_called()

    doc_id = upload_resp.json()["id"]
    db = SessionLocal()
    try:
        db_doc = db.query(UploadedDocument).filter(UploadedDocument.id == doc_id).first()
        assert db_doc is not None
        saved_disk_path = Path(db_doc.file_path)
        assert saved_disk_path.exists()
    finally:
        db.close()

    # 4. Different user cannot delete owner's document
    forbidden_del = client.delete(f"/api/v1/documents/{doc_id}", headers=headers_other)
    assert forbidden_del.status_code == 404
    assert saved_disk_path.exists()

    # 5. Owner can delete document from both DB and disk
    owner_del = client.delete(f"/api/v1/documents/{doc_id}", headers=headers_owner)
    assert owner_del.status_code == 200
    assert owner_del.json()["deleted"] is True
    assert not saved_disk_path.exists()


def test_cors_allows_vercel_and_blocks_unknown_origin():
    allowed = client.options(
        "/api/v1/auth/farmer-login",
        headers={
            "Origin": "https://agri-nexa-mu.vercel.app",
            "Access-Control-Request-Method": "POST",
        },
    )
    assert allowed.status_code == 200
    assert allowed.headers.get("access-control-allow-origin") == "https://agri-nexa-mu.vercel.app"

    blocked = client.options(
        "/api/v1/auth/farmer-login",
        headers={
            "Origin": "https://untrusted.example.com",
            "Access-Control-Request-Method": "POST",
        },
    )
    assert blocked.headers.get("access-control-allow-origin") is None

    from backend.app.main import build_cors_origins

    prod_origins = build_cors_origins("production", None, "http://localhost:5173")
    assert prod_origins == ["https://agri-nexa-mu.vercel.app"]
