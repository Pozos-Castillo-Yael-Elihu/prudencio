from fastapi.testclient import TestClient
from backend.main import app

client = TestClient(app)

def test_openapi_logo_and_info():
    response = client.get("/api/openapi.json")
    assert response.status_code == 200
    data = response.json()
    # Verifica que el logo personalizado esté presente
    assert "x-logo" in data["info"]
    assert data["info"]["x-logo"]["url"] == "/static/logo.png"
    assert data["info"]["x-logo"]["altText"] == "Prudencio Robot Logo"
    # Verifica metadatos básicos
    assert data["info"]["title"] == "Prudencio Robot Control API"
    assert data["info"]["version"] == "1.0.0"
    assert "description" in data["info"]