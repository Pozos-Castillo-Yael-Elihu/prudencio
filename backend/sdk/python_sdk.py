import requests
import logging
from typing import Optional, Dict, Any

logger = logging.getLogger("prudencio.sdk.python_sdk")

class PrudencioSDK:
    """
    SDK Python para interactuar con la API de Prudencio.
    Permite enviar comandos, consultar estado del sistema y controlar modos del robot.
    Maneja errores de forma robusta y registra eventos relevantes.
    """

    def __init__(self, api_base: str = "http://localhost:8000/api/v1", timeout: float = 3.0):
        self.api_base = api_base.rstrip("/")
        self.timeout = timeout

    def _request(self, method: str, endpoint: str, **kwargs) -> Optional[Dict[str, Any]]:
        url = f"{self.api_base}{endpoint}"
        try:
            response = requests.request(method, url, timeout=self.timeout, **kwargs)
            response.raise_for_status()
            try:
                return response.json()
            except Exception as e:
                logger.error(f"Respuesta JSON inválida de {url}: {e}")
                return None
        except requests.RequestException as e:
            logger.error(f"Error en la petición {method} {url}: {e}")
            return None

    def get_system_status(self) -> Optional[Dict[str, Any]]:
        """
        Obtiene el estado del sistema (CPU, memoria, disco, uptime, etc).
        """
        return self._request("GET", "/system/status")

    def send_command(self, command: str, parameters: Optional[Dict[str, Any]] = None) -> Optional[Dict[str, Any]]:
        """
        Envía un comando de movimiento o acción al robot.
        """
        data = {"command": command}
        if parameters:
            data["parameters"] = parameters
        return self._request("POST", "/robot/command", json=data)

    def set_auto_mode(self, active: bool = True) -> Optional[Dict[str, Any]]:
        """
        Activa o desactiva el modo automático del robot.
        """
        return self._request("POST", "/robot/mode/automatic", json={"active": active})

    def set_demo_mode(self, active: bool = True) -> Optional[Dict[str, Any]]:
        """
        Activa o desactiva el modo demostración del robot.
        """
        return self._request("POST", "/robot/mode/demo", json={"active": active})

    def get_modes_status(self) -> Optional[Dict[str, Any]]:
        """
        Consulta el estado actual de los modos (automático, demo).
        """
        return self._request("GET", "/robot/mode/status")

    def text_to_speech(self, text: str) -> Optional[Dict[str, Any]]:
        """
        Envía texto para que el robot lo convierta a voz.
        """
        return self._request("POST", "/robot/tts", json={"text": text})

    def get_robot_status(self) -> Optional[Dict[str, Any]]:
        """
        Consulta el estado actual del robot (sensores, actuadores, etc).
        """
        return self._request("GET", "/robot/status")

# Ejemplo de uso seguro
if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    sdk = PrudencioSDK()
    try:
        status = sdk.get_system_status()
        if status:
            print("Estado del sistema:", status)
        else:
            print("No se pudo obtener el estado del sistema.")
    except Exception as e:
        logger.exception(f"Error crítico usando el SDK: {e}")