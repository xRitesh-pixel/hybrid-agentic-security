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
    if "projects" not in inspect(engine).get_table_names():
        return

    columns = {
        column["name"] for column in inspect(engine).get_columns("projects")
    }
    migrations = {
        "archive_name": "VARCHAR(255)",
        "archive_sha256": "VARCHAR(64)",
    }
    with engine.begin() as connection:
        for column, sql_type in migrations.items():
            if column not in columns:
                connection.execute(
                    text(f"ALTER TABLE projects ADD COLUMN {column} {sql_type}")
                )


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
