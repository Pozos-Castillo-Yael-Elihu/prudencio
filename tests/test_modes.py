import pytest
from fastapi.testclient import TestClient
from backend.main import app

client = TestClient(app)

def test_get_modes_status():
    response = client.get("/api/v1/robot/mode/status")
    assert response.status_code == 200
    data = response.json()
    assert "automatic" in data
    assert "demo" in data

def test_activate_automatic_mode(monkeypatch):
    # Simula que automatic_mode está disponible y tiene .start y .stop
    class DummyMode:
        active = False
        def start(self): self.active = True
        def stop(self): self.active = False
    monkeypatch.setattr("backend.main.automatic_mode", DummyMode())
    response = client.post("/api/v1/robot/mode/automatic", json={"active": True})
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert "activado" in data["message"]

def test_activate_demo_mode(monkeypatch):
    class DummyMode:
        active = False
        def start(self): self.active = True
        def stop(self): self.active = False
    monkeypatch.setattr("backend.main.demo_mode", DummyMode())
    response = client.post("/api/v1/robot/mode/demo", json={"active": True})
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert "activado" in data["message"]