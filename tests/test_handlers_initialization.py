import pytest
import asyncio
from backend.main import initialize_mqtt_handler, initialize_websocket_handler

@pytest.mark.asyncio
async def test_initialize_websocket_handler_success(monkeypatch):
    class DummyWSHandler:
        async def connect(self): return True
    import backend.main as main
    monkeypatch.setattr(main, "WebSocketHandler", lambda app=None: DummyWSHandler())
    result = await initialize_websocket_handler(max_retries=2)
    assert result is True

@pytest.mark.asyncio
async def test_initialize_websocket_handler_failure(monkeypatch):
    class DummyWSHandler:
        async def connect(self): raise Exception("fail")
    import backend.main as main
    monkeypatch.setattr(main, "WebSocketHandler", lambda app=None: DummyWSHandler())
    result = await initialize_websocket_handler(max_retries=2)
    assert result is False

@pytest.mark.asyncio
async def test_initialize_mqtt_handler_success(monkeypatch):
    class DummyMQTTHandler:
        async def connect(self): return True
        async def subscribe(self, topic): return True
    import backend.main as main
    monkeypatch.setattr(main, "MQTTHandler", lambda: DummyMQTTHandler())
    monkeypatch.setattr(main, "get_config", lambda: type("C", (), {"mqtt": type("M", (), {"topic": "test"})()})())
    result = await initialize_mqtt_handler(max_retries=2)
    assert result is True

@pytest.mark.asyncio
async def test_initialize_mqtt_handler_failure(monkeypatch):
    class DummyMQTTHandler:
        async def connect(self): raise Exception("fail")
        async def subscribe(self, topic): return True
    import backend.main as main
    monkeypatch.setattr(main, "MQTTHandler", lambda: DummyMQTTHandler())
    monkeypatch.setattr(main, "get_config", lambda: type("C", (), {"mqtt": type("M", (), {"topic": "test"})()})())
    result = await initialize_mqtt_handler(max_retries=2)
    assert result is False