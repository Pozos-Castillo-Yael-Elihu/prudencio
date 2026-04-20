from fastapi.testclient import TestClient
from backend.main import app

client = TestClient(app)

def test_validation_exception_handler():
    # Falta el campo requerido 'command'
    response = client.post("/api/v1/robot/command", json={})
    assert response.status_code == 422
    data = response.json()
    assert data["status"] == "error"
    assert data["code"] == 422
    assert "Validation error" in data["message"]
    assert "errors" in data["details"]

def test_custom_http_exception_handler():
    # Forzamos un error 400 con dirección inválida
    response = client.post("/api/v1/robot/move/invalid", json={"speed": 50})
    assert response.status_code == 400
    data = response.json()
    assert data["status"] == "error"
    assert data["code"] == 400
    assert "Invalid direction" in data["message"]

def test_general_exception_handler(monkeypatch):
    # Simula una excepción inesperada en el endpoint
    class DummyRobotController:
        async def execute_command(self, command, params):
            raise RuntimeError("Simulated crash")
    import backend.main as main
    monkeypatch.setattr(main, "robot_controller", DummyRobotController())
    response = client.post("/api/v1/robot/command", json={"command": "move_forward"})
    assert response.status_code == 500
    data = response.json()
    assert data["status"] == "error"
    assert data["code"] == 500
    assert "Internal server error" in data["message"]
    assert data["details"]["type"] == "RuntimeError"