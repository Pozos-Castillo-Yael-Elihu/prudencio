from fastapi.testclient import TestClient
from backend.main import app

client = TestClient(app)

def test_x_request_id_header():
    response = client.get("/api/v1/system/status")
    assert response.status_code == 200
    assert "X-Request-ID" in response.headers
    assert len(response.headers["X-Request-ID"]) > 0

def test_cors_headers():
    # Simula una petición desde un origen permitido
    response = client.options(
        "/api/v1/system/status",
        headers={
            "Origin": "http://localhost:8000",
            "Access-Control-Request-Method": "GET"
        }
    )
    assert response.status_code == 200
    assert response.headers.get("access-control-allow-origin") == "http://localhost:8000"
    assert "access-control-allow-methods" in response.headers