from pathlib import Path
import tempfile
import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker

from backend.app.core.config import Settings
from backend.app.core.database import Base, create_app_engine
from backend.app.db.migrate_sqlite_to_neon import migrate_sqlite_to_target
from backend.app.models.models import FarmerProfile, User


def test_settings_normalizes_postgres_scheme():
    s = Settings(DATABASE_URL="postgres://user:pass@ep-demo.neon.tech/neondb?sslmode=require")
    assert s.DATABASE_URL == "postgresql://user:pass@ep-demo.neon.tech/neondb?sslmode=require"


def test_neon_engine_enables_pool_pre_ping_and_sslmode():
    engine = create_app_engine("postgresql://user:pass@ep-demo.us-east-2.aws.neon.tech/neondb")
    assert engine.dialect.name == "postgresql"
    assert engine.dialect.driver == "psycopg"
    assert engine.pool._pre_ping is True
    assert engine.pool._recycle == 300

    pooled = create_app_engine(
        "postgresql://user:pass@ep-demo-pooler.us-east-2.aws.neon.tech/neondb?sslmode=require&channel_binding=require"
    )
    assert pooled.dialect.name == "postgresql"
    assert pooled.dialect.driver == "psycopg"


def test_migrate_sqlite_to_target_preserves_existing_rows():
    with tempfile.TemporaryDirectory() as tmpdir:
        src_path = Path(tmpdir) / "source.db"
        tgt_path = Path(tmpdir) / "target.db"
        src_url = f"sqlite:///{src_path}"
        tgt_url = f"sqlite:///{tgt_path}"

        src_engine = create_engine(src_url, connect_args={"check_same_thread": False})
        Base.metadata.create_all(bind=src_engine)
        SrcSession = sessionmaker(bind=src_engine)
        with SrcSession() as db:
            u = User(phone_or_email="9000000001", hashed_password="h", full_name="Source Farmer")
            db.add(u)
            db.commit()
            db.refresh(u)
            db.add(FarmerProfile(user_id=u.id, district="Mandya", state="Karnataka"))
            db.commit()

        # Pre-seed a conflicting row id=1 in target to confirm existing rows are never overwritten
        tgt_engine = create_engine(tgt_url, connect_args={"check_same_thread": False})
        Base.metadata.create_all(bind=tgt_engine)
        TgtSession = sessionmaker(bind=tgt_engine)
        with TgtSession() as db:
            db.add(User(id=1, phone_or_email="existing@neon.test", hashed_password="h", full_name="Existing Neon"))
            db.commit()

        summary = migrate_sqlite_to_target(
            source_url=src_url,
            target_url=tgt_url,
            require_postgresql_target=False,
        )
        assert summary["users"]["skipped_existing"] == 1
        assert summary["users"]["inserted_rows"] == 0
        assert summary["farmer_profiles"]["inserted_rows"] == 1

        with TgtSession() as db:
            kept = db.execute(select(User).where(User.id == 1)).scalar_one()
            assert kept.phone_or_email == "existing@neon.test"
            profile = db.execute(select(FarmerProfile).where(FarmerProfile.user_id == 1)).scalar_one()
            assert profile.district == "Mandya"


def test_migrate_requires_postgresql_by_default():
    with pytest.raises(ValueError, match="PostgreSQL/Neon"):
        migrate_sqlite_to_target(
            source_url="sqlite:///:memory:",
            target_url="sqlite:///:memory:",
            require_postgresql_target=True,
        )
