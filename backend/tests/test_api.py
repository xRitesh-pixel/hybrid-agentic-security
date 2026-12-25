from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health_check() -> None:
    response = client.get("/api/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_create_project_requires_a_name() -> None:
    response = client.post("/api/projects", json={"name": "  "})

    assert response.status_code == 422
