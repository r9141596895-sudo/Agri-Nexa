from sqlalchemy import create_engine, inspect, text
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


def ensure_schema_migrations(target_engine) -> None:
    """
    Safely creates missing ORM tables and appends any new columns on existing
    SQLite or PostgreSQL tables without dropping or altering existing data.
    """
    import backend.app.models.models  # noqa: F401

    Base.metadata.create_all(bind=target_engine)

    inspector = inspect(target_engine)
    dialect = target_engine.dialect.name
    if "produce_lots" not in inspector.get_table_names():
        return

    existing_cols = {col["name"] for col in inspector.get_columns("produce_lots")}
    table = Base.metadata.tables["produce_lots"]
    missing_cols = [col for col in table.columns if col.name not in existing_cols]
    if not missing_cols:
        return

    with target_engine.begin() as conn:
        for col in missing_cols:
            col_sql_type = col.type.compile(dialect=target_engine.dialect)
            default_clause = ""
            if col.name == "is_public":
                default_clause = " DEFAULT 1" if dialect == "sqlite" else " DEFAULT TRUE"
            elif col.name == "quantity_unit":
                default_clause = " DEFAULT 'Quintals'"
            elif col.name == "approximate_origin_state":
                default_clause = " DEFAULT 'Karnataka'"
            elif col.name == "evidence_status":
                default_clause = " DEFAULT 'SELF_REPORTED'"
            conn.execute(
                text(f'ALTER TABLE produce_lots ADD COLUMN "{col.name}" {col_sql_type}{default_clause}')
            )
