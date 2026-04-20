import pytest
from fastapi.testclient import TestClient
from backend.main import app

client = TestClient(app)

def test_tts_unavailable(monkeypatch):
    # Simula que el robot_controller no está disponible
    from backend import main
    monkeypatch.setattr(main, "robot_controller", None)
    response = client.post("/api/v1/robot/tts", json={"text": "Hola Prudencio"})
    assert response.status_code == 503
    data = response.json()
    assert data["status"] == "error"

def test_tts_success(monkeypatch):
    # Simula que el robot_controller está disponible y responde correctamente
    class DummyRobotController:
        async def execute_command(self, command, params):
            assert command == "tts"
            assert "text" in params
            return True
    from backend import main
    monkeypatch.setattr(main, "robot_controller", DummyRobotController())
    response = client.post("/api/v1/robot/tts", json={"text": "Hola Prudencio"})
    assert response.status_code == 200
    data = response.json()
    assert data["@type"] == "ActuatorCommand"
    assert data["commandType"] == "tts"
    assert data["status"] == "success"