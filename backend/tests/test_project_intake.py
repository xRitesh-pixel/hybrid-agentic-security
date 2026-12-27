import asyncio
from dataclasses import replace
from io import BytesIO
import stat
import zipfile

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import sessionmaker

from app.api import projects as project_api
from app.database import database
from app.database.database import Base, get_db
from app.main import app
from app.middleware import UploadBodySizeLimitMiddleware
from app.services import project_intake


@pytest.fixture
def intake_client(tmp_path, monkeypatch):
    storage_root = tmp_path / "storage"
    monkeypatch.setattr(
        project_api,
        "settings",
        replace(project_api.settings, storage_root=storage_root),
    )
    engine = create_engine(
        f"sqlite:///{tmp_path / 'intake-test.db'}",
        connect_args={"check_same_thread": False},
    )
    Base.metadata.create_all(bind=engine)
    test_session = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)

    def override_get_db():
        db = test_session()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as client:
        yield client, storage_root
    app.dependency_overrides.pop(get_db, None)
    engine.dispose()


def _zip_bytes(entries: dict[str, bytes]) -> bytes:
    output = BytesIO()
    with zipfile.ZipFile(output, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for name, content in entries.items():
            archive.writestr(name, content)
    return output.getvalue()


def test_upload_extracts_archive_and_persists_project(intake_client) -> None:
    client, storage_root = intake_client
    archive = _zip_bytes(
        {
            "click-source/pyproject.toml": b"[project]\nname = 'click-source'\n",
            "click-source/src/click.py": b"def main():\n    return 0\n",
        }
    )

    response = client.post(
        "/api/projects/upload",
        data={"name": "Click source", "description": "Pinned source archive"},
        files={"file": ("click.zip", archive, "application/zip")},
    )

    assert response.status_code == 201
    project = response.json()
    assert project["archive_name"] == "click.zip"
    assert project["archive_sha256"]
    assert project["workspace_ready"] is True

    workspace = storage_root / "workspaces" / str(project["id"])
    assert (workspace / "pyproject.toml").read_bytes() == (
        b"[project]\nname = 'click-source'\n"
    )
    assert (workspace / "src" / "click.py").is_file()
    assert not (workspace / "click-source").exists()

    listed_projects = client.get("/api/projects").json()
    assert listed_projects[0]["id"] == project["id"]
    assert listed_projects[0]["workspace_ready"] is True


@pytest.mark.parametrize(
    "unsafe_path",
    ["../outside.py", "sample\\..\\outside.py", "C:\\outside.py"],
)
def test_upload_rejects_unsafe_paths(intake_client, tmp_path, unsafe_path) -> None:
    client, storage_root = intake_client
    archive = _zip_bytes({"sample/app.py": b"safe", unsafe_path: b"outside"})

    response = client.post(
        "/api/projects/upload",
        data={"name": "Unsafe archive"},
        files={"file": ("unsafe.zip", archive, "application/zip")},
    )

    assert response.status_code == 422
    assert "path" in response.json()["detail"].lower()
    assert client.get("/api/projects").json() == []
    assert not (tmp_path / "outside.py").exists()
    assert list((storage_root / "workspaces").iterdir()) == []


def test_upload_rejects_symbolic_links(intake_client) -> None:
    client, storage_root = intake_client
    output = BytesIO()
    with zipfile.ZipFile(output, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        info = zipfile.ZipInfo("project/link")
        info.create_system = 3
        info.external_attr = (stat.S_IFLNK | 0o777) << 16
        archive.writestr(info, "../../outside")

    response = client.post(
        "/api/projects/upload",
        data={"name": "Symlink archive"},
        files={"file": ("symlink.zip", output.getvalue(), "application/zip")},
    )

    assert response.status_code == 422
    assert "symbolic links" in response.json()["detail"]
    assert client.get("/api/projects").json() == []
    assert list((storage_root / "workspaces").iterdir()) == []


def test_upload_rejects_excessive_compression_ratio(intake_client, monkeypatch) -> None:
    client, storage_root = intake_client
    monkeypatch.setattr(project_intake, "MAX_COMPRESSION_RATIO", 10)
    archive = _zip_bytes({"project/repeated.txt": b"a" * 100_000})

    response = client.post(
        "/api/projects/upload",
        data={"name": "Compressed archive"},
        files={"file": ("compressed.zip", archive, "application/zip")},
    )

    assert response.status_code == 413
    assert "compression ratio" in response.json()["detail"]
    assert client.get("/api/projects").json() == []
    assert list((storage_root / "workspaces").iterdir()) == []


def test_upload_request_body_limit_catches_chunked_oversize_body() -> None:
    sent_messages = []
    chunks = [b"a" * 16, b"b" * 16, b"c" * 16]
    request_messages = iter(
        [
            {"type": "http.request", "body": chunk, "more_body": index < 2}
            for index, chunk in enumerate(chunks)
        ]
    )

    async def receive():
        return next(request_messages)

    async def send(message):
        sent_messages.append(message)

    async def downstream(scope, limited_receive, downstream_send):
        while True:
            message = await limited_receive()
            if not message.get("more_body"):
                break
        await downstream_send(
            {"type": "http.response.start", "status": 200, "headers": []}
        )

    middleware = UploadBodySizeLimitMiddleware(
        downstream,
        max_body_bytes=32,
    )
    scope = {
        "type": "http",
        "method": "POST",
        "path": "/api/projects/upload",
        "headers": [],
    }

    asyncio.run(middleware(scope, receive, send))

    assert sent_messages[0]["status"] == 413
    assert b"request limit" in sent_messages[1]["body"]


def test_database_migrates_existing_project_table(tmp_path, monkeypatch) -> None:
    engine = create_engine(f"sqlite:///{tmp_path / 'legacy.db'}")
    with engine.begin() as connection:
        connection.execute(
            text(
                "CREATE TABLE projects ("
                "id INTEGER PRIMARY KEY, "
                "name VARCHAR(200) NOT NULL, "
                "description TEXT NOT NULL, "
                "created_at DATETIME)"
            )
        )
        connection.execute(
            text(
                "CREATE TABLE analyses ("
                "id INTEGER PRIMARY KEY, "
                "project_id INTEGER NOT NULL, "
                "status VARCHAR(20) NOT NULL, "
                "created_at DATETIME)"
            )
        )
        connection.execute(
            text(
                "CREATE TABLE findings ("
                "id INTEGER PRIMARY KEY, "
                "analysis_id INTEGER NOT NULL, "
                "title VARCHAR(300) NOT NULL, "
                "severity VARCHAR(30) NOT NULL, "
                "file_path VARCHAR(1000) NOT NULL, "
                "description TEXT NOT NULL)"
            )
        )
    monkeypatch.setattr(database, "engine", engine)

    database.initialize_database()

    expected_columns = {
        "projects": {"archive_name", "archive_sha256"},
        "analyses": {"error_message"},
        "findings": {
            "scanner",
            "rule_id",
            "scanner_severity",
            "line_number",
            "confidence",
            "evidence",
            "assessment_status",
            "assessment_confidence",
            "assessment_rationale",
            "assessment_evidence",
            "assessment_model",
        },
    }
    for table, expected in expected_columns.items():
        columns = {column["name"] for column in inspect(engine).get_columns(table)}
        assert expected <= columns
    engine.dispose()
