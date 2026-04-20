import socket
import platform
import psutil
import logging
from datetime import datetime, timezone
from fastapi import FastAPI, APIRouter, HTTPException
from typing import Dict, Any

# Configura el logger para registrar eventos y errores
logger = logging.getLogger("prudencio.utils.system_status")
router = APIRouter()

app = FastAPI()

def get_system_info() -> Dict[str, Any]:
    """
    Obtiene información detallada del sistema, incluyendo CPU, memoria, disco,
    uptime, hostname, versión de Python y timestamp.
    Maneja errores de forma robusta y registra cualquier excepción.
    """
    info = {}

    # Uso de CPU
    try:
        info["cpu_usage"] = psutil.cpu_percent(interval=0.5)
    except Exception as e:
        logger.error(f"Error obteniendo uso de CPU: {e}")
        info["cpu_usage"] = None

    # Uso de memoria RAM
    try:
        info["memory_usage"] = psutil.virtual_memory().percent
    except Exception as e:
        logger.error(f"Error obteniendo uso de memoria: {e}")
        info["memory_usage"] = None

    # Uso de disco
    try:
        info["disk_usage"] = psutil.disk_usage("/").percent
    except Exception as e:
        logger.error(f"Error obteniendo uso de disco: {e}")
        info["disk_usage"] = None

    # Uptime del sistema (segundos desde el arranque)
    try:
        boot_time = psutil.boot_time()
        now = datetime.now(timezone.utc).timestamp()
        info["uptime_seconds"] = round(now - boot_time, 2)
    except Exception as e:
        logger.error(f"Error obteniendo uptime: {e}")
        info["uptime_seconds"] = None

    # Hostname del sistema
    try:
        info["hostname"] = socket.gethostname()
    except Exception as e:
        logger.error(f"Error obteniendo hostname: {e}")
        info["hostname"] = None

    # Versión de la aplicación (si está disponible)
    try:
        import backend.main as backend_main
        info["version"] = getattr(backend_main, "__version__", "unknown")
    except Exception as e:
        logger.warning(f"No se pudo obtener la versión del backend: {e}")
        info["version"] = "unknown"

    # Versión de Python
    try:
        info["python_version"] = platform.python_version()
    except Exception as e:
        logger.error(f"Error obteniendo versión de Python: {e}")
        info["python_version"] = None

    # Timestamp ISO 8601
    info["observedAt"] = datetime.now(timezone.utc).isoformat()

    # Tipo para interoperabilidad (ejemplo con IEEE 1872)
    info["@type"] = "ieee1872:SystemState"

    return info

@router.get("/system/status", tags=["system"])
def get_status():
    """
    Endpoint para obtener el estado detallado del sistema.
    Devuelve métricas de CPU, memoria, disco, uptime, hostname, versión y timestamp.
    Si alguna métrica crítica falla, responde con error 500.
    """
    try:
        status = get_system_info()
        # Si alguna métrica crítica falla, responde con error 500
        if status["cpu_usage"] is None or status["memory_usage"] is None or status["disk_usage"] is None:
            logger.error("No se pudieron obtener todas las métricas críticas del sistema.")
            raise HTTPException(status_code=500, detail="Error obteniendo métricas del sistema")
        return status
    except HTTPException:
        raise
    except Exception as e:
        logger.exception(f"Error inesperado en /system/status: {e}")
        raise HTTPException(status_code=500, detail="Error interno al obtener el estado del sistema")

app.include_router(router)