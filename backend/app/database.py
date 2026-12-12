from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import declarative_base, sessionmaker

from app.config import settings


def _build_engine():
    connect_args = {}
    if settings.database_url.startswith("sqlite"):
        connect_args = {"check_same_thread": False}
    return create_engine(
        settings.database_url,
        connect_args=connect_args,
        pool_pre_ping=True,
    )


engine = _build_engine()
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def run_safe_migrations(target_engine=None) -> None:
    """Safely add new columns to existing tables without dropping or losing data."""
    eng = target_engine or engine
    inspector = inspect(eng)
    table_names = set(inspector.get_table_names())

    migrations: dict[str, list[tuple[str, str]]] = {
        "users": [
            ("usn", "VARCHAR(32)"),
            ("account_status", "VARCHAR(24) NOT NULL DEFAULT 'active'"),
        ],
        "community_reviews": [
            ("status", "VARCHAR(24) NOT NULL DEFAULT 'approved'"),
            ("moderated_by", "INTEGER"),
            ("moderated_at", "DATETIME"),
            ("moderation_reason", "VARCHAR(500)"),
        ],
        "companies": [
            ("verified_by_college", "BOOLEAN NOT NULL DEFAULT 0"),
            ("verified_note", "VARCHAR(255)"),
        ],
        "opportunity_checks": [
            ("ai_score", "FLOAT"),
        ],
    }

    with eng.begin() as conn:
        for table, cols in migrations.items():
            if table not in table_names:
                continue
            existing = {c["name"] for c in inspector.get_columns(table)}
            for col_name, col_def in cols:
                if col_name not in existing:
                    conn.execute(text(f"ALTER TABLE {table} ADD COLUMN {col_name} {col_def}"))


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
