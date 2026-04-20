import requests

API_BASE = "http://localhost:8000/api/v1"

def send_command(command, parameters=None):
    try:
        resp = requests.post(
            f"{API_BASE}/robot/command",
            json={"command": command, "parameters": parameters or {}},
            timeout=2
        )
        resp.raise_for_status()
        return resp.json()
    except Exception as e:
        print(f"[Simulación] Error enviando comando al backend: {e}")
        return None

def set_auto_mode(active: bool):
    try:
        resp = requests.post(
            f"{API_BASE}/robot/mode/automatic",
            json={"active": active},
            timeout=2
        )
        resp.raise_for_status()
        return resp.json()
    except Exception as e:
        print(f"[Simulación] Error cambiando modo automático: {e}")
        return None

def set_demo_mode(active: bool):
    try:
        resp = requests.post(
            f"{API_BASE}/robot/mode/demo",
            json={"active": active},
            timeout=2
        )
        resp.raise_for_status()
        return resp.json()
    except Exception as e:
        print(f"[Simulación] Error cambiando modo demo: {e}")
        return None