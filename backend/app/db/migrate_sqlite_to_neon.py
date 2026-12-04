"""Non-destructive migration utility to copy existing SQLite data to Neon (PostgreSQL)."""

import argparse
from pathlib import Path
from typing import Any, Dict, List

from sqlalchemy import Integer, create_engine, select, text

from backend.app.core.config import REPO_ROOT, settings
from backend.app.core.database import Base, create_app_engine
import backend.app.models.models  # noqa: F401 - register all ORM tables on Base.metadata


def migrate_sqlite_to_target(
    source_url: str,
    target_url: str,
    require_postgresql_target: bool = True,
) -> Dict[str, Dict[str, int]]:
    """
    Copies all existing rows from a SQLite database into a target database without
    deleting or overwriting existing target records, then advances PostgreSQL serial sequences.
    """
    normalized_target = (
        "postgresql://" + target_url.removeprefix("postgres://")
        if target_url.startswith("postgres://")
        else target_url
    )
    if require_postgresql_target and not normalized_target.startswith("postgresql"):
        raise ValueError(
            "Target DATABASE_URL must point to PostgreSQL/Neon. "
            "Set DATABASE_URL in .env to your Neon connection string first."
        )

    source_engine = create_engine(source_url, connect_args={"check_same_thread": False})
    target_engine = create_app_engine(normalized_target)

    Base.metadata.create_all(bind=target_engine)

    summary: Dict[str, Dict[str, int]] = {}
    with source_engine.connect() as src_conn, target_engine.begin() as tgt_conn:
        for table in Base.metadata.sorted_tables:
            pk_cols = list(table.primary_key.columns)
            src_rows = [dict(row) for row in src_conn.execute(select(table)).mappings().all()]

            if pk_cols:
                existing_keys = set(
                    tuple(row[col.name] for col in pk_cols)
                    for row in tgt_conn.execute(select(*pk_cols)).mappings().all()
                )
                rows_to_insert: List[Dict[str, Any]] = [
                    row
                    for row in src_rows
                    if tuple(row[col.name] for col in pk_cols) not in existing_keys
                ]
            else:
                rows_to_insert = src_rows

            if rows_to_insert:
                tgt_conn.execute(table.insert(), rows_to_insert)

            if target_engine.dialect.name == "postgresql" and len(pk_cols) == 1:
                pk_col = pk_cols[0]
                if isinstance(pk_col.type, Integer):
                    seq_name = tgt_conn.execute(
                        text("SELECT pg_get_serial_sequence(:tbl, :col)"),
                        {"tbl": table.name, "col": pk_col.name},
                    ).scalar()
                    if seq_name:
                        tgt_conn.execute(
                            text(
                                f'SELECT setval(:seq, COALESCE((SELECT MAX("{pk_col.name}") FROM "{table.name}"), 1), '
                                f'(SELECT MAX("{pk_col.name}") IS NOT NULL FROM "{table.name}"))'
                            ),
                            {"seq": seq_name},
                        )

            summary[table.name] = {
                "source_rows": len(src_rows),
                "inserted_rows": len(rows_to_insert),
                "skipped_existing": len(src_rows) - len(rows_to_insert),
            }

    return summary


def main() -> None:
    default_sqlite = f"sqlite:///{(REPO_ROOT / 'krishi_mitra.db').resolve()}"
    parser = argparse.ArgumentParser(
        description="Copy existing SQLite rows into Neon PostgreSQL non-destructively."
    )
    parser.add_argument(
        "--source",
        default=default_sqlite,
        help="Source SQLite SQLAlchemy URL (defaults to repo krishi_mitra.db).",
    )
    parser.add_argument(
        "--target",
        default=settings.DATABASE_URL,
        help="Target Neon PostgreSQL DATABASE_URL (defaults to env DATABASE_URL).",
    )
    args = parser.parse_args()

    sqlite_path = Path(args.source.removeprefix("sqlite:///"))
    if args.source.startswith("sqlite:///") and not sqlite_path.exists():
        raise FileNotFoundError(f"Source SQLite database not found: {sqlite_path}")

    summary = migrate_sqlite_to_target(
        source_url=args.source,
        target_url=args.target,
        require_postgresql_target=True,
    )
    total_inserted = sum(item["inserted_rows"] for item in summary.values())
    print(f"Non-destructive migration completed ({len(summary)} tables inspected, {total_inserted} rows inserted):")
    for table_name, counts in summary.items():
        if counts["source_rows"] or counts["inserted_rows"]:
            print(
                f"  - {table_name}: source={counts['source_rows']}, "
                f"inserted={counts['inserted_rows']}, skipped={counts['skipped_existing']}"
            )


if __name__ == "__main__":
    main()
