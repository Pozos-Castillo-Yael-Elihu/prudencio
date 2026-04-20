import pytest
from fastapi.testclient import TestClient
from backend.main import app

client = TestClient(app)

@pytest.mark.parametrize("direction,params,expected_command", [
    ("forward", {"speed": 80, "duration": 2.5}, "move_forward"),
    ("backward", {"speed": 60}, "move_backward"),
    ("left", {"duration": 1.0}, "turn_left"),
    ("right", {}, "turn_right"),
    ("stop", {}, "stop"),
])
def test_move_with_params(monkeypatch, direction, params, expected_command):
    # Simula que el robot_controller está disponible y verifica los parámetros recibidos
    class DummyRobotController:
        async def execute_command(self, command, params_received):
            assert command == expected_command
            if "speed" in params:
                assert params_received["speed"] == params["speed"]
            if "duration" in params:
                assert params_received["duration"] == params["duration"]
            return True
    import backend.main as main
    monkeypatch.setattr(main, "robot_controller", DummyRobotController())
    response = client.post(
        f"/api/v1/robot/move/{direction}",
        params=params
    )
    assert response.status_code == 200
    data = response.json()
    assert data["@type"] == "ActuatorCommand"
    assert data["commandType"] == expected_command
    assert data["status"] == "success"

def test_move_invalid_speed(monkeypatch):
    class DummyRobotController:
        async def execute_command(self, command, params):
            return True
    import backend.main as main
    monkeypatch.setattr(main, "robot_controller", DummyRobotController())
    response = client.post("/api/v1/robot/move/forward", params={"speed": 200})
    assert response.status_code == 400
    data = response.json()
    assert data["status"] == "error"
    assert "Speed must be between 0 and 100" in data["message"]

def test_move_invalid_duration(monkeypatch):
    class DummyRobotController:
        async def execute_command(self, command, params):
            return True
    import backend.main as main
    monkeypatch.setattr(main, "robot_controller", DummyRobotController())
    response = client.post("/api/v1/robot/move/forward", params={"duration": -1})
    assert response.status_code == 400
    data = response.json()
    assert data["status"] == "error"
    assert "Duration must be positive" in data["message"]