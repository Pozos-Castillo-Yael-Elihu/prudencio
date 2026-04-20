import os
import time
from fastapi.testclient import TestClient


def create_client_sim():
    # Asegurar modo simulación antes de importar la app
    os.environ["PRUDENCIO_SIM"] = "true"
    from backend.main import app
    return TestClient(app)


def test_readiness_ready_in_sim():
    with create_client_sim() as client:
        r = client.get("/api/v2/health/ready")
        assert r.status_code == 200, r.text
        data = r.json()
        assert data["status"] in ("ready", "not-ready")
        # En simulación esperamos IA y robot inicializados
        assert data["dependencies"]["ia"] is True
        assert data["dependencies"]["robot"] is True


def test_automatic_mode_toggle():
    with create_client_sim() as client:
        # Activar automático
        r_on = client.post("/api/v2/robot/mode/automatic", json={"active": True})
        assert r_on.status_code == 200, r_on.text
        assert r_on.json().get("automatic") is True
        # Desactivar automático
        r_off = client.post("/api/v2/robot/mode/automatic", json={"active": False})
        assert r_off.status_code == 200, r_off.text
        assert r_off.json().get("automatic") is False


def test_demo_mode_endpoint_off_only():
    # Evitar bloqueos: no activamos demo (su start ejecuta una secuencia con sleeps)
    with create_client_sim() as client:
        r_off = client.post("/api/v2/robot/mode/demo", json={"active": False})
        assert r_off.status_code == 200, r_off.text
        assert r_off.json().get("demo") in (False, None)


def test_v1_frame_endpoint_jpeg():
    with create_client_sim() as client:
        r = client.get("/api/v1/ia/frame")
        assert r.status_code == 200, r.text
        assert r.headers.get("content-type", "").startswith("image/jpeg")
