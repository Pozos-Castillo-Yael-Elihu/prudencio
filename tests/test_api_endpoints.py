import pytest
from fastapi.testclient import TestClient
from backend.main import app

client = TestClient(app)

def test_system_status():
    response = client.get("/api/v1/system/status")
    assert response.status_code == 200
    data = response.json()
    assert "@type" in data
    assert "cpu_usage" in data
    assert "memory_usage" in data
    assert "disk_usage" in data

def test_modes_status():
    response = client.get("/api/v1/robot/mode/status")
    assert response.status_code == 200
    data = response.json()
    assert "automatic" in data
    assert "demo" in data

def test_send_command_unavailable(monkeypatch):
    # Simula que el robot_controller no está disponible
    from backend import main
    monkeypatch.setattr(main, "robot_controller", None)
    response = client.post("/api/v1/robot/command", json={"command": "move_forward"})
    assert response.status_code == 503
    data = response.json()
    assert data["status"] == "error"

def test_health_check():
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    data = response.json()
    assert "@type" in data
    assert "status" in data
    assert "components" in data