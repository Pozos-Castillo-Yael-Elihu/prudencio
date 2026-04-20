import pytest
from fastapi.testclient import TestClient
from backend.main import app

client = TestClient(app)

@pytest.mark.parametrize("direction", ["forward", "backward", "left", "right", "stop"])
def test_move_valid_directions(monkeypatch, direction):
    # Simula que el robot_controller está disponible y responde correctamente
    class DummyRobotController:
        async def execute_command(self, command, params):
            assert command in ["move_forward", "move_backward", "turn_left", "turn_right", "stop"]
            return True
    from backend import main
    monkeypatch.setattr(main, "robot_controller", DummyRobotController())
    response = client.post(f"/api/v1/robot/move/{direction}", json={"speed": 50, "duration": 1.5})
    assert response.status_code == 200
    data = response.json()
    assert data["@type"] == "ActuatorCommand"
    assert data["commandType"] in ["move_forward", "move_backward", "turn_left", "turn_right", "stop"]
    assert data["status"] == "success"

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

def test_move_no_robot_controller(monkeypatch):
    from backend import main
    monkeypatch.setattr(main, "robot_controller", None)
    response = client.post("/api/v1/robot/move/forward", json={"speed": 50})
    assert response.status_code == 503
    data = response.json()
    assert data["status"] == "error"
    assert "Robot controller not available" in data["message"]