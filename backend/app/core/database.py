from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker
from backend.app.core.config import settings


def create_app_engine(database_url: str):
    database_url = database_url.strip()
    if database_url.startswith("postgres://"):
        database_url = "postgresql://" + database_url.removeprefix("postgres://")

    connect_args = {}
    engine_kwargs = {"echo": (settings.APP_ENV == "development_debug")}

    if database_url.startswith("sqlite"):
        connect_args = {"check_same_thread": False}
    else:
        engine_kwargs["pool_pre_ping"] = True
        engine_kwargs["pool_recycle"] = 300
        if "neon.tech" in database_url and "sslmode=" not in database_url:
            connect_args["sslmode"] = "require"

    return create_engine(database_url, connect_args=connect_args, **engine_kwargs)


engine = create_app_engine(settings.DATABASE_URL)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
