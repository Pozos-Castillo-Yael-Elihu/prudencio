from fastapi.testclient import TestClient
from backend.main import app

client = TestClient(app)

def test_openapi_schema():
    response = client.get("/api/openapi.json")
    assert response.status_code == 200
    data = response.json()
    assert "openapi" in data
    assert "info" in data
    assert "paths" in data

def test_swagger_ui():
    response = client.get("/api/docs")
    assert response.status_code == 200
    assert "Swagger UI" in response.text or "<title>Swagger UI" in response.text

def test_redoc():
    response = client.get("/api/redoc")
    assert response.status_code == 200
    assert "ReDoc" in response.text or "<title>ReDoc" in response.text