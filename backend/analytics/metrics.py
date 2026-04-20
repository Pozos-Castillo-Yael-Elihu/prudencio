import logging
from fastapi import APIRouter, HTTPException, status
from fastapi.responses import JSONResponse
from typing import Dict, Any
import psutil
import platform
import socket
from datetime import datetime, timezone

# Configuración del logger para el módulo de métricas
logger = logging.getLogger("prudencio.analytics.metrics")
router = APIRouter(prefix="/analytics", tags=["metrics"])

def collect_system_metrics() -> Dict[str, Any]:
    """
    Recopila métricas detalladas del sistema para monitoreo y diagnóstico.
    Incluye uso de CPU, memoria, disco, uptime, hostname, versión de Python y timestamp.
    El manejo de errores es robusto: cada métrica se captura individualmente y se loguean los fallos.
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

@router.get("/metrics", tags=["metrics"])
async def get_metrics():
    """
    Endpoint para exponer métricas detalladas del sistema.
    Devuelve un JSON con CPU, memoria, disco, uptime, hostname, versión y timestamp.
    Si alguna métrica crítica falla, responde con error 500 y detalle.
    """
    try:
        metrics = collect_system_metrics()
        # Validación de métricas críticas
        if metrics["cpu_usage"] is None or metrics["memory_usage"] is None or metrics["disk_usage"] is None:
            logger.error("No se pudieron obtener todas las métricas críticas del sistema.")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Error obteniendo métricas críticas del sistema"
            )
        return JSONResponse(content=metrics)
    except HTTPException:
        raise
    except Exception as e:
        logger.exception(f"Error inesperado en /analytics/metrics: {e}")
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={"msg": "Error interno al obtener métricas del sistema", "detail": str(e)},
        )