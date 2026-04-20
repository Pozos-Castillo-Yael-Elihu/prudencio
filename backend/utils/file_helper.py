import os
from utils.config_loader import load_config

# Archivo de configuración para parámetros globales
CONFIG_PATH = "/home/yoyobuxd/Escritorio/Prudencio/config/config.json"

if not os.path.exists(CONFIG_PATH):
    raise FileNotFoundError(f"El archivo de configuración no existe: {CONFIG_PATH}")

CONFIG = load_config(CONFIG_PATH)

# Validar campos requeridos
REQUIRED_FIELDS = ["debug", "log_file", "websocket", "mqtt", "robot"]
for field in REQUIRED_FIELDS:
    if field not in CONFIG:
        raise KeyError(f"Falta el campo requerido en la configuración: {field}")

# Configuración general
DEBUG = CONFIG["debug"]
LOG_FILE = CONFIG["log_file"]

# Configuración de WebSocket
WS_HOST = CONFIG["websocket"]["host"]
WS_PORT = CONFIG["websocket"]["port"]

# Configuración de MQTT
MQTT_BROKER = CONFIG["mqtt"]["broker"]
MQTT_PORT = CONFIG["mqtt"]["port"]
MQTT_TOPIC = CONFIG["mqtt"]["topic"]

# Configuración de robot
SERIAL_PORT = CONFIG["robot"]["serial_port"]
SERIAL_BAUDRATE = CONFIG["robot"]["baudrate"]