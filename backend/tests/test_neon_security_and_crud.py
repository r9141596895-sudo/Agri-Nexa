from datetime import datetime, timezone
from fastapi.testclient import TestClient

from backend.app.core.config import Settings
from backend.app.core.database import SessionLocal, create_app_engine, ensure_schema_migrations
from backend.app.core.rate_limit import rate_limiter
from backend.app.core.security import create_access_token
from backend.app.main import app
from backend.app.models.models import Crop, User

client = TestClient(app)


def setup_module(module):
    from backend.app.core.database import engine
    ensure_schema_migrations(engine)


def _create_user_and_headers(phone: str, name: str = "Neon Test Farmer") -> tuple[int, dict]:
    db = SessionLocal()
    try:
        user = db.query(User).filter(User.phone_or_email == phone).first()
        if not user:
            user = User(
                phone_or_email=phone,
                hashed_password="hashed_pw_for_neon_tests",
                full_name=name,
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


def test_neon_database_url_alias_and_ssl():
    s = Settings(
        DATABASE_URL="sqlite:///./krishi_mitra.db",
        NEON_DATABASE_URL="postgres://user:pass@ep-demo.us-east-2.aws.neon.tech/neondb?sslmode=require",
    )
    assert s.DATABASE_URL.startswith("postgresql://user:pass@ep-demo.us-east-2.aws.neon.tech")
    eng = create_app_engine(s.DATABASE_URL)
    assert eng.dialect.name == "postgresql"


def test_health_reports_database_status_and_security_headers():
    resp = client.get("/api/v1/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["database_connected"] is True
    assert body["database_dialect"] in ("sqlite", "postgresql")
    assert "neon_postgresql" in body
    assert resp.headers.get("x-content-type-options") == "nosniff"
    assert resp.headers.get("x-frame-options") == "DENY"


def test_invalid_bearer_token_does_not_fallback_to_demo_user():
    bad_headers = {"Authorization": "Bearer definitely-invalid-token"}
    assert client.get("/api/v1/documents", headers=bad_headers).status_code == 401
    assert client.get("/api/v1/calendar/plans", headers=bad_headers).status_code == 401
    assert client.get("/api/v1/profile", headers=bad_headers).status_code == 401


def test_calendar_crud_and_chat_history_user_isolation():
    _, owner_headers = _create_user_and_headers("9700001111", "Owner Farmer")
    _, other_headers = _create_user_and_headers("9700002222", "Other Farmer")

    db = SessionLocal()
    try:
        crop = db.query(Crop).first()
        if not crop:
            crop = Crop(name_en="Test Ragi", name_kn="ರಾಗಿ", name_hi="रागी")
            db.add(crop)
            db.commit()
            db.refresh(crop)
        crop_id = crop.id
    finally:
        db.close()

    # 1. Create CropPlan & tasks
    create_resp = client.post(
        "/api/v1/calendar/plans",
        json={
            "crop_id": crop_id,
            "planting_date": datetime.now(timezone.utc).isoformat(),
            "total_area": 2.5,
        },
        headers=owner_headers,
    )
    assert create_resp.status_code == 200, create_resp.text
    plan = create_resp.json()
    plan_id = plan["id"]
    task_id = plan["tasks"][0]["id"]

    # 2. Other user cannot mutate owner's task or delete owner's plan
    assert (
        client.put(f"/api/v1/calendar/tasks/{task_id}/status?status=COMPLETED", headers=other_headers).status_code
        == 404
    )
    assert client.delete(f"/api/v1/calendar/plans/{plan_id}", headers=other_headers).status_code == 404

    # 3. Owner can complete task and delete plan
    ok_task = client.put(f"/api/v1/calendar/tasks/{task_id}/status?status=COMPLETED", headers=owner_headers)
    assert ok_task.status_code == 200
    assert ok_task.json()["status"] == "COMPLETED"

    del_resp = client.delete(f"/api/v1/calendar/plans/{plan_id}", headers=owner_headers)
    assert del_resp.status_code == 200
    assert del_resp.json()["deleted"] is True

    # 4. Private chat history is isolated by owner
    chat_resp = client.post(
        "/api/v1/chat",
        json={"message": "What are symptoms of early blight in tomato?", "language": "en"},
        headers=owner_headers,
    )
    assert chat_resp.status_code == 200
    conv_id = chat_resp.json()["conversation_id"]
    assert client.get(f"/api/v1/chat/history/{conv_id}", headers=other_headers).status_code == 404
    assert client.get(f"/api/v1/chat/history/{conv_id}", headers=owner_headers).status_code == 200


def test_market_refresh_without_api_key_does_not_fabricate():
    resp = client.post("/api/v1/market/refresh?state=Karnataka")
    assert resp.status_code == 200
    data = resp.json()
    assert data["refreshed"] is False
    assert data["live_api_configured"] is False


def test_rate_limiter_enforces_429_when_limit_exceeded():
    from fastapi import HTTPException

    key = "test:limit:check"
    rate_limiter._hits.pop(key, None)
    for _ in range(3):
        rate_limiter.check(key, max_requests=3, window_seconds=60)
    try:
        rate_limiter.check(key, max_requests=3, window_seconds=60)
        assert False, "Expected 429 HTTPException"
    except HTTPException as exc:
        assert exc.status_code == 429
    finally:
        rate_limiter._hits.pop(key, None)
