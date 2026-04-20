from fastapi.testclient import TestClient
from backend.main import app


# Evita efectos secundarios pesados en tests
app.router.on_startup.clear()
client = TestClient(app)


def test_health_check_liveness():
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] in ("ok", "healthy")


def test_health_check_v2():
    response = client.get("/api/v2/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"