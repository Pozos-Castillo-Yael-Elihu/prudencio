import pytest
from fastapi.testclient import TestClient
from backend.main import app

client = TestClient(app)

def test_ieee_command_unavailable(monkeypatch):
    from backend import main
    monkeypatch.setattr(main, "robot_controller", None)
    payload = {
        "commandType": "move_forward",
        "parameters": {"speed": 50},
        "issuedBy": "User",
        "issuedAt": "2024-05-01T12:00:00Z"
    }
    response = client.post("/api/v1/robot/ieee/command", json=payload)
    assert response.status_code == 503
    data = response.json()
    assert data["status"] == "error"

def test_ieee_command_success(monkeypatch):
    class DummyRobotController:
        async def execute_command(self, command, params):
            assert command == "move_forward"
            assert params["speed"] == 50
            return True
    from backend import main
    monkeypatch.setattr(main, "robot_controller", DummyRobotController())
    payload = {
        "commandType": "move_forward",
        "parameters": {"speed": 50},
        "issuedBy": "User",
        "issuedAt": "2024-05-01T12:00:00Z"
    }
    response = client.post("/api/v1/robot/ieee/command", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["@type"] == "ActuatorCommand"
    assert data["commandType"] == "move_forward"
    assert data["status"] == "success"

def test_ieee_state_unavailable(monkeypatch):
    from backend import main
    monkeypatch.setattr(main, "robot_controller", None)
    response = client.get("/api/v1/robot/ieee/state")
    assert response.status_code == 503
    data = response.json()
    assert data["status"] == "error"

def test_ieee_state_success(monkeypatch):
    class DummyRobotController:
        def get_status(self):
            return {
                "pose": {"x": 1.0, "y": 2.0, "theta": 0.5},
                "battery": 90,
                "status": "ready"
            }
    from backend import main
    monkeypatch.setattr(main, "robot_controller", DummyRobotController())
    response = client.get("/api/v1/robot/ieee/state")
    assert response.status_code == 200
    data = response.json()
    assert data["@type"] == "RobotState"
    assert data["robotId"] == "prudencio-001"
    assert data["status"] == "ready"
    assert "pose" in data
    assert "batteryLevel" in data