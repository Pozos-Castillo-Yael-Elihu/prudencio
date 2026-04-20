import pytest
from fastapi.testclient import TestClient
from backend.main import app

client = TestClient(app)

def test_command_missing_command_field():
    # Falta el campo 'command'
    response = client.post("/api/v1/robot/command", json={})
    assert response.status_code == 422
    data = response.json()
    assert data["status"] == "error"
    assert "Validation error" in data["message"]

def test_command_invalid_parameters_type():
    # 'parameters' debe ser un dict o None
    response = client.post("/api/v1/robot/command", json={"command": "move_forward", "parameters": "not_a_dict"})
    assert response.status_code == 422
    data = response.json()
    assert data["status"] == "error"

def test_move_invalid_direction(monkeypatch):
    # Simula que el robot_controller está disponible
    class DummyRobotController:
        async def execute_command(self, command, params):
            return True
    from backend import main
    monkeypatch.setattr(main, "robot_controller", DummyRobotController())
    response = client.post("/api/v1/robot/move/invalid", json={"speed": 50})
    assert response.status_code == 400
    data = response.json()
    assert data["status"] == "error"
    assert "Invalid direction" in data["message"]

def test_move_invalid_speed(monkeypatch):
    class DummyRobotController:
        async def execute_command(self, command, params):
            return True
    from backend import main
    monkeypatch.setattr(main, "robot_controller", DummyRobotController())
    response = client.post("/api/v1/robot/move/forward", json={"speed": 200})
    assert response.status_code == 400
    data = response.json()
    assert data["status"] == "error"
    assert "Speed must be between 0 and 100" in data["message"]

def test_move_invalid_duration(monkeypatch):
    class DummyRobotController:
        async def execute_command(self, command, params):
            return True
    from backend import main
    monkeypatch.setattr(main, "robot_controller", DummyRobotController())
    response = client.post("/api/v1/robot/move/forward", json={"duration": -5})
    assert response.status_code == 400
    data = response.json()
    assert data["status"] == "error"
    assert "Duration must be positive" in data["message"]