import unittest
from backend.ws_handler import WebSocketHandler
from backend.mqtt_handler import MQTTHandler

class TestBackend(unittest.TestCase):
    def test_websocket_initialization(self):
        ws_handler = WebSocketHandler()
        self.assertEqual(len(ws_handler.clients), 0)  # No debe haber clientes al inicio

    def test_mqtt_initialization(self):
        mqtt_handler = MQTTHandler()
        self.assertIsNotNone(mqtt_handler.client)  # El cliente MQTT debe estar inicializado

if __name__ == "__main__":
    unittest.main()

import pytest
from fastapi.testclient import TestClient
from backend.main import app

client = TestClient(app)

def test_system_status():
    response = client.get("/system-status")
    assert response.status_code == 200
    data = response.json()
    assert "cpu" in data
    assert "memory" in data
    assert "disk" in data

def test_api_v1_system_status():
    response = client.get("/api/v1/system/status")
    assert response.status_code == 200
    data = response.json()
    assert "@type" in data
    assert "cpu_usage" in data