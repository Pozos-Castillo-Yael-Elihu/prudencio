import pytest
from fastapi.testclient import TestClient
from backend.main import app

client = TestClient(app)

def test_command_success(monkeypatch):
    # Simula que el robot_controller está disponible y ejecuta el comando correctamente
    class DummyRobotController:
        async def execute_command(self, command, params):
            assert command == "move_forward"
            assert params == {"speed": 50}
            return True
    import backend.main as main
    monkeypatch.setattr(main, "robot_controller", DummyRobotController())
    response = client.post("/api/v1/robot/command", json={"command": "move_forward", "parameters": {"speed": 50}})
    assert response.status_code == 200
    data = response.json()
    assert data["@type"] == "ActuatorCommand"
    assert data["commandType"] == "move_forward"
    assert data["parameters"]["speed"] == 50
    assert data["status"] == "success"

def test_command_optional_parameters(monkeypatch):
    # Simula que el robot_controller acepta parámetros opcionales
    class DummyRobotController:
        async def execute_command(self, command, params):
            assert command == "stop"
            assert params == {}
            return True
    import backend.main as main
    monkeypatch.setattr(main, "robot_controller", DummyRobotController())
    response = client.post("/api/v1/robot/command", json={"command": "stop"})
    assert response.status_code == 200
    data = response.json()
    assert data["commandType"] == "stop"
    assert data["parameters"] is None or data["parameters"] == {}

def test_command_controller_unavailable(monkeypatch):
    import backend.main as main
    monkeypatch.setattr(main, "robot_controller", None)
    response = client.post("/api/v1/robot/command", json={"command": "move_forward"})
    assert response.status_code == 503
    data = response.json()
    assert data["status"] == "error"
    assert "Robot controller not available" in data["message"]

def test_command_execution_error(monkeypatch):
    # Simula un error al ejecutar el comando
    class DummyRobotController:
        async def execute_command(self, command, params):
            raise Exception("Simulated failure")
    import backend.main as main
    monkeypatch.setattr(main, "robot_controller", DummyRobotController())
    response = client.post("/api/v1/robot/command", json={"command": "move_forward"})
    assert response.status_code == 500
    data = response.json()
    assert data["status"] == "error"
    assert "Error executing command" in data["message"]