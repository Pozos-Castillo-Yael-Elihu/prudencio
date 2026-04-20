import pytest
from fastapi.testclient import TestClient
from backend.main import app

client = TestClient(app)

def test_publish_robot_telemetry_mqtt(monkeypatch):
    # Simula que mqtt_handler está disponible y responde correctamente
    class DummyMQTTHandler:
        async def send_message(self, topic, data):
            assert topic == "prudencio/telemetry"
            assert isinstance(data, dict)
            return True
    from backend import main
    monkeypatch.setattr(main, "mqtt_handler", DummyMQTTHandler())
    # Llama a la función directamente (no endpoint)
    import asyncio
    telemetry = {"foo": "bar"}
    result = asyncio.run(main.publish_robot_telemetry(telemetry))
    assert result is True

def test_broadcast_to_clients_ws(monkeypatch):
    # Simula que ws_handler está disponible y responde correctamente
    class DummyWSHandler:
        async def broadcast(self, message):
            assert isinstance(message, dict)
            return 3  # Simula 3 clientes
    from backend import main
    monkeypatch.setattr(main, "ws_handler", DummyWSHandler())
    import asyncio
    message = {"type": "test", "data": 123}
    result = asyncio.run(main.broadcast_to_clients(message))
    assert result == 3