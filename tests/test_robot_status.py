import pytest
from fastapi.testclient import TestClient
from backend.main import app

client = TestClient(app)

def test_robot_status_unavailable(monkeypatch):
    # Simula que el robot_controller no está disponible
    from backend import main
    monkeypatch.setattr(main, "robot_controller", None)
    response = client.get("/api/v1/robot/status")
    assert response.status_code == 503
    data = response.json()
    assert data["status"] == "error"

def test_robot_status_success(monkeypatch):
    # Simula que el robot_controller está disponible y responde correctamente
    class DummyRobotController:
        def get_status(self):
            return {
                "pose": {"x": 1.0, "y": 2.0, "theta": 0.5},
                "battery": 85,
                "status": "ready"
            }
    from backend import main
    monkeypatch.setattr(main, "robot_controller", DummyRobotController())
    response = client.get("/api/v1/robot/status")
    assert response.status_code == 200
    data = response.json()
    assert data["@type"] == "RobotState"
    assert data["robotId"] == "prudencio-001"
    assert data["status"] == "ready"
    assert "pose" in data
    assert "batteryLevel" in data