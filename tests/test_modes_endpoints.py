import pytest
from fastapi.testclient import TestClient
from backend.main import app

client = TestClient(app)

def test_modes_status(monkeypatch):
    # Simula que los modos están activos/inactivos
    class DummyMode:
        active = True
    import backend.main as main
    monkeypatch.setattr(main, "automatic_mode", DummyMode())
    monkeypatch.setattr(main, "demo_mode", DummyMode())
    response = client.get("/api/v1/robot/mode/status")
    assert response.status_code == 200
    data = response.json()
    assert "automatic" in data
    assert "demo" in data
    assert data["automatic"] is True
    assert data["demo"] is True

def test_activate_automatic_mode(monkeypatch):
    class DummyMode:
        active = False
        def start(self): self.active = True
        def stop(self): self.active = False
    import backend.main as main
    monkeypatch.setattr(main, "automatic_mode", DummyMode())
    monkeypatch.setattr(main, "demo_mode", DummyMode())
    response = client.post("/api/v1/robot/mode/automatic", json={"active": True})
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert "activado" in data["message"]

def test_deactivate_automatic_mode(monkeypatch):
    class DummyMode:
        active = True
        def start(self): self.active = True
        def stop(self): self.active = False
    import backend.main as main
    monkeypatch.setattr(main, "automatic_mode", DummyMode())
    monkeypatch.setattr(main, "demo_mode", DummyMode())
    response = client.post("/api/v1/robot/mode/automatic", json={"active": False})
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert "desactivado" in data["message"]

def test_activate_demo_mode(monkeypatch):
    class DummyMode:
        active = False
        def start(self): self.active = True
        def stop(self): self.active = False
    import backend.main as main
    monkeypatch.setattr(main, "demo_mode", DummyMode())
    monkeypatch.setattr(main, "automatic_mode", DummyMode())
    response = client.post("/api/v1/robot/mode/demo", json={"active": True})
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert "activado" in data["message"]

def test_deactivate_demo_mode(monkeypatch):
    class DummyMode:
        active = True
        def start(self): self.active = True
        def stop(self): self.active = False
    import backend.main as main
    monkeypatch.setattr(main, "demo_mode", DummyMode())
    monkeypatch.setattr(main, "automatic_mode", DummyMode())
    response = client.post("/api/v1/robot/mode/demo", json={"active": False})
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert "desactivado" in data["message"]