from backend.utils.config_loader import load_config
from backend.constants import LOG_FILE  # Importar desde constants.py

# Cargar configuración desde config.json
config = load_config("/home/yoyobuxd/Escritorio/Prudencio/config/config.json")

# Otros parámetros de configuración
WS_HOST = config["websocket"]["host"]
WS_PORT = config["websocket"]["port"]