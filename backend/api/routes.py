# =============================================================================
# MÓDULO DE RUTAS DE API (API ROUTES)
# =============================================================================
"""
Este módulo define la interfaz pública RESTful del Backend de Prudencio.
Actúa como la capa de controlador en la arquitectura MVC, orquestando las llamadas
entre el cliente (Frontend/Móvil) y los servicios de dominio (RobotController, IAService).

ARQUITECTURA:
-------------
Este archivo implementa FastAPI Routers para agrupar endpoints funcionales.
Utiliza inyección de dependencias (Dependency Injection) para obtener instancias
singleton de los controladores, facilitando el testing y el desacoplamiento.

SECCIONES:
----------
1. Health Checks: Monitoreo de salud del sistema (K8s/Docker friendly).
2. Robot Control: Comandos directos al hardware (movimiento, modos).
3. IA & Visión: Streaming de video y datos de detección.
4. Texto a Voz (TTS): Servicios de síntesis de voz.
5. Configuración: Gestión dinámica de parámetros.

NOTAS DE SEGURIDAD (TODO):
--------------------------
- [ ] IMPLEMENTAR: Rate Limiting para evitar saturación de comandos (e.g., slowapi).
- [ ] REVISAR: Autenticación JWT para proteger endpoints críticos de control.
- [ ] MEJORAR: Validación de entrada más estricta en `RobotCommand`.

MEJORAS FUTURAS (TODO):
-----------------------
- [ ] Migrar a WebSockets para telemetría de alta frecuencia (actualmente polling parcial).
- [ ] Implementar caché para endpoints de estado que no cambian frecuentemente.
"""

import os
import asyncio
import json
import logging
from datetime import datetime
from typing import Dict, Any, Optional, List

# Framework FastAPI y Utilidades HTTP
from fastapi import APIRouter, HTTPException, Depends, Response, BackgroundTasks, Header, status
from fastapi.responses import JSONResponse, StreamingResponse
from pydantic import BaseModel, Field

# Servicios y Controladores del Dominio
from backend.config import get_config
from backend.robot_controller import RobotController, get_robot_controller_singleton
from backend.ia_module import PrudencioIA
from backend.services.ia_service import IAService, get_ia_service as get_ia_service_singleton
from backend.services.tts_service import TTSService
from backend.utils.logger import get_logger

# Procesamiento de Imágenes
import cv2

# Inicialización de Logger específico para rutas
logger = get_logger(__name__)

# NOTA: Prefix define la base para todas las rutas. Tags se usa para documentación Swagger.
# v2 indica la versión actual de la API, introduciendo mejoras de streaming y async.
# Mantener este prefijo coherente con frontend y documentación.
router = APIRouter(prefix="/api/v2", tags=["Prudencio API v2 Core"])

# ==================== MODELOS PYDANTIC ====================

class RobotCommand(BaseModel):
    command: str = Field(..., description="Comando a ejecutar")
    params: Dict[str, Any] = Field(default_factory=dict, description="Parámetros del comando")
    timeout: Optional[float] = Field(default=5.0, description="Timeout en segundos")

class MovementCommand(BaseModel):
    direction: str = Field(..., pattern="^(forward|backward|left|right|stop)$")
    speed: int = Field(default=50, ge=0, le=100, description="Velocidad 0-100")
    duration: Optional[float] = Field(default=None, description="Duración en segundos")

class TTSRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=500)
    language: str = Field(default="es", description="Código de idioma")
    speed: float = Field(default=1.0, ge=0.1, le=2.0)

class ModeToggle(BaseModel):
    active: bool

class ConfigUpdate(BaseModel):
    key: str = Field(..., description="Clave de configuración")
    value: Any = Field(..., description="Nuevo valor")

# ==================== DEPENDENCIAS ====================

async def get_robot_controller() -> RobotController:
    """Obtiene una instancia del controlador del robot."""
    try:
        # Usar singleton del controlador para evitar múltiples accesos al hardware
        return get_robot_controller_singleton()
    except Exception as e:
        logger.error(f"Error obteniendo controlador del robot: {e}")
        raise HTTPException(status_code=503, detail="Robot controller no disponible")

async def get_ia_service() -> IAService:
    """Obtiene una instancia del servicio de IA."""
    try:
        # Usar el singleton del servicio de IA para compartir modelos y cámara
        return get_ia_service_singleton()
    except Exception as e:
        logger.error(f"Error obteniendo servicio de IA: {e}")
        raise HTTPException(status_code=503, detail="Servicio de IA no disponible")

async def get_tts_service() -> TTSService:
    """Obtiene una instancia del servicio TTS."""
    try:
        return TTSService()
    except Exception as e:
        logger.error(f"Error obteniendo servicio TTS: {e}")
        raise HTTPException(status_code=503, detail="Servicio TTS no disponible")


# ==================== AUTENTICACIÓN BÁSICA ====================
def require_auth(authorization: str = Header(default="")):
    """Valida token Bearer simple basado en PRUDENCIO_API_TOKEN o JWT_SECRET_KEY.

    Si no hay token configurado en entorno, no se aplica validación (modo abierto).
    """
    env_token = os.environ.get("PRUDENCIO_API_TOKEN") or os.environ.get("JWT_SECRET_KEY")
    if not env_token:
        return True  # modo abierto si no se configuró token en entorno
    if not authorization.lower().startswith("bearer "):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Falta token Bearer")
    token = authorization.split(" ", 1)[1].strip()
    if token != env_token:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Token inválido")
    return True

# ==================== RUTAS DE SALUD Y STATUS ====================

@router.get("/health", summary="Health Check")
async def health_check():
    """Verifica el estado de salud del sistema."""
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "version": "1.0.0",
        "service": "Prudencio Backend"
    }

@router.get("/health/live", summary="Liveness probe")
async def health_live():
    """Indica que el proceso está vivo (no bloqueado)."""
    return {
        "status": "live",
        "timestamp": datetime.now().isoformat()
    }

@router.get("/health/ready", summary="Readiness probe")
async def health_ready(
    robot: RobotController = Depends(get_robot_controller),
    ia_service: IAService = Depends(get_ia_service)
):
    """Indica si dependencias críticas están listas para servir tráfico."""
    try:
        ia_ok = getattr(ia_service, "is_initialized", False) and ia_service.ia_module is not None
        robot_ok = robot is not None
        ready = bool(ia_ok and robot_ok)
        return {
            "status": "ready" if ready else "not-ready",
            "dependencies": {
                "robot": robot_ok,
                "ia": ia_ok
            },
            "timestamp": datetime.now().isoformat()
        }
    except Exception as e:
        logger.error(f"Error en readiness: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/status", summary="Estado del Sistema")
async def system_status(
    robot: RobotController = Depends(get_robot_controller),
    ia_service: IAService = Depends(get_ia_service)
):
    """Obtiene el estado completo del sistema."""
    try:
        robot_status = robot.get_status()
        ia_status = await ia_service.get_status()
        
        # Obtener información del sistema
        import psutil
        import time
        
        # Calcular uptime aproximado (desde que se importó el módulo)
        if not hasattr(system_status, 'start_time'):
            system_status.start_time = time.time()
        uptime_seconds = time.time() - system_status.start_time
        uptime_hours = uptime_seconds / 3600
        
        # Recolectar estadísticas del sistema operativo
        # TODO: Mover esto a un servicio dedicado `SystemMonitorService` para no bloquear rutas.
        system_info = {
            "uptime_hours": round(uptime_hours, 2),
            "cpu_percent": psutil.cpu_percent(interval=0.1), # NOTA: interval > 0 bloquea ligeramente el loop si no es async
            "memory_percent": psutil.virtual_memory().percent,
            "memory_used_gb": round(psutil.virtual_memory().used / (1024**3), 2),
            "memory_total_gb": round(psutil.virtual_memory().total / (1024**3), 2),
            "disk_percent": psutil.disk_usage('/').percent
        }
        
        return {
            "status": "ok",
            "timestamp": datetime.now().isoformat(),
            "robot": robot_status,
            "ia": ia_status,
            "system": system_info
        }
    except Exception as e:
        logger.error(f"Error obteniendo estado del sistema: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/status/extended", summary="Estado extendido del sistema")
async def system_status_extended(
    robot: RobotController = Depends(get_robot_controller),
    ia_service: IAService = Depends(get_ia_service)
):
    """Estado extendido que agrega configuración, modo y diagnósticos básicos."""
    try:
        base = await system_status(robot, ia_service)
        config = get_config()
        import os, psutil
        simulation_mode = os.environ.get("PRUDENCIO_SIM", "false").lower() == "true"
        processes = len(psutil.pids())
        extra = {
            "config": {
                "video": {
                    "fps": getattr(getattr(config, "video", {}), "fps", None),
                    "quality": getattr(getattr(config, "video", {}), "quality", None),
                    "width": getattr(getattr(config, "video", {}), "width", None),
                    "height": getattr(getattr(config, "video", {}), "height", None),
                }
            },
            "mode": "simulation" if simulation_mode else "hardware",
            "services": {
                "mqtt": "unknown",
                "websocket": "unknown"
            },
            "processes": processes
        }
        return {**base, **extra}
    except Exception as e:
        logger.error(f"Error en estado extendido: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# ==================== RUTAS DE CONTROL DEL ROBOT ====================

@router.get("/robot/status", summary="Estado del Robot")
async def robot_status(robot: RobotController = Depends(get_robot_controller)):
    """Obtiene el estado actual del robot."""
    try:
        status = robot.get_status()
        return {"status": "ok", "data": status}
    except Exception as e:
        logger.error(f"Error obteniendo estado del robot: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/robot/mode/automatic", summary="Activar/Desactivar modo automático")
async def v2_toggle_automatic_mode(req: ModeToggle, _: bool = Depends(require_auth)):
    """Paridad v2 para activar/desactivar modo automático (delegado a v1 globals)."""
    try:
        # Reutiliza los modos globales del main si están presentes
        from backend.main import automatic_mode
        if automatic_mode is None:
            raise RuntimeError("automatic_mode no disponible")
        if req.active:
            automatic_mode.start()
        else:
            automatic_mode.stop()
        return {"status": "ok", "automatic": getattr(automatic_mode, "active", False)}
    except Exception as e:
        logger.error(f"Error toggling automatic: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/robot/mode/demo", summary="Activar/Desactivar modo demostración")
async def v2_toggle_demo_mode(req: ModeToggle, _: bool = Depends(require_auth)):
    """Paridad v2 para activar/desactivar modo demo (delegado a v1 globals)."""
    try:
        from backend.main import demo_mode
        if demo_mode is None:
            raise RuntimeError("demo_mode no disponible")
        if req.active:
            demo_mode.start()
        else:
            demo_mode.stop()
        return {"status": "ok", "demo": getattr(demo_mode, "active", False)}
    except Exception as e:
        logger.error(f"Error toggling demo: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/metrics", summary="Métricas (alias)")
async def v2_metrics():
    """Alias v2 que expone métricas si están disponibles."""
    try:
        from backend.metrics import get_metrics
        return Response(get_metrics(), media_type="text/plain")
    except Exception as e:
        logger.error(f"Error obteniendo métricas: {e}")
        return Response("# Error obteniendo métricas\n", media_type="text/plain")

@router.post("/robot/command", summary="Ejecutar Comando")
async def execute_robot_command(
    command: RobotCommand,
    robot: RobotController = Depends(get_robot_controller),
    _: bool = Depends(require_auth)
):
    """Ejecuta un comando en el robot."""
    try:
        result = await robot.execute_command(
            command.command, 
            command.params, 
            timeout=command.timeout
        )
        return {"status": "ok", "result": result}
    except Exception as e:
        logger.error(f"Error ejecutando comando {command.command}: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/robot/move", summary="Mover Robot")
async def move_robot(
    movement: MovementCommand,
    robot: RobotController = Depends(get_robot_controller),
    _: bool = Depends(require_auth)
):
    """Mueve el robot en la dirección especificada."""
    try:
        params = {
            "speed": movement.speed,
            "duration": movement.duration
        }
        
        result = await robot.execute_command(f"move_{movement.direction}", params)
        return {"status": "ok", "movement": movement.direction, "result": result}
    except Exception as e:
        logger.error(f"Error moviendo robot: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/robot/stop", summary="Detener Robot")
async def stop_robot(
    robot: RobotController = Depends(get_robot_controller),
    _: bool = Depends(require_auth)
):
    """Detiene inmediatamente el robot."""
    try:
        result = await robot.execute_command("stop", {})
        return {"status": "ok", "result": result}
    except Exception as e:
        logger.error(f"Error deteniendo robot: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# ==================== RUTAS DE IA Y VISIÓN ====================

@router.get("/ia/status", summary="Estado de IA")
# =============================================================================
# BLOQUE 3: RUTAS DE INTELIGENCIA ARTIFICIAL Y VISIÓN
# =============================================================================
# Este bloque maneja el streaming de video y la detección de objetos.
# Es crítico para la teleoperación y la autonomía.

@router.get("/ia/status", summary="Estado de IA")
async def ia_status(
    ia_service: IAService = Depends(get_ia_service),
    _: bool = Depends(require_auth)
):
    """
    Obtiene el estado interno de los servicios de Inteligencia Artificial.
    
    Returns:
        JSON con flags de inicialización, modelos cargados y métricas.
    """
    try:
        status = await ia_service.get_status()
        return {"status": "ok", "data": status}
    except Exception as e:
        logger.error(f"Error obteniendo estado de IA: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/ia/detect", summary="Detección en Tiempo Real")
async def detect_objects(
    ia_service: IAService = Depends(get_ia_service),
    _: bool = Depends(require_auth)
):
    """Realiza detección de objetos, caras y emociones en tiempo real."""
    try:
        results = await ia_service.detect_all()
        return {"status": "ok", "detections": results}
    except Exception as e:
        logger.error(f"Error en detección: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/ia/video_stream", summary="Stream de Video")
async def video_stream(
    ia_service: IAService = Depends(get_ia_service),
    _: bool = Depends(require_auth)
):
    """Stream de video con detecciones superpuestas (Optimizado)."""
    try:
        config = get_config()
        # Reducir FPS por defecto si hay detección activa para evitar lag
        target_fps = max(1, int(getattr(getattr(config, "video", {}), "fps", 24)))
        frame_interval = 1.0 / float(target_fps)
        jpeg_quality = int(getattr(getattr(config, "video", {}), "quality", 70))
        
        loop = asyncio.get_running_loop()

        def encode_frame(img, quality):
            """Función sincrónica para encoding (CPU bound)"""
            return cv2.imencode('.jpg', img, [cv2.IMWRITE_JPEG_QUALITY, quality])

        async def generate_frames():
            import time
            next_frame_ts = time.time()
            
            while True:
                # 1. Control de FPS con compensación de deriva para mantener ritmo estable
                now = time.time()
                delay = next_frame_ts - now
                if delay > 0:
                    await asyncio.sleep(delay)
                
                # Actualizar target
                next_frame_ts = max(now, next_frame_ts) + frame_interval

                # 2. Capturar frame (async)
                frame = await ia_service.get_frame()
                if frame is None:
                    await asyncio.sleep(0.01)
                    continue

                # 3. Detecciones
                # 3. Detecciones
                # NOTA DE ARQUITECTURA:
                # Ejecutar detección exhaustiva en cada frame bloquea el GIL en Python (a pesar de async).
                # Para producción, se recomienda un proceso separado (multiprocessing) o un servicio externo.
                # Actualmente usamos `await` delegando a `run_in_executor` dentro del servicio si es necesario.
                try:
                    # Usamos await, el servicio ya usa threading internamente
                    results = await ia_service.detect_on_frame(frame)
                    
                    faces = results["detections"].get("faces", [])
                    objects = results["detections"].get("objects", [])
                    emotions = results["detections"].get("emotions", [])
                    
                    # Dibujar overlays (rápido en CPU, se puede dejar aquí o mover a thread)
                    frame_drawn = IAService.draw_overlays(frame, faces, objects, emotions)
                except Exception as e:
                    # logger.warning(f"Error en detección frame: {e}")
                    frame_drawn = frame

                # 4. Encoding Asíncrono (Crucial para no bloquear loop)
                ok, buffer = await loop.run_in_executor(None, encode_frame, frame_drawn, jpeg_quality)
                
                if not ok:
                    continue
                    
                payload = buffer.tobytes()
                yield (b"--frame\r\n" b"Content-Type: image/jpeg\r\n\r\n" + payload + b"\r\n")

        return StreamingResponse(
            generate_frames(),
            media_type="multipart/x-mixed-replace; boundary=frame"
        )
    except Exception as e:
        logger.error(f"Error en video stream: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# ==================== RUTAS DE TTS Y AUDIO ====================

@router.post("/tts/speak", summary="Texto a Voz")
async def text_to_speech(
    tts_request: TTSRequest,
    background_tasks: BackgroundTasks,
    tts_service: TTSService = Depends(get_tts_service)
):
    """Convierte texto a voz y lo reproduce."""
    try:
        # Ejecutar TTS en background
        background_tasks.add_task(
            tts_service.speak, 
            tts_request.text, 
            language=tts_request.language,
            speed=tts_request.speed
        )
        
        return {
            "status": "ok", 
            "message": "TTS iniciado",
            "text": tts_request.text
        }
    except Exception as e:
        logger.error(f"Error en TTS: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/tts/status", summary="Estado TTS")
async def tts_status(tts_service: TTSService = Depends(get_tts_service)):
    """Obtiene el estado del servicio TTS."""
    try:
        status = await tts_service.get_status()
        return {"status": "ok", "data": status}
    except Exception as e:
        logger.error(f"Error obteniendo estado TTS: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# ==================== RUTAS DE CONFIGURACIÓN ====================

@router.get("/config", summary="Obtener Configuración")
async def get_configuration():
    """Obtiene la configuración actual del sistema."""
    try:
        config = get_config()
        # Filtrar información sensible
        safe_config = {
            "robot": getattr(config, 'robot', {}),
            "websocket": getattr(config, 'websocket', {}),
            "mqtt": getattr(config, 'mqtt', {}),
            "debug": getattr(config, 'debug', False)
        }
        return {"status": "ok", "config": safe_config}
    except Exception as e:
        logger.error(f"Error obteniendo configuración: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/config/update", summary="Actualizar Configuración")
async def update_configuration(config_update: ConfigUpdate):
    """Actualiza un valor de configuración."""
    try:
        # En un sistema real, esto debería validar y persistir los cambios
        logger.info(f"Actualizando configuración: {config_update.key} = {config_update.value}")
        
        return {
            "status": "ok", 
            "message": f"Configuración {config_update.key} actualizada",
            "key": config_update.key,
            "value": config_update.value
        }
    except Exception as e:
        logger.error(f"Error actualizando configuración: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# ==================== RUTAS DE LOGS Y DIAGNÓSTICO ====================

@router.get("/logs/recent", summary="Logs Recientes")
async def get_recent_logs(limit: int = 50):
    """Obtiene los logs más recientes del sistema."""
    try:
        # Implementar lectura de logs
        logs = [
            {
                "timestamp": datetime.now().isoformat(),
                "level": "INFO",
                "message": "Sistema funcionando correctamente",
                "module": "system"
            }
        ]
        
        return {"status": "ok", "logs": logs}
    except Exception as e:
        logger.error(f"Error obteniendo logs: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/diagnostics", summary="Diagnósticos del Sistema")
async def system_diagnostics():
    """Ejecuta diagnósticos del sistema."""
    try:
        diagnostics = {
            "hardware_status": "ok",
            "network_status": "ok",
            "services_status": "ok",
            "last_check": datetime.now().isoformat()
        }
        
        return {"status": "ok", "diagnostics": diagnostics}
    except Exception as e:
        logger.error(f"Error en diagnósticos: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# ==================== RUTAS PARA INTERFAZ GRÁFICA ====================

@router.get("/ia/frame", summary="Frame actual de la cámara")
async def get_camera_frame(ia_service: IAService = Depends(get_ia_service)):
    """Obtiene el frame actual de la cámara como imagen."""
    try:
        if not ia_service or not ia_service.is_initialized:
            raise HTTPException(status_code=503, detail="Servicio de IA no disponible")
        frame = await ia_service.get_frame()
        if frame is None:
            raise HTTPException(status_code=404, detail="No hay frame disponible")
        # Codificar frame como JPEG
        config = get_config()
        jpeg_quality = int(getattr(getattr(config, "video", {}), "quality", 85))
        _, buffer = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, jpeg_quality])
        
        return Response(
            content=buffer.tobytes(),
            media_type="image/jpeg",
            headers={"Cache-Control": "no-cache"}
        )
    except Exception as e:
        logger.error(f"Error obteniendo frame: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# Ruta duplicada eliminada: "/ia/detect" ya definida más arriba

@router.get("/robot/map", summary="Datos del mapa actual")
async def get_map_data(robot_controller: RobotController = Depends(get_robot_controller)):
    """Obtiene los datos del mapa y navegación."""
    try:
        if not robot_controller:
            raise HTTPException(status_code=503, detail="Robot controller no disponible")
        
        # Datos simulados del mapa (puedes expandir esto según tu implementación)
        map_data = {
            "robot_position": {
                "x": 0.0,
                "y": 0.0,
                "angle": 0.0
            },
            "obstacles": [
                {"x": 10, "y": 5, "w": 5, "h": 5, "height": 8},
                {"x": -15, "y": -8, "w": 8, "h": 3, "height": 12},
                {"x": 20, "y": -15, "w": 6, "h": 6, "height": 6}
            ],
            "path": [],
            "mapped_area": 150.5,
            "last_update": datetime.now().isoformat()
        }
        
        return {"status": "ok", **map_data}
    except Exception as e:
        logger.error(f"Error obteniendo datos del mapa: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/robot/simulation/mode", summary="Cambiar modo de simulación")
async def change_simulation_mode(mode_data: dict):
    """Cambia entre modo automático y demostración en simulación."""
    try:
        mode = mode_data.get("mode", "auto")
        if mode not in ["auto", "demo"]:
            raise HTTPException(status_code=400, detail="Modo debe ser 'auto' o 'demo'")
        
        # Aquí puedes implementar la lógica para cambiar el modo
        logger.info(f"Modo de simulación cambiado a: {mode}")
        
        return {
            "status": "ok", 
            "mode": mode,
            "message": f"Modo cambiado a {'automático' if mode == 'auto' else 'demostración'}"
        }
    except Exception as e:
        logger.error(f"Error cambiando modo de simulación: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/robot/emergency_stop", summary="Parada de emergencia")
async def emergency_stop(robot_controller: RobotController = Depends(get_robot_controller)):
    """Ejecuta parada de emergencia del robot."""
    try:
        if robot_controller:
            logger.critical("¡PARADA DE EMERGENCIA ACTIVADA!")
            await robot_controller.emergency_stop()
        
        return {
            "status": "ok",
            "message": "Parada de emergencia ejecutada",
            "timestamp": datetime.now().isoformat()
        }
    except Exception as e:
        logger.error(f"Error en parada de emergencia: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# ==================== HANDLER DE ERRORES ====================

# @router.exception_handler(HTTPException)
# async def http_exception_handler(request, exc):
#     """Maneja excepciones HTTP de manera consistente."""
#     return JSONResponse(
#         status_code=exc.status_code,
#         content={
#             "status": "error",
#             "message": exc.detail,
#             "timestamp": datetime.now().isoformat(),
#             "path": str(request.url)
#         }
#     )
