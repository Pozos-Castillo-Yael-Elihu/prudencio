"""
Constants for the Prudencio project.

Centralizes all constants used throughout the project, organized by category.
Ensures critical directories exist at import time.
"""

import os
import warnings
from typing import Dict, Final, List

# --- Base paths ---
PROJECT_ROOT: Final[str] = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONFIG_DIR: Final[str] = os.path.join(PROJECT_ROOT, "config")
LOGS_DIR: Final[str] = os.path.join(PROJECT_ROOT, "logs")

def _ensure_dir(path: str):
    """Asegura la existencia de un directorio; solo advierte si falla para no romper import."""
    try:
        os.makedirs(path, exist_ok=True)
    except Exception as e:
        warnings.warn(f"[constants.py] Could not create directory '{path}': {e}")

for _dir in (CONFIG_DIR, LOGS_DIR):
    _ensure_dir(_dir)

# --- Config file paths ---
DEFAULT_CONFIG_PATH: Final[str] = os.path.join(CONFIG_DIR, "config.json")

# --- Logging constants ---
LOG_FILE: Final[str] = os.path.join(LOGS_DIR, "debug.log")
ERROR_LOG_FILE: Final[str] = os.path.join(LOGS_DIR, "errorctl.txt")
LOG_FORMAT: Final[str] = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
LOG_DATE_FORMAT: Final[str] = "%Y-%m-%d %H:%M:%S"
LOG_LEVELS: Final[Dict[str, int]] = {
    "debug": 10,
    "info": 20,
    "warning": 30,
    "error": 40,
    "critical": 50
}

# --- WebSocket settings ---
DEFAULT_WS_HOST: Final[str] = "localhost"
DEFAULT_WS_PORT: Final[int] = 8765

# --- MQTT settings ---
DEFAULT_MQTT_BROKER: Final[str] = "localhost"
DEFAULT_MQTT_PORT: Final[int] = 1883
DEFAULT_MQTT_TOPIC: Final[str] = "prudencio/commands"
DEFAULT_MQTT_QOS: Final[int] = 1
DEFAULT_MQTT_CLIENT_ID: Final[str] = "prudencio_backend"
DEFAULT_MQTT_KEEPALIVE: Final[int] = 60

# --- Serial communication settings ---
DEFAULT_SERIAL_PORT: Final[str] = "/dev/ttyUSB0"
DEFAULT_SERIAL_BAUDRATE: Final[int] = 115200
DEFAULT_SERIAL_TIMEOUT: Final[float] = 1.0

# --- API settings ---
DEFAULT_API_HOST: Final[str] = "0.0.0.0"
DEFAULT_API_PORT: Final[int] = 8000
API_PREFIX: Final[str] = "/api/v1"

# --- TTS settings ---
DEFAULT_TTS_RATE: Final[int] = 150
DEFAULT_TTS_VOLUME: Final[float] = 1.0
SUPPORTED_TTS_VOICES: Final[List[str]] = ["spanish", "english", "spanish-latin-am"]

# --- Video streaming settings ---
DEFAULT_CAMERA_INDEX: Final[int] = 0
DEFAULT_VIDEO_WIDTH: Final[int] = 640
DEFAULT_VIDEO_HEIGHT: Final[int] = 480
DEFAULT_VIDEO_FPS: Final[int] = 30
DEFAULT_VIDEO_QUALITY: Final[int] = 85  # JPEG quality for streaming

# --- Robot controller settings ---
DEFAULT_MOTOR_SPEED: Final[int] = 50  # Default speed percentage
DEFAULT_SERVO_MIN: Final[int] = 0
DEFAULT_SERVO_MAX: Final[int] = 180
DEFAULT_PID_KP: Final[float] = 1.0
DEFAULT_PID_KI: Final[float] = 0.0
DEFAULT_PID_KD: Final[float] = 0.0

# --- Command-related constants ---
ROBOT_COMMANDS: Final[List[str]] = [
    "move_forward", "move_backward", "turn_left", "turn_right", "stop",
    "set_speed", "set_servo", "reset"
]

# --- Validation for critical lists (fail early if misconfigured) ---
if not all(isinstance(cmd, str) for cmd in ROBOT_COMMANDS):
    raise ValueError("[constants.py] All ROBOT_COMMANDS must be strings")

if not all(isinstance(voice, str) for voice in SUPPORTED_TTS_VOICES):
    raise ValueError("[constants.py] All SUPPORTED_TTS_VOICES must be strings")
