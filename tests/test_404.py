from fastapi.testclient import TestClient
from backend.main import app

client = TestClient(app)

def test_404_response():
    response = client.get("/api/v1/this-route-does-not-exist")
    assert response.status_code == 404
    data = response.json()
    assert data["status"] == "error"
    assert "Not Found" in data["message"] or "not found" in data["message"].lower()
    assert "code" in data
    assert data["code"] == 404