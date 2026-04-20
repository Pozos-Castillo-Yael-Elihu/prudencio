"""
Fixtures comunes para tests de Prudencio
"""

import pytest
import os
import tempfile
import json
from pathlib import Path

try:
    from fastapi.testclient import TestClient
    FASTAPI_AVAILABLE = True
except ImportError:
    TestClient = None
    FASTAPI_AVAILABLE = False

import pytest
import asyncio
from unittest.mock import MagicMock, AsyncMock
from fastapi.testclient import TestClient
from backend.main import app


@pytest.fixture
def client():
    """Cliente de prueba para la API."""
    return TestClient(app)


@pytest.fixture
def mock_robot_controller():
    """Mock del controlador del robot."""
    controller = AsyncMock()
    controller.execute_command = AsyncMock(return_value={"status": "success"})
    controller.get_status = MagicMock(return_value={
        "connected": True,
        "status": "ready",
        "battery": 85,
        "position": {"x": 0, "y": 0, "theta": 0}
    })
    controller.initialize = AsyncMock(return_value=True)
    controller.cleanup = AsyncMock()
    return controller


@pytest.fixture
def mock_mqtt_handler():
    """Mock del handler MQTT."""
    handler = AsyncMock()
    handler.connect = AsyncMock(return_value=True)
    handler.disconnect = AsyncMock(return_value=True)
    handler.send_message = AsyncMock(return_value=True)
    handler.subscribe = AsyncMock(return_value=True)
    handler.is_connected = MagicMock(return_value=True)
    return handler


@pytest.fixture
def mock_ws_handler():
    """Mock del handler WebSocket."""
    handler = AsyncMock()
    handler.connect = AsyncMock(return_value=True)
    handler.disconnect = AsyncMock(return_value=True)
    handler.broadcast_to_topic = AsyncMock(return_value=5)  # 5 clientes
    handler.send_to_client = AsyncMock(return_value=True)
    handler.get_client_count = MagicMock(return_value=3)
    handler.clients = []
    return handler


@pytest.fixture
def mock_tts_handler():
    """Mock del handler TTS."""
    handler = AsyncMock()
    handler.say = AsyncMock(return_value=True)
    handler.is_speaking = MagicMock(return_value=False)
    handler.stop = AsyncMock(return_value=True)
    handler.pause = AsyncMock(return_value=True)
    handler.resume = AsyncMock(return_value=True)
    handler.get_status = MagicMock(return_value={
        "enabled": True,
        "speaking": False,
        "queue_size": 0
    })
    return handler


@pytest.fixture
def mock_ia_module():
    """Mock del módulo de IA."""
    module = AsyncMock()
    module.process_frame = AsyncMock(return_value={
        "faces": [{"name": "Persona", "confidence": 0.85}],
        "objects": [{"label": "persona", "confidence": 0.9}],
        "emotions": [{"emotion": "feliz", "confidence": 0.7}]
    })
    module.initialize = AsyncMock(return_value=True)
    module.cleanup = AsyncMock()
    module.is_initialized = MagicMock(return_value=True)
    return module


@pytest.fixture
def sample_config():
    """Configuración de ejemplo para tests."""
    return {
        "debug": True,
        "log_file": "logs/test.log",
        "websocket": {
            "host": "0.0.0.0",
            "port": 8001
        },
        "mqtt": {
            "broker": "localhost",
            "port": 1883,
            "topic": "prudencio/test"
        },
        "robot": {
            "serial_port": "/dev/null",
            "baudrate": 9600,
            "simulation": True
        },
        "ia": {
            "camera_index": 0,
            "simulation": True,
            "confidence_thresholds": {
                "face_recognition": 0.6,
                "object_detection": 0.5,
                "emotion_recognition": 0.4
            }
        }
    }


@pytest.fixture
def sample_telemetry():
    """Datos de telemetría de ejemplo."""
    return {
        "timestamp": "2025-08-08T12:00:00Z",
        "robot_id": "prudencio-test",
        "status": "active",
        "position": {"x": 1.5, "y": 2.3, "theta": 0.5},
        "battery": 85,
        "sensors": {
            "ultrasonic": 150,
            "line_sensors": [100, 200, 300, 400, 500],
            "camera": True
        },
        "actuators": {
            "motors": {"left": 120, "right": 120},
            "servo": {"pan": 90, "tilt": 45}
        }
    }


@pytest.fixture
def sample_command():
    """Comando de ejemplo."""
    return {
        "commandType": "move_forward",
        "parameters": {"speed": 100, "duration": 2.0},
        "issuedBy": "test_user",
        "issuedAt": "2025-08-08T12:00:00Z"
    }


@pytest.fixture(scope="session")
def event_loop():
    """Event loop para tests asíncronos."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest.fixture
def mock_serial():
    """Mock de puerto serie."""
    serial_mock = MagicMock()
    serial_mock.write = MagicMock()
    serial_mock.readline = MagicMock(return_value=b"ACK\n")
    serial_mock.read_all = MagicMock(return_value=b"OK\n")
    serial_mock.close = MagicMock()
    serial_mock.is_open = True
    return serial_mock


@pytest.fixture
def mock_camera():
    """Mock de cámara."""
    import numpy as np
    
    camera_mock = MagicMock()
    # Frame de ejemplo (imagen 640x480 RGB)
    sample_frame = np.random.randint(0, 255, (480, 640, 3), dtype=np.uint8)
    camera_mock.read = MagicMock(return_value=(True, sample_frame))
    camera_mock.isOpened = MagicMock(return_value=True)
    camera_mock.release = MagicMock()
    return camera_mock


@pytest.fixture
def mock_audio():
    """Mock de sistema de audio."""
    audio_mock = MagicMock()
    audio_mock.record = MagicMock(return_value=b"audio_data")
    audio_mock.play = MagicMock()
    audio_mock.stop = MagicMock()
    audio_mock.is_recording = MagicMock(return_value=False)
    audio_mock.is_playing = MagicMock(return_value=False)
    return audio_mock
