import logging
from fastapi import APIRouter, HTTPException, Request, status
from fastapi.responses import JSONResponse
from typing import Dict, Any
import psutil
import socket
import platform
from datetime import datetime, timezone

# Configuración del logger para el dashboard analytics
logger = logging.getLogger("prudencio.analytics.dashboard")
router = APIRouter(prefix="/analytics", tags=["dashboard"])

def get_dashboard_metrics() -> Dict[str, Any]:
    """
    Obtiene las métricas principales del sistema para el dashboard.
    Incluye CPU, memoria, disco, uptime, hostname, versión de Python y timestamp.
    Maneja errores de forma robusta y registra cualquier excepción.
    """
    metrics = {}
    # Uso de CPU
    try:
        metrics["cpu_usage"] = psutil.cpu_percent(interval=0.5)
    except Exception as e:
        logger.error(f"Error obteniendo uso de CPU: {e}")
        metrics["cpu_usage"] = None

    # Uso de memoria RAM
    try:
        metrics["memory_usage"] = psutil.virtual_memory().percent
    except Exception as e:
        logger.error(f"Error obteniendo uso de memoria: {e}")
        metrics["memory_usage"] = None

    # Uso de disco
    try:
        metrics["disk_usage"] = psutil.disk_usage("/").percent
    except Exception as e:
        logger.error(f"Error obteniendo uso de disco: {e}")
        metrics["disk_usage"] = None

    # Uptime del sistema
    try:
        boot_time = psutil.boot_time()
        now = datetime.now(timezone.utc).timestamp()
        metrics["uptime_seconds"] = round(now - boot_time, 2)
    except Exception as e:
        logger.error(f"Error obteniendo uptime: {e}")
        metrics["uptime_seconds"] = None

    # Hostname del sistema
    try:
        metrics["hostname"] = socket.gethostname()
    except Exception as e:
        logger.error(f"Error obteniendo hostname: {e}")
        metrics["hostname"] = None

    # Versión de Python
    try:
        metrics["python_version"] = platform.python_version()
    except Exception as e:
        logger.error(f"Error obteniendo versión de Python: {e}")
        metrics["python_version"] = None

    # Timestamp ISO 8601
    metrics["observedAt"] = datetime.now(timezone.utc).isoformat()

    # Tipo para interoperabilidad (ejemplo con IEEE 1872)
    metrics["@type"] = "ieee1872:SystemState"

    return metrics

@router.get("/dashboard/status", tags=["dashboard"])
async def dashboard_status(request: Request):
    """
    Endpoint para obtener el estado del sistema para el dashboard.
    Devuelve métricas de CPU, memoria, disco, uptime, hostname, versión y timestamp.
    Si alguna métrica crítica falla, responde con error 500.
    """
    try:
        metrics = get_dashboard_metrics()
        # Validación de métricas críticas
        if metrics["cpu_usage"] is None or metrics["memory_usage"] is None or metrics["disk_usage"] is None:
            logger.error("No se pudieron obtener todas las métricas críticas del sistema para el dashboard.")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Error obteniendo métricas del sistema"
            )
        return JSONResponse(content=metrics)
    except HTTPException:
        raise
    except Exception as e:
        logger.exception(f"Error inesperado en /analytics/dashboard/status: {e}")
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={"msg": "Error interno al obtener el estado del dashboard", "detail": str(e)},
        )