from datetime import date, timedelta
from pathlib import Path
import tempfile
import xml.etree.ElementTree as ET

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import sessionmaker

from backend.app.core.database import Base, SessionLocal, engine, ensure_schema_migrations
from backend.app.core.security import create_access_token
from backend.app.db.migrate_sqlite_to_neon import migrate_sqlite_to_target
from backend.app.main import app
from backend.app.models.models import ProduceLot, UploadedDocument, User
from backend.app.services import produce_quality_service

client = TestClient(app)


def setup_module(module):
    ensure_schema_migrations(engine)


def _create_test_user(phone: str, name: str = "Test Farmer") -> tuple[int, dict]:
    db = SessionLocal()
    try:
        user = db.query(User).filter(User.phone_or_email == phone).first()
        if not user:
            user = User(
                phone_or_email=phone,
                hashed_password="hashed_pw_for_tests",
                full_name=name,
                preferred_language="kn",
                is_active=True,
            )
            db.add(user)
            db.commit()
            db.refresh(user)
        token = create_access_token({"sub": str(user.id), "phone": user.phone_or_email})
        return user.id, {"Authorization": f"Bearer {token}"}
    finally:
        db.close()


def test_standards_catalog_traceability_and_localization():
    resp = client.get("/api/v1/market/quality-standards")
    assert resp.status_code == 200
    standards = resp.json()
    commodities = {s["commodity"]: s for s in standards}
    assert {"Tomato", "Onion", "Mango", "Banana", "Pomegranate", "Table Grapes"}.issubset(commodities.keys())

    for std in standards:
        assert std["source_url"].startswith("https://")
        assert std["publication_date"]
        assert std["license_info"]
        assert std["notes_en"] and std["notes_kn"] and std["notes_hi"]
        assert len(std["criteria"]) >= 3
        for c in std["criteria"]:
            assert c["label_en"] and c["label_kn"] and c["label_hi"]
            assert c["guidance_en"] and c["guidance_kn"] and c["guidance_hi"]
            assert c["standard_clause_ref"]


def test_auth_required_for_private_produce_lot_endpoints():
    assert client.get("/api/v1/market/lots/mine").status_code == 401
    assert client.post("/api/v1/market/lots", json={}).status_code == 401
    assert client.patch("/api/v1/market/lots/1", json={}).status_code == 401
    assert client.delete("/api/v1/market/lots/1").status_code == 401


def test_create_lot_evidence_rules_isolation_and_public_privacy():
    owner_id, owner_headers = _create_test_user("9800001111", name="Ramesh PrivateName")
    other_id, other_headers = _create_test_user("9800002222", name="Suresh Other")

    # Seed one document for owner and one for other user
    db = SessionLocal()
    try:
        owner_doc = UploadedDocument(
            user_id=owner_id,
            file_name="apmc_slip_owner.txt",
            file_type="text/plain",
            file_path="/tmp/apmc_slip_owner.txt",
            document_category="APMC Lot Slip",
            ocr_status="SUCCESS",
        )
        other_doc = UploadedDocument(
            user_id=other_id,
            file_name="other_doc.txt",
            file_type="text/plain",
            file_path="/tmp/other_doc.txt",
            document_category="APMC Lot Slip",
            ocr_status="SUCCESS",
        )
        db.add_all([owner_doc, other_doc])
        db.commit()
        db.refresh(owner_doc)
        db.refresh(other_doc)
        owner_doc_id = owner_doc.id
        other_doc_id = other_doc.id
    finally:
        db.close()

    today = date.today().isoformat()

    # 1. Farmer cannot attach another user's document
    cross_doc_resp = client.post(
        "/api/v1/market/lots",
        json={
            "commodity": "Tomato",
            "variety": "Arka Rakshak",
            "harvest_date": today,
            "approximate_origin_state": "Karnataka",
            "approximate_origin_district": "Kolar",
            "supporting_document_id": other_doc_id,
            "quality_observations": {
                "commercial_type": "round",
                "equatorial_diameter_mm": 48,
                "firmness_soundness": "firm_sound",
                "cracking_defects": "none_superficial",
                "clean_pest_free": True,
            },
        },
        headers=owner_headers,
    )
    assert cross_doc_resp.status_code == 404

    # 2. Client attempting to spoof evidence_status="INDEPENDENTLY_VERIFIED" or "VERIFIED" is ignored -> stays SELF_REPORTED
    create_resp = client.post(
        "/api/v1/market/lots?origin=https://agri-nexa-mu.vercel.app",
        json={
            "commodity": "Tomato",
            "variety": "Arka Rakshak",
            "harvest_date": today,
            "quantity_value": 12.5,
            "quantity_unit": "Quintals",
            "approximate_origin_state": "Karnataka",
            "approximate_origin_district": "Kolar",
            "evidence_status": "INDEPENDENTLY_VERIFIED",
            "quality_observations": {
                "commercial_type": "round",
                "equatorial_diameter_mm": 48,
                "firmness_soundness": "firm_sound",
                "cracking_defects": "none_superficial",
                "ripeness_stage": "turning_pink",
                "clean_pest_free": True,
            },
            "evidence_notes": "Sorted in ventilated crates.",
            "is_public": True,
        },
        headers=owner_headers,
    )
    assert create_resp.status_code == 200, create_resp.text
    lot = create_resp.json()
    assert lot["evidence_status"] == "SELF_REPORTED"
    assert "Not Independently Inspected" in lot["evidence_label"]
    assert lot["indicative_grade"] == "Extra Class (Indicative)"
    assert lot["verified_by_name"] is None
    assert lot["market_context_snapshot"]["context_only"] is True
    assert "NOT proof" in lot["market_context_snapshot"]["disclaimer"]
    assert "qr_svg" in lot and "<svg" in lot["qr_svg"]

    lot_id = lot["id"]
    share_token = lot["share_token"]

    # 3. Other user cannot see, edit, or delete owner's lot
    other_list = client.get("/api/v1/market/lots/mine", headers=other_headers)
    assert other_list.status_code == 200
    assert all(item["id"] != lot_id for item in other_list.json())

    assert client.patch(
        f"/api/v1/market/lots/{lot_id}",
        json={"variety": "Hacked"},
        headers=other_headers,
    ).status_code == 404
    assert client.delete(f"/api/v1/market/lots/{lot_id}", headers=other_headers).status_code == 404

    # 4. Attaching owner's supporting document moves status to DOCUMENT_SUPPORTED (still NOT VERIFIED)
    patch_resp = client.patch(
        f"/api/v1/market/lots/{lot_id}",
        json={"supporting_document_id": owner_doc_id},
        headers=owner_headers,
    )
    assert patch_resp.status_code == 200
    patched = patch_resp.json()
    assert patched["evidence_status"] == "DOCUMENT_SUPPORTED"
    assert "Not Independently Verified" in patched["evidence_label"]
    assert patched["supporting_document_name"] == "apmc_slip_owner.txt"

    # 5. Public share endpoint hides PII, coordinates, and filename
    pub_resp = client.get(f"/api/v1/market/lots/public/{share_token}")
    assert pub_resp.status_code == 200
    pub_data = pub_resp.json()
    raw_text = str(pub_data)
    assert "Ramesh PrivateName" not in raw_text
    assert "9800001111" not in raw_text
    assert "apmc_slip_owner.txt" not in raw_text
    for forbidden_key in ("user_id", "phone_or_email", "full_name", "village", "latitude", "longitude"):
        assert forbidden_key not in pub_data
    assert pub_data["approximate_origin_label"] == "Kolar, Karnataka"
    assert pub_data["has_supporting_document"] is True
    assert pub_data["supporting_document_category"] == "APMC Lot Slip"
    assert "do not independently prove" in pub_data["share_disclaimer"]

    # 6. QR SVG endpoint returns valid XML SVG encoding the expected share URL
    qr_resp = client.get(
        f"/api/v1/market/lots/public/{share_token}/qr.svg?origin=https://agri-nexa-mu.vercel.app"
    )
    assert qr_resp.status_code == 200
    assert qr_resp.headers["content-type"].startswith("image/svg+xml")
    expected_url = f"https://agri-nexa-mu.vercel.app/?lot={share_token}"
    assert expected_url in qr_resp.text

    svg_root = ET.fromstring(qr_resp.text)
    assert svg_root.tag.endswith("svg")
    rects = [el for el in svg_root if el.tag.endswith("rect")]
    assert len(rects) > 50  # Background + QR module rects

    # 7. Independent verification transition and automatic reset on farmer edit
    db = SessionLocal()
    try:
        db_lot = db.query(ProduceLot).filter(ProduceLot.id == lot_id).first()
        produce_quality_service.apply_independent_verification(
            db_lot,
            verifier_name="Dr. K. M. Ramesh",
            verifier_role="Authorized DMI Grader",
            verification_reference="DMI-KLR-2026-0042",
        )
        db.commit()
    finally:
        db.close()

    verified_pub = client.get(f"/api/v1/market/lots/public/{share_token}").json()
    assert verified_pub["evidence_status"] == "INDEPENDENTLY_VERIFIED"
    assert verified_pub["verified_by_name"] == "Dr. K. M. Ramesh"
    assert verified_pub["verification_reference"] == "DMI-KLR-2026-0042"

    # Editing quality observations resets INDEPENDENTLY_VERIFIED back to DOCUMENT_SUPPORTED
    edited_resp = client.patch(
        f"/api/v1/market/lots/{lot_id}",
        json={
            "quality_observations": {
                "commercial_type": "round",
                "equatorial_diameter_mm": 42,
                "firmness_soundness": "reasonably_firm",
                "cracking_defects": "slight_no_cracks",
                "clean_pest_free": True,
            }
        },
        headers=owner_headers,
    )
    assert edited_resp.status_code == 200
    edited = edited_resp.json()
    assert edited["evidence_status"] == "DOCUMENT_SUPPORTED"
    assert edited["indicative_grade"] == "Class I (Indicative)"
    assert edited["verified_by_name"] is None

    # Clearing supporting document transitions DOCUMENT_SUPPORTED -> SELF_REPORTED
    # Also verify client-supplied verification/ownership fields on PATCH cannot spoof status
    cleared_resp = client.patch(
        f"/api/v1/market/lots/{lot_id}",
        json={
            "clear_supporting_document": True,
            "evidence_status": "INDEPENDENTLY_VERIFIED",
            "verified_by_name": "Spoofed Grader",
            "verification_reference": "FAKE-999",
            "user_id": 999999,
        },
        headers=owner_headers,
    )
    assert cleared_resp.status_code == 200
    cleared = cleared_resp.json()
    assert cleared["evidence_status"] == "SELF_REPORTED"
    assert cleared["supporting_document_id"] is None
    assert cleared["verified_by_name"] is None
    assert cleared["verification_reference"] is None

    # Malformed / injection-like share tokens return 404 cleanly
    assert client.get("/api/v1/market/lots/public/bad'OR'1=1").status_code == 404
    assert client.get("/api/v1/market/lots/public/short/qr.svg").status_code == 404

    # Toggling only is_public keeps INDEPENDENTLY_VERIFIED intact; editing quantity/notes resets it
    db = SessionLocal()
    try:
        db_lot = db.query(ProduceLot).filter(ProduceLot.id == lot_id).first()
        produce_quality_service.apply_independent_verification(
            db_lot,
            verifier_name="Dr. K. M. Ramesh",
            verifier_role="Authorized DMI Grader",
            verification_reference="DMI-KLR-2026-0043",
        )
        db.commit()
    finally:
        db.close()

    vis_resp = client.patch(
        f"/api/v1/market/lots/{lot_id}",
        json={"is_public": True},
        headers=owner_headers,
    )
    assert vis_resp.status_code == 200
    assert vis_resp.json()["evidence_status"] == "INDEPENDENTLY_VERIFIED"

    qty_edited = client.patch(
        f"/api/v1/market/lots/{lot_id}",
        json={"quantity_value": 25.0, "evidence_notes": "Repacked batch"},
        headers=owner_headers,
    )
    assert qty_edited.status_code == 200
    assert qty_edited.json()["evidence_status"] == "SELF_REPORTED"
    assert qty_edited.json()["verified_by_name"] is None

    # 8. Setting is_public=False hides public share page & QR
    priv_resp = client.patch(
        f"/api/v1/market/lots/{lot_id}",
        json={"is_public": False},
        headers=owner_headers,
    )
    assert priv_resp.status_code == 200
    assert client.get(f"/api/v1/market/lots/public/{share_token}").status_code == 404
    assert client.get(f"/api/v1/market/lots/public/{share_token}/qr.svg").status_code == 404

    # Cleanup
    assert client.delete(f"/api/v1/market/lots/{lot_id}", headers=owner_headers).status_code == 200


def test_lot_validation_rejects_invalid_inputs():
    _, headers = _create_test_user("9800003333")
    today = date.today().isoformat()
    future = (date.today() + timedelta(days=10)).isoformat()

    # Unsupported commodity
    r1 = client.post(
        "/api/v1/market/lots",
        json={
            "commodity": "Plastic Apple",
            "variety": "Unknown",
            "harvest_date": today,
            "approximate_origin_district": "Mandya",
            "quality_observations": {},
        },
        headers=headers,
    )
    assert r1.status_code == 422

    # Future harvest date
    r2 = client.post(
        "/api/v1/market/lots",
        json={
            "commodity": "Onion",
            "variety": "Bellary Red",
            "harvest_date": future,
            "approximate_origin_district": "Chitradurga",
            "quality_observations": {"equatorial_diameter_mm": 45},
        },
        headers=headers,
    )
    assert r2.status_code == 422

    # Below-minimum sprouts on Onion produces deterministic Below Minimum grading
    r3 = client.post(
        "/api/v1/market/lots",
        json={
            "commodity": "Onion",
            "variety": "Bellary Red",
            "harvest_date": today,
            "approximate_origin_district": "Chitradurga",
            "quality_observations": {
                "equatorial_diameter_mm": 45,
                "bulb_firmness": "firm_compact",
                "sprouting_status": "visible_sprouts",
                "skin_neck_condition": "intact_trimmed",
                "clean_pest_free": True,
            },
        },
        headers=headers,
    )
    assert r3.status_code == 200
    assert r3.json()["indicative_grade"] == "Below Minimum Standard (Sorting Required)"
    client.delete(f"/api/v1/market/lots/{r3.json()['id']}", headers=headers)


def test_schema_migration_and_sqlite_to_target_copy():
    with tempfile.TemporaryDirectory() as tmpdir:
        src_path = Path(tmpdir) / "src.db"
        tgt_path = Path(tmpdir) / "tgt.db"
        src_url = f"sqlite:///{src_path}"
        tgt_url = f"sqlite:///{tgt_path}"

        src_engine = create_engine(src_url, connect_args={"check_same_thread": False})
        # Simulate pre-existing DB missing a column on produce_lots
        with src_engine.begin() as conn:
            conn.execute(text("CREATE TABLE users (id INTEGER PRIMARY KEY, phone_or_email VARCHAR(100) UNIQUE NOT NULL, hashed_password VARCHAR(255) NOT NULL, full_name VARCHAR(150), preferred_language VARCHAR(10), is_active BOOLEAN, created_at DATETIME, updated_at DATETIME)"))
            conn.execute(text("CREATE TABLE produce_lots (id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL, lot_code VARCHAR(40) UNIQUE NOT NULL, share_token VARCHAR(80) UNIQUE NOT NULL, commodity VARCHAR(100) NOT NULL, variety VARCHAR(150) NOT NULL, harvest_date VARCHAR(20) NOT NULL, approximate_origin_district VARCHAR(100) NOT NULL, standard_code VARCHAR(120) NOT NULL, standard_title VARCHAR(255) NOT NULL, standard_version VARCHAR(120) NOT NULL, standard_source_url VARCHAR(500) NOT NULL, quality_observations JSON NOT NULL, criteria_evaluation JSON NOT NULL, indicative_grade VARCHAR(100) NOT NULL)"))

        ensure_schema_migrations(src_engine)
        cols = {c["name"] for c in inspect(src_engine).get_columns("produce_lots")}
        assert "is_public" in cols
        assert "evidence_status" in cols
        assert "market_context_snapshot" in cols

        SrcSession = sessionmaker(bind=src_engine)
        with SrcSession() as db:
            u = User(phone_or_email="9811112222", hashed_password="h", full_name="Migration Farmer")
            db.add(u)
            db.commit()
            db.refresh(u)
            db.add(
                ProduceLot(
                    user_id=u.id,
                    lot_code="LOT-2026-MIG001",
                    share_token="tok_mig_001",
                    is_public=True,
                    commodity="Mango",
                    variety="Alphonso",
                    harvest_date=date.today().isoformat(),
                    approximate_origin_state="Karnataka",
                    approximate_origin_district="Kolar",
                    standard_code="AGMARK-FV-2004 / CXS 184-1993",
                    standard_title="Mango Standard",
                    standard_version="2004",
                    standard_source_url="https://dmi.gov.in/GradesStandard.aspx",
                    quality_observations={"average_fruit_weight_g": 260},
                    criteria_evaluation=[],
                    indicative_grade="Extra Class (Indicative)",
                    evidence_status="SELF_REPORTED",
                )
            )
            db.commit()

        summary = migrate_sqlite_to_target(
            source_url=src_url,
            target_url=tgt_url,
            require_postgresql_target=False,
        )
        assert summary["produce_lots"]["inserted_rows"] == 1


def test_frontend_translations_cover_kn_en_hi_for_produce_quality():
    root = Path(__file__).resolve().parents[2]
    translations_path = root / "frontend" / "src" / "i18n" / "translations.ts"
    text_content = translations_path.read_text(encoding="utf-8")
    assert text_content.count("tabQuality:") == 3
    assert text_content.count("selfReportedBadge:") == 3
    assert text_content.count("docSupportedBadge:") == 3
    assert text_content.count("verifiedBadge:") == 3
    assert text_content.count("qrDisclaimer:") == 3
    assert text_content.count("marketContextDisclaimer:") == 3
    assert text_content.count("editBtn:") == 3
    assert text_content.count("updateLotBtn:") == 3
    assert text_content.count("cancelEditBtn:") == 3
    assert "AgriNexa" not in text_content
    assert "FarmBridge AI" in text_content

    index_html = (root / "frontend" / "index.html").read_text(encoding="utf-8")
    assert "FarmBridge AI" in index_html
    assert "AgriNexa" not in index_html

    assert client.get("/").json()["app"] == "FarmBridge AI"
    assert client.get("/api/v1/health").json()["app"] == "FarmBridge AI"


def test_cors_allows_agri_nexa_preview_and_blocks_other_vercel_sites():
    for allowed_origin in (
        "https://agri-nexa-git-feat-quality-demo.vercel.app",
        "https://farmbridge-ai.vercel.app",
        "https://farmbridge-ai-mu.vercel.app",
        "https://farmbridge-ai-git-main-rajat-e502.vercel.app",
        "https://farmbridge-etd00a54p-rajat-e502.vercel.app",
    ):
        preview_ok = client.options(
            "/api/v1/market/quality-standards",
            headers={
                "Origin": allowed_origin,
                "Access-Control-Request-Method": "GET",
            },
        )
        assert preview_ok.status_code == 200
        assert preview_ok.headers.get("access-control-allow-origin") == allowed_origin

    assert (
        produce_quality_service.resolve_allowed_share_origin("https://farmbridge-ai-mu.vercel.app")
        == "https://farmbridge-ai-mu.vercel.app"
    )

    other_vercel_blocked = client.options(
        "/api/v1/market/quality-standards",
        headers={
            "Origin": "https://unrelated-app.vercel.app",
            "Access-Control-Request-Method": "GET",
        },
    )
    assert other_vercel_blocked.headers.get("access-control-allow-origin") is None


def test_produce_lots_columns_compile_for_postgresql_dialect():
    from sqlalchemy.dialects import postgresql

    pg_dialect = postgresql.dialect()
    table = Base.metadata.tables["produce_lots"]
    for col in table.columns:
        compiled = col.type.compile(dialect=pg_dialect)
        assert isinstance(compiled, str) and len(compiled) > 0
