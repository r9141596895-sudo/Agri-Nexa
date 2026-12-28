import logging
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import declarative_base, sessionmaker
from sqlalchemy.pool import NullPool
from backend.app.core.config import IS_VERCEL, settings

logger = logging.getLogger("krishi_mitra.database")


def create_app_engine(database_url: str):
    database_url = database_url.strip()
    if database_url.startswith("postgres://"):
        database_url = "postgresql://" + database_url.removeprefix("postgres://")

    connect_args = {}
    engine_kwargs = {"echo": (settings.APP_ENV == "development_debug")}

    if database_url.startswith("sqlite"):
        connect_args = {"check_same_thread": False}
    else:
        connect_args["connect_timeout"] = 10
        if "neon.tech" in database_url and "sslmode=" not in database_url:
            connect_args["sslmode"] = "require"

        if IS_VERCEL:
            # Serverless invocations share PgBouncer via Neon pooler; NullPool avoids holding stale sockets
            engine_kwargs["poolclass"] = NullPool
        else:
            engine_kwargs["pool_pre_ping"] = True
            engine_kwargs["pool_recycle"] = 300
            engine_kwargs["pool_size"] = 5
            engine_kwargs["max_overflow"] = 10

    return create_engine(database_url, connect_args=connect_args, **engine_kwargs)


engine = create_app_engine(settings.DATABASE_URL)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
    except SQLAlchemyError as exc:
        logger.error("Database session error: %s", exc)
        db.rollback()
        raise
    finally:
        db.close()


def ensure_schema_migrations(target_engine) -> None:
    """
    Safely creates missing ORM tables, appends any new columns on existing
    SQLite or PostgreSQL tables without dropping data, and ensures query indexes.
    """
    import backend.app.models.models  # noqa: F401

    Base.metadata.create_all(bind=target_engine)

    inspector = inspect(target_engine)
    dialect = target_engine.dialect.name
    table_names = set(inspector.get_table_names())

    if "produce_lots" in table_names:
        existing_cols = {col["name"] for col in inspector.get_columns("produce_lots")}
        table = Base.metadata.tables["produce_lots"]
        missing_cols = [col for col in table.columns if col.name not in existing_cols]
        if missing_cols:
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

    index_statements = [
        ("produce_lots", "CREATE INDEX IF NOT EXISTS ix_produce_lots_user_id_id ON produce_lots (user_id, id)"),
        ("conversation_messages", "CREATE INDEX IF NOT EXISTS ix_conv_msgs_conv_created ON conversation_messages (conversation_id, created_at)"),
        ("market_observations", "CREATE INDEX IF NOT EXISTS ix_market_obs_commodity_district ON market_observations (commodity_name, district)"),
        ("crop_plans", "CREATE INDEX IF NOT EXISTS ix_crop_plans_user_id_id ON crop_plans (user_id, id)"),
        ("uploaded_documents", "CREATE INDEX IF NOT EXISTS ix_uploaded_docs_user_id_id ON uploaded_documents (user_id, id)"),
    ]
    with target_engine.begin() as conn:
        for tbl_name, ddl in index_statements:
            if tbl_name in table_names:
                conn.execute(text(ddl))
