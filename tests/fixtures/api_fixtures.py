"""
Fixtures para tests de API
"""

import pytest
from unittest.mock import MagicMock, AsyncMock, patch
from fastapi.testclient import TestClient
import json


@pytest.fixture
def api_client():
    """Cliente de prueba para la API con configuración específica."""
    from backend.main import app
    return TestClient(app)


@pytest.fixture
def auth_headers():
    """Headers de autenticación para tests."""
    return {
        "Authorization": "Bearer test_token",
        "Content-Type": "application/json"
    }


@pytest.fixture
def api_responses():
    """Respuestas estándar de la API."""
    return {
        "health_ok": {
            "@type": "ieee1872:HealthState",
            "status": "healthy",
            "timestamp": "2025-08-08T12:00:00Z",
            "components": {
                "websocket": {"status": "healthy", "clients": 5},
                "mqtt": {"status": "healthy", "connected": True},
                "robot_controller": {"status": "healthy", "connected": True},
                "ia_module": {"status": "healthy", "initialized": True}
            },
            "system": {
                "cpu_usage": 25.5,
                "memory_usage": 45.2,
                "disk_usage": 30.1,
                "uptime": 3600
            }
        },
        "robot_status_ok": {
            "@type": "ieee1872:RobotState",
            "robotId": "prudencio-test",
            "status": "ready",
            "batteryLevel": 85,
            "pose": {"x": 0.0, "y": 0.0, "theta": 0.0},
            "observedAt": "2025-08-08T12:00:00Z"
        },
        "command_success": {
            "@type": "ieee1872:ActuatorCommand",
            "commandType": "move_forward",
            "parameters": {"speed": 100},
            "status": "success",
            "executedAt": "2025-08-08T12:00:00Z"
        },
        "error_404": {
            "status": "error",
            "code": 404,
            "message": "Resource not found",
            "timestamp": "2025-08-08T12:00:00Z"
        },
        "error_500": {
            "status": "error", 
            "code": 500,
            "message": "Internal server error",
            "timestamp": "2025-08-08T12:00:00Z"
        },
        "validation_error": {
            "status": "error",
            "code": 422,
            "message": "Validation error",
            "details": {
                "errors": [
                    {
                        "field": "command",
                        "message": "field required",
                        "type": "value_error.missing"
                    }
                ]
            }
        }
    }


@pytest.fixture
def valid_payloads():
    """Payloads válidos para tests de API."""
    return {
        "robot_command": {
            "command": "move_forward",
            "parameters": {"speed": 100, "duration": 2.0}
        },
        "ieee_command": {
            "commandType": "move_forward",
            "parameters": {"speed": 100, "duration": 2.0},
            "issuedBy": "test_user",
            "issuedAt": "2025-08-08T12:00:00Z"
        },
        "tts_request": {
            "text": "Hola, soy Prudencio"
        },
        "move_request": {
            "speed": 100,
            "duration": 2.0
        },
        "servo_request": {
            "servo": "camera_pan",
            "angle": 90
        },
        "mode_activation": {
            "mode": "automatic",
            "enabled": True
        }
    }


@pytest.fixture
def invalid_payloads():
    """Payloads inválidos para tests de validación."""
    return {
        "missing_command": {},
        "invalid_command_type": {
            "command": 123  # Debe ser string
        },
        "invalid_parameters": {
            "command": "move_forward",
            "parameters": "not_a_dict"  # Debe ser dict
        },
        "missing_text": {
            # Falta el campo 'text' para TTS
        },
        "invalid_speed": {
            "speed": "fast"  # Debe ser número
        },
        "out_of_range_speed": {
            "speed": 300  # Fuera del rango válido
        },
        "invalid_duration": {
            "duration": "long"  # Debe ser número
        },
        "negative_duration": {
            "duration": -1.0  # No puede ser negativo
        },
        "invalid_servo": {
            "servo": "invalid_servo",
            "angle": 90
        },
        "out_of_range_angle": {
            "servo": "camera_pan",
            "angle": 270  # Fuera del rango 0-180
        }
    }


@pytest.fixture
def mock_app_dependencies():
    """Mock de todas las dependencias de la aplicación."""
    with patch('backend.main.robot_controller') as mock_robot, \
         patch('backend.main.mqtt_handler') as mock_mqtt, \
         patch('backend.main.ws_handler') as mock_ws, \
         patch('backend.main.tts_handler') as mock_tts, \
         patch('backend.main.ia_module') as mock_ia:
        
        # Configurar robot controller
        mock_robot.execute_command = AsyncMock(return_value={"status": "success"})
        mock_robot.get_status = MagicMock(return_value={
            "connected": True,
            "status": "ready"
        })
        
        # Configurar MQTT handler
        mock_mqtt.send_message = AsyncMock(return_value=True)
        mock_mqtt.is_connected = MagicMock(return_value=True)
        
        # Configurar WebSocket handler
        mock_ws.broadcast_to_topic = AsyncMock(return_value=5)
        mock_ws.get_client_count = MagicMock(return_value=3)
        
        # Configurar TTS handler
        mock_tts.say = AsyncMock(return_value=True)
        mock_tts.get_status = MagicMock(return_value={
            "enabled": True,
            "speaking": False
        })
        
        # Configurar IA module
        mock_ia.process_frame = AsyncMock(return_value={
            "faces": [],
            "objects": [],
            "emotions": []
        })
        mock_ia.is_initialized = MagicMock(return_value=True)
        
        yield {
            "robot": mock_robot,
            "mqtt": mock_mqtt,
            "ws": mock_ws,
            "tts": mock_tts,
            "ia": mock_ia
        }


@pytest.fixture
def system_metrics():
    """Métricas del sistema para tests."""
    return {
        "cpu_usage": 25.5,
        "memory_usage": 45.2,
        "disk_usage": 30.1,
        "temperature": 42.5,
        "uptime": 3600,
        "network": {
            "bytes_sent": 1024000,
            "bytes_recv": 2048000,
            "packets_sent": 1500,
            "packets_recv": 3000
        },
        "processes": [
            {"pid": 1234, "name": "python", "cpu_percent": 15.2},
            {"pid": 5678, "name": "uvicorn", "cpu_percent": 8.3}
        ]
    }


@pytest.fixture
def websocket_messages():
    """Mensajes de ejemplo para WebSocket."""
    return {
        "telemetry": {
            "type": "telemetry",
            "data": {
                "robot_id": "prudencio-test",
                "timestamp": "2025-08-08T12:00:00Z",
                "status": "active",
                "position": {"x": 1.5, "y": 2.3, "theta": 0.5},
                "battery": 85
            }
        },
        "command": {
            "type": "command",
            "data": {
                "command": "move_forward",
                "parameters": {"speed": 100}
            }
        },
        "status_update": {
            "type": "status",
            "data": {
                "component": "robot",
                "status": "ready",
                "timestamp": "2025-08-08T12:00:00Z"
            }
        },
        "error": {
            "type": "error",
            "data": {
                "message": "Connection lost",
                "code": "CONN_ERROR",
                "timestamp": "2025-08-08T12:00:00Z"
            }
        }
    }


@pytest.fixture
def mqtt_messages():
    """Mensajes de ejemplo para MQTT."""
    return {
        "command": {
            "topic": "prudencio/commands",
            "payload": {
                "command": "move_forward",
                "parameters": {"speed": 100},
                "timestamp": "2025-08-08T12:00:00Z"
            }
        },
        "telemetry": {
            "topic": "prudencio/telemetry",
            "payload": {
                "robot_id": "prudencio-test",
                "status": "active",
                "position": {"x": 1.5, "y": 2.3, "theta": 0.5},
                "battery": 85,
                "timestamp": "2025-08-08T12:00:00Z"
            }
        },
        "status": {
            "topic": "prudencio/status",
            "payload": {
                "component": "robot",
                "status": "ready",
                "timestamp": "2025-08-08T12:00:00Z"
            }
        }
    }


@pytest.fixture
def test_scenarios():
    """Escenarios de prueba complejos."""
    return {
        "robot_mission": {
            "name": "Patrol Mission",
            "commands": [
                {"command": "move_forward", "params": {"speed": 100, "duration": 3.0}},
                {"command": "turn_right", "params": {"speed": 80, "duration": 1.0}},
                {"command": "move_forward", "params": {"speed": 100, "duration": 2.0}},
                {"command": "turn_left", "params": {"speed": 80, "duration": 1.0}},
                {"command": "stop", "params": {}}
            ]
        },
        "sensor_calibration": {
            "name": "Sensor Calibration",
            "steps": [
                {"action": "read_sensors", "expected": "all_sensors_data"},
                {"action": "calibrate_line", "expected": "calibration_complete"},
                {"action": "test_movement", "expected": "movement_ok"}
            ]
        },
        "error_recovery": {
            "name": "Error Recovery",
            "scenarios": [
                {"error": "connection_lost", "recovery": "reconnect"},
                {"error": "low_battery", "recovery": "return_to_base"},
                {"error": "obstacle_detected", "recovery": "stop_and_navigate"}
            ]
        }
    }
