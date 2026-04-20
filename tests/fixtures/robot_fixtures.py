"""
Fixtures específicas para tests del robot
"""

import pytest
from unittest.mock import MagicMock, AsyncMock
import numpy as np


@pytest.fixture
def robot_state_data():
    """Datos de estado del robot."""
    return {
        "robotId": "prudencio-test-001",
        "status": "ready",
        "batteryLevel": 85,
        "pose": {
            "x": 1.5,
            "y": 2.3, 
            "theta": 0.5
        },
        "sensors": {
            "ultrasonic": {
                "distance": 150,
                "timestamp": "2025-08-08T12:00:00Z"
            },
            "line_sensors": {
                "values": [100, 200, 300, 400, 500],
                "threshold": 512,
                "line_detected": True
            },
            "camera": {
                "active": True,
                "resolution": [640, 480],
                "fps": 30
            }
        },
        "actuators": {
            "motors": {
                "left_speed": 120,
                "right_speed": 120,
                "direction": "forward"
            },
            "servos": {
                "camera_pan": 90,
                "camera_tilt": 45,
                "arm": 0
            }
        },
        "modes": {
            "automatic": False,
            "demo": False,
            "manual": True,
            "line_following": False
        },
        "observedAt": "2025-08-08T12:00:00Z"
    }


@pytest.fixture
def robot_commands():
    """Comandos de ejemplo para el robot."""
    return {
        "movement": [
            {"command": "move_forward", "params": {"speed": 100, "duration": 2.0}},
            {"command": "move_backward", "params": {"speed": 80, "duration": 1.5}},
            {"command": "turn_left", "params": {"speed": 90, "duration": 1.0}},
            {"command": "turn_right", "params": {"speed": 90, "duration": 1.0}},
            {"command": "stop", "params": {}}
        ],
        "servo": [
            {"command": "move_servo", "params": {"servo": "camera_pan", "angle": 90}},
            {"command": "move_servo", "params": {"servo": "camera_tilt", "angle": 45}},
            {"command": "move_servo", "params": {"servo": "arm", "angle": 180}}
        ],
        "sensors": [
            {"command": "read_sensors", "params": {}},
            {"command": "read_ultrasonic", "params": {}},
            {"command": "read_line_sensors", "params": {}}
        ],
        "system": [
            {"command": "ping", "params": {}},
            {"command": "reset", "params": {}},
            {"command": "calibrate", "params": {"sensor": "line"}}
        ]
    }


@pytest.fixture
def arduino_responses():
    """Respuestas simuladas del Arduino."""
    return {
        "ping": "PONG",
        "move_forward": "ACK:MOVE:FORWARD:100",
        "move_backward": "ACK:MOVE:BACKWARD:80", 
        "turn_left": "ACK:TURN:LEFT:90",
        "turn_right": "ACK:TURN:RIGHT:90",
        "stop": "ACK:STOP",
        "read_sensors": "SENSORS:DIST:150,LINE:100,200,300,400,500",
        "read_ultrasonic": "ULTRASONIC:150",
        "read_line_sensors": "LINE:100,200,300,400,500",
        "move_servo": "ACK:SERVO:PAN:90",
        "calibrate": "ACK:CALIBRATE:LINE",
        "reset": "ACK:RESET"
    }


@pytest.fixture
def mock_robot_hardware():
    """Mock completo del hardware del robot."""
    hardware = MagicMock()
    
    # Motor control
    hardware.move_forward = AsyncMock(return_value=True)
    hardware.move_backward = AsyncMock(return_value=True)
    hardware.turn_left = AsyncMock(return_value=True)
    hardware.turn_right = AsyncMock(return_value=True)
    hardware.stop = AsyncMock(return_value=True)
    hardware.set_speed = AsyncMock(return_value=True)
    
    # Servo control
    hardware.move_servo = AsyncMock(return_value=True)
    hardware.set_servo_angle = AsyncMock(return_value=True)
    
    # Sensor reading
    hardware.read_ultrasonic = AsyncMock(return_value=150)
    hardware.read_line_sensors = AsyncMock(return_value=[100, 200, 300, 400, 500])
    hardware.read_all_sensors = AsyncMock(return_value={
        "ultrasonic": 150,
        "line_sensors": [100, 200, 300, 400, 500],
        "battery": 85
    })
    
    # System commands
    hardware.ping = AsyncMock(return_value="PONG")
    hardware.reset = AsyncMock(return_value=True)
    hardware.calibrate = AsyncMock(return_value=True)
    
    # Status
    hardware.is_connected = MagicMock(return_value=True)
    hardware.get_status = MagicMock(return_value={
        "connected": True,
        "serial_port": "/dev/ttyUSB0",
        "baudrate": 9600,
        "last_command": "ping",
        "last_response": "PONG"
    })
    
    return hardware


@pytest.fixture
def mock_navigation_modes():
    """Mock de los modos de navegación."""
    modes = MagicMock()
    
    # Automatic mode
    modes.automatic = MagicMock()
    modes.automatic.start = AsyncMock(return_value=True)
    modes.automatic.stop = AsyncMock(return_value=True)
    modes.automatic.is_active = MagicMock(return_value=False)
    modes.automatic.step = AsyncMock(return_value=True)
    
    # Demo mode
    modes.demo = MagicMock()
    modes.demo.start = AsyncMock(return_value=True)
    modes.demo.stop = AsyncMock(return_value=True)
    modes.demo.is_active = MagicMock(return_value=False)
    modes.demo.step = AsyncMock(return_value=True)
    
    # Line following
    modes.line_following = MagicMock()
    modes.line_following.start = AsyncMock(return_value=True)
    modes.line_following.stop = AsyncMock(return_value=True)
    modes.line_following.is_active = MagicMock(return_value=False)
    modes.line_following.step = AsyncMock(return_value=True)
    
    # Obstacle avoidance
    modes.obstacle_avoidance = MagicMock()
    modes.obstacle_avoidance.start = AsyncMock(return_value=True)
    modes.obstacle_avoidance.stop = AsyncMock(return_value=True)
    modes.obstacle_avoidance.is_active = MagicMock(return_value=False)
    modes.obstacle_avoidance.step = AsyncMock(return_value=True)
    
    # Status
    modes.get_status = MagicMock(return_value={
        "automatic": False,
        "demo": False,
        "line_following": False,
        "obstacle_avoidance": False,
        "manual": True
    })
    
    return modes


@pytest.fixture
def sensor_data():
    """Datos de sensores simulados."""
    return {
        "ultrasonic": {
            "distance": 150,
            "max_range": 400,
            "min_range": 2,
            "unit": "cm"
        },
        "line_sensors": {
            "raw_values": [100, 200, 300, 400, 500],
            "normalized": [0.2, 0.4, 0.6, 0.8, 1.0],
            "threshold": 512,
            "line_position": 2,  # Centro
            "line_detected": True
        },
        "imu": {
            "acceleration": {"x": 0.1, "y": 0.0, "z": 9.8},
            "gyroscope": {"x": 0.0, "y": 0.0, "z": 0.1},
            "orientation": {"roll": 0.0, "pitch": 0.0, "yaw": 0.5}
        },
        "encoders": {
            "left": {"ticks": 1000, "rpm": 120},
            "right": {"ticks": 1020, "rpm": 125}
        },
        "battery": {
            "voltage": 12.5,
            "current": 2.3,
            "percentage": 85,
            "temperature": 25.5
        }
    }


@pytest.fixture
def test_image():
    """Imagen de prueba para tests de visión."""
    # Crear imagen de prueba 640x480 RGB
    return np.random.randint(0, 255, (480, 640, 3), dtype=np.uint8)


@pytest.fixture
def ai_detection_results():
    """Resultados de detección de IA simulados."""
    return {
        "faces": [
            {
                "name": "Persona_Test",
                "confidence": 0.85,
                "bbox": [100, 100, 200, 200],
                "landmarks": {
                    "left_eye": [120, 130],
                    "right_eye": [180, 130],
                    "nose": [150, 160],
                    "mouth": [150, 180]
                }
            }
        ],
        "objects": [
            {
                "label": "persona",
                "confidence": 0.92,
                "bbox": [80, 50, 250, 400],
                "class_id": 0
            },
            {
                "label": "silla",
                "confidence": 0.78,
                "bbox": [300, 200, 450, 400],
                "class_id": 56
            }
        ],
        "emotions": [
            {
                "emotion": "feliz",
                "confidence": 0.73,
                "bbox": [100, 100, 200, 200],
                "all_emotions": {
                    "feliz": 0.73,
                    "neutral": 0.15,
                    "triste": 0.08,
                    "enojado": 0.04
                }
            }
        ],
        "timestamp": "2025-08-08T12:00:00Z"
    }
