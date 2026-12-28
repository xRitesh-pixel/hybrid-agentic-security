from collections.abc import Generator

from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import settings

connect_args = (
    {"check_same_thread": False} if settings.database_url.startswith("sqlite") else {}
)
engine = create_engine(settings.database_url, connect_args=connect_args)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


def initialize_database() -> None:
    Base.metadata.create_all(bind=engine)
    migrations = {
        "projects": {
            "archive_name": "VARCHAR(255)",
            "archive_sha256": "VARCHAR(64)",
        },
        "analyses": {
            "error_message": "TEXT",
        },
        "findings": {
            "scanner": "VARCHAR(30)",
            "rule_id": "VARCHAR(300)",
            "scanner_severity": "VARCHAR(30)",
            "line_number": "INTEGER",
            "confidence": "VARCHAR(30)",
            "evidence": "TEXT",
            "assessment_status": "VARCHAR(20)",
            "assessment_confidence": "FLOAT",
            "assessment_rationale": "TEXT",
            "assessment_evidence": "JSON",
            "assessment_model": "VARCHAR(100)",
            "verification_status": "VARCHAR(20)",
            "verification_classification": "VARCHAR(50)",
            "verification_evidence": "JSON",
            "retry_count": "INTEGER",
            "retry_eligible": "BOOLEAN",
        },
    }
    inspector = inspect(engine)
    tables = set(inspector.get_table_names())
    with engine.begin() as connection:
        for table, table_migrations in migrations.items():
            if table not in tables:
                continue
            columns = {
                column["name"] for column in inspector.get_columns(table)
            }
            for column, sql_type in table_migrations.items():
                if column not in columns:
                    connection.execute(
                        text(f"ALTER TABLE {table} ADD COLUMN {column} {sql_type}")
                    )


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
