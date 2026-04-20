import os
import pytest
from fastapi.testclient import TestClient
from backend.main import app


@pytest.fixture(autouse=True)
def _set_token_env(monkeypatch):
    monkeypatch.setenv("PRUDENCIO_API_TOKEN", "test-token")
    # Evita side-effects pesados en arranque
    app.router.on_startup.clear()
    yield


def test_protected_robot_command_requires_token():
    client = TestClient(app)
    resp = client.post("/api/v2/robot/command", json={"command": "move_forward", "params": {}, "timeout": 1})
    assert resp.status_code == 401


def test_protected_robot_command_with_token():
    client = TestClient(app)
    resp = client.post(
        "/api/v2/robot/command",
        headers={"Authorization": "Bearer test-token"},
        json={"command": "move_forward", "params": {}, "timeout": 1}
    )
    # Falla puede ser 503 si controlador no está listo; aceptamos no-401 como pasa auth
    assert resp.status_code != 401
