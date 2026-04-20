from fastapi.testclient import TestClient
from backend.main import app

client = TestClient(app)

def test_system_status_dashboard():
    response = client.get("/system-status")
    assert response.status_code == 200
    data = response.json()
    # Campos esperados para el dashboard
    assert "cpu" in data
    assert "memory" in data
    assert "disk" in data
    assert "hostname" in data
    assert "ip" in data
    assert "os" in data
    assert "os_version" in data
    assert "architecture" in data
    assert "python_version" in data
    assert "uptime" in data