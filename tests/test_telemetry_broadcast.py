import pytest
import asyncio
from backend.main import publish_robot_telemetry, broadcast_to_clients

@pytest.mark.asyncio
async def test_publish_robot_telemetry_success(monkeypatch):
    # Simula que mqtt_handler y ws_handler están disponibles y funcionan
    class DummyMQTTHandler:
        async def send_message(self, topic, data):
            assert topic == "prudencio/telemetry"
            return True
    class DummyWSHandler:
        async def broadcast_to_topic(self, topic, message):
            assert topic == "telemetry"
            return 2  # Simula 2 clientes recibieron el mensaje

    import backend.main as main
    monkeypatch.setattr(main, "mqtt_handler", DummyMQTTHandler())
    monkeypatch.setattr(main, "ws_handler", DummyWSHandler())
    telemetry = {"foo": "bar"}
    result = await publish_robot_telemetry(telemetry)
    assert result is True

@pytest.mark.asyncio
async def test_publish_robot_telemetry_partial(monkeypatch):
    # Solo uno de los canales funciona
    class DummyMQTTHandler:
        async def send_message(self, topic, data):
            return False
    class DummyWSHandler:
        async def broadcast_to_topic(self, topic, message):
            return 1
    import backend.main as main
    monkeypatch.setattr(main, "mqtt_handler", DummyMQTTHandler())
    monkeypatch.setattr(main, "ws_handler", DummyWSHandler())
    telemetry = {"foo": "bar"}
    result = await publish_robot_telemetry(telemetry)
    assert result is True  # Al menos uno funciona

@pytest.mark.asyncio
async def test_publish_robot_telemetry_failure(monkeypatch):
    # Ningún canal disponible
    import backend.main as main
    monkeypatch.setattr(main, "mqtt_handler", None)
    monkeypatch.setattr(main, "ws_handler", None)
    telemetry = {"foo": "bar"}
    result = await publish_robot_telemetry(telemetry)
    assert result is False

@pytest.mark.asyncio
async def test_broadcast_to_clients_success(monkeypatch):
    class DummyWSHandler:
        async def broadcast(self, message):
            assert message == {"type": "test"}
            return 3
    import backend.main as main
    monkeypatch.setattr(main, "ws_handler", DummyWSHandler())
    result = await broadcast_to_clients({"type": "test"})
    assert result == 3

@pytest.mark.asyncio
async def test_broadcast_to_clients_no_handler(monkeypatch):
    import backend.main as main
    monkeypatch.setattr(main, "ws_handler", None)
    result = await broadcast_to_clients({"type": "test"})
    assert result == 0