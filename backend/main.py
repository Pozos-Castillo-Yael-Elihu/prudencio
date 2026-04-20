# =============================================================================
# PRUDENCIO ROBOT BACKEND - SERVIDOR PRINCIPAL Y ORQUESTADOR DEL SISTEMA
# =============================================================================
"""
MÓDULO PRINCIPAL DEL BACKEND PRUDENCIO
=======================================

Este módulo constituye el núcleo central del sistema robótico Prudencio,
implementando el servidor FastAPI principal que orquesta todas las funcionalidades
del robot incluyendo control de hardware, inteligencia artificial, comunicación
en tiempo real, y gestión de la interfaz web accesible.

ARQUITECTURA GENERAL:
---------------------
┌─────────────────────────────────────────────────────────────┐
│                    PRUDENCIO BACKEND                        │
├─────────────────────────────────────────────────────────────┤
│  FastAPI Server (Puerto 8000)                              │
│  ├── API REST Endpoints (/api/v1/*)                        │
│  ├── WebSocket Handler (/ws)                               │
│  ├── Static Files Server (/static)                         │
│  └── Frontend SPA (/)                                      │
├─────────────────────────────────────────────────────────────┤
│  Controladores de Robot                                    │
│  ├── RobotController (Hardware Real)                       │
│  ├── RobotControllerSim (Simulación)                       │
│  └── RobotControllerBase (Interfaz Abstracta)              │
├─────────────────────────────────────────────────────────────┤
│  Módulos de Inteligencia Artificial                        │
│  ├── Reconocimiento Facial (face_recognition)              │
│  ├── Detección de Objetos (TensorFlow/YOLO)               │
│  ├── Análisis de Emociones (DeepFace)                     │
│  └── Procesamiento de Voz (NLU/TTS)                       │
├─────────────────────────────────────────────────────────────┤
│  Servicios de Comunicación                                 │
│  ├── MQTT Broker (IoT Devices)                            │
│  ├── WebSocket Manager (Real-time)                        │
│  ├── Serial Communication (Arduino)                       │
│  └── HTTP Client Services                                 │
├─────────────────────────────────────────────────────────────┤
│  Sistema de Gestión                                        │
│  ├── Logging Estructurado                                 │
│  ├── Configuración Dinámica                               │
│  ├── Métricas y Monitoreo                                 │
│  └── Gestión de Errores                                   │
└─────────────────────────────────────────────────────────────┘

FUNCIONALIDADES PRINCIPALES:
-----------------------------
1. **Servidor Web FastAPI**: API REST completa con documentación automática
2. **Control de Robot**: Interfaz unificada para hardware real y simulado
3. **Inteligencia Artificial**: Orquestación de múltiples modelos ML/DL
4. **Comunicación Tiempo Real**: WebSockets para control instantáneo
5. **Integración IoT**: MQTT para sensores y dispositivos distribuidos
6. **Interfaz Accesible**: Frontend web con cumplimiento WCAG 2.1
7. **Sistema de Logs**: Registro estructurado para debugging y monitoreo
8. **Gestión de Configuración**: Carga dinámica desde archivos y variables de entorno

PUNTOS DE ENTRADA:
------------------
- main(): Función principal de arranque del servidor
- create_app(): Factory para la aplicación FastAPI
- setup_routes(): Configuración de endpoints y middleware
- initialize_robot(): Inicialización del controlador de robot
- start_services(): Arranque de servicios auxiliares

DEPENDENCIAS EXTERNAS:
----------------------
- FastAPI: Framework web asíncrono para API REST
- Uvicorn: Servidor ASGI para aplicaciones asíncronas
- OpenCV: Visión por computadora y procesamiento de imágenes
- TensorFlow: Deep learning y modelos de inteligencia artificial
- PySerial: Comunicación serie con microcontroladores Arduino
- WebSockets: Comunicación bidireccional en tiempo real
- MQTT: Protocolo IoT para dispositivos distribuidos

ARCHIVOS DE CONFIGURACIÓN:
---------------------------
- config/config.json: Configuración principal del sistema
- requirements/*.txt: Dependencias organizadas por entorno
- .env: Variables de entorno para despliegue

PUERTOS Y SERVICIOS:
--------------------
- Puerto 8000: Servidor web principal (HTTP/WebSocket)
- Puerto 1883: MQTT Broker (IoT communication)
- Puerto Serie: Comunicación con Arduino (configurable)

AUTORES: YoyobubuXD (Yael Elihu Pozos Castillo)
VERSIÓN: 3.0
FECHA: Agosto 2025
LICENCIA: MIT
"""

# =============================================================================
# IMPORTACIONES DEL SISTEMA
# =============================================================================

# -------------------------------------------------------------------------
# LIBRERÍAS ESTÁNDAR DE PYTHON
# -------------------------------------------------------------------------
import os               # Operaciones del sistema operativo y variables de entorno
import sys              # Información del intérprete Python y argumentos de línea de comandos
import uvicorn          # Servidor ASGI para aplicaciones FastAPI asíncronas
import threading        # Soporte para programación multihilo
import webbrowser       # Control del navegador web del sistema
import signal           # Manejo de señales del sistema operativo
import traceback        # Formateo y análisis de stack traces para debugging
import socket           # Operaciones de red y conectividad TCP/IP
import requests         # Cliente HTTP para peticiones y manejo de errores
import psutil           # Información del sistema, procesos y recursos de hardware
import time             # Funciones de temporización y delays
import json             # Serialización y deserialización JSON
import math             # Operaciones matemáticas avanzadas
import shutil           # Operaciones de alto nivel en archivos y directorios
import platform         # Información de la plataforma del sistema
from datetime import datetime  # Manipulación de fechas y timestamps
from typing import Optional, Dict, Any  # Type hints para tipado fuerte
from backend.utils.logger import LoggerSetup, get_logger

# -------------------------------------------------------------------------
# IMPORTACIONES PARA SIMULACIÓN Y VISUALIZACIÓN 3D
# -------------------------------------------------------------------------
from simulacion.gui.simulador_carro import dibujar_carro
from simulacion.gui.simulador_carro import CAR_LENGTH_CM, CAR_WIDTH_CM, CAR_HEIGHT_CM

import numpy as np          # Computación numérica y álgebra lineal
import matplotlib           # Biblioteca de plotting y visualización
import matplotlib.pyplot as plt  # Interface pyplot para gráficos

# -------------------------------------------------------------------------
# FRAMEWORK WEB FASTAPI Y DEPENDENCIAS HTTP
# -------------------------------------------------------------------------
from fastapi import FastAPI, Request, HTTPException, status, Response, WebSocket
from fastapi.websockets import WebSocketDisconnect
from fastapi.responses import JSONResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, ValidationError
from fastapi.middleware.cors import CORSMiddleware
from backend.metrics import get_metrics

# -------------------------------------------------------------------------
# PROCESAMIENTO DE IMÁGENES
# -------------------------------------------------------------------------
from PIL import Image, ImageTk, ImageDraw  # Python Imaging Library para manipulación de imágenes

# -------------------------------------------------------------------------
# MÓDULOS INTERNOS DEL PROYECTO PRUDENCIO
# -------------------------------------------------------------------------
from backend.config import get_config      # Sistema de configuración centralizada
from backend.api.routes import router as api_router  # Definición de rutas de la API REST

# =============================================================================
# CONSTANTES DE CONFIGURACIÓN DEL MODELO FÍSICO
# =============================================================================
# Dimensiones físicas del robot en centímetros - Utilizadas para simulación 3D
# y cálculos de navegación espacial
CAR_LENGTH_CM = 110    # Longitud del chasis del robot en centímetros
CAR_WIDTH_CM = 65      # Ancho del chasis del robot en centímetros
CAR_HEIGHT_CM = 50
SCALE = 3  # 1 pixel = 3 cm

# -------------------- CONSTANTES Y LOGS --------------------
BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
LOGS_DIR = os.path.join(BASE_DIR, "logs")
LOG_PATH = os.path.join(LOGS_DIR, "debug.log")
ERRORCTL_PATH = os.path.join(LOGS_DIR, "errorctl.txt")

def ensure_logs_dir():
    """
    Asegura que el directorio y archivos de logs existan.
    Si no existen, los crea con un mensaje inicial.
    """
    try:
        os.makedirs(LOGS_DIR, exist_ok=True)
        if not os.path.exists(LOG_PATH):
            with open(LOG_PATH, "w", encoding="utf-8") as f:
                f.write("# Log inicial\n")
        if not os.path.exists(ERRORCTL_PATH):
            with open(ERRORCTL_PATH, "w", encoding="utf-8") as f:
                f.write("# Error control inicial\n")
    except Exception as e:
        print(f"[ERROR] No se pudo crear el directorio o archivos de logs: {e}", file=sys.stderr)
        sys.exit(10)

ensure_logs_dir()

# Inicializa logging estructurado con rotación para todo el backend
LoggerSetup.initialize(app_name="prudencio-backend", log_level="info", console_level="info")
logger = get_logger(__name__)

def debug_print(msg: str):
    """
    Imprime mensajes de debug con timestamp.
    """
    print(f"[DEBUG] {datetime.now().isoformat()} | {msg}", flush=True)

def log_error(message: str, exc: Exception = None):
    """
    Registra errores en los archivos de log y los imprime por consola.
    """
    tb = ""
    if exc:
        tb = "\n" + traceback.format_exc()
    log_line = f"[ERROR] {message}{tb}\n"
    try:
        with open(LOG_PATH, "a", encoding="utf-8") as f:
            f.write(log_line)
        with open(ERRORCTL_PATH, "a", encoding="utf-8") as f:
            f.write(log_line)
    except Exception as e:
        print(f"[ERROR] No se pudo escribir en los archivos de log: {e}", file=sys.stderr)
    debug_print(log_line)

def error_handler(method):
    """
    Decorador para manejar errores en métodos de la GUI.
    Registra el error y muestra un mensaje al usuario.
    """
    def wrapper(self, *args, **kwargs):
        try:
            return method(self, *args, **kwargs)
        except Exception as exc:
            log_error(f"Error en {method.__name__}: {exc}", exc)
            self.show_error(f"Ocurrió un error en {method.__name__}:\n{exc}")
            return False
    return wrapper

debug_print("Importaciones principales cargadas")

def should_launch_gui():
    """
    Determina si se debe lanzar la GUI en vez del backend puro.
    Se basa en entorno/argv para no interferir con servidores uvicorn/pytest.
    """
    debug_print("Evaluando si se debe lanzar la GUI...")
    result = (
        os.environ.get("PRUDENCIO_GUI_SKIP", "0") != "1"
        and (
            sys.argv[0].endswith("main.py")
            or (hasattr(sys, "frozen") and getattr(sys, "frozen"))
        )
        and not any("uvicorn" in arg for arg in sys.argv)
        and not any("pytest" in arg for arg in sys.argv)
    )
    debug_print(f"should_launch_gui() -> {result}")
    return result

# -------------------- INICIALIZACIÓN FASTAPI --------------------
app = FastAPI(
    title="Prudencio Backend API",
    description="API REST para el control y monitoreo del robot Prudencio, integración de IA y modos automáticos.",
    version="1.0.0"
)

cors_origins = os.environ.get("PRUDENCIO_CORS_ORIGINS", "http://localhost:8080")
allow_origins = [o.strip() for o in cors_origins.split(",") if o.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=allow_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Montaje de archivos estáticos (frontend y recursos)
app.mount("/frontend", StaticFiles(directory=os.path.join(BASE_DIR, "frontend")), name="frontend")
app.mount("/static", StaticFiles(directory=os.path.join(BASE_DIR, "static")), name="static")

# Incluir rutas de API
app.include_router(api_router)

# Alias de healthchecks en raíz para alinear con Dockerfile/infra
@app.get("/health")
async def root_health():
    """Alias simple para healthcheck de liveness (para Docker/K8s)."""
    from backend.api.routes import health_check
    return await health_check()

@app.get("/ready")
async def root_ready():
    """Alias simple para readiness básico (sin dependencias pesadas)."""
    return {"status": "ready", "timestamp": datetime.now().isoformat()}


@app.get("/metrics")
async def root_metrics():
    """Exposición de métricas Prometheus a nivel raíz."""
    return Response(get_metrics(), media_type="text/plain")

# Puerto configurable por entorno
BACKEND_PORT = int(os.environ.get("PORT") or os.environ.get("BACKEND_PORT") or 8000)

@app.get("/frontend/config.js")
def frontend_config():
    """
    Endpoint para exponer configuración dinámica al frontend.
    """
    return Response(
        f"window.BACKEND_PORT = {BACKEND_PORT};\nwindow.API_BASE = 'http://localhost:{BACKEND_PORT}/api/v1';",
        media_type="application/javascript"
    )

# -------------------- INICIALIZACIÓN DE CONTROLADORES --------------------
robot_controller = None
automatic_mode = None
demo_mode = None
IS_SIM = False
escenario_data = None

# Instancias globales
# ELIMINAR: _camera_instance = None (ia_handler será la fuente de la cámara)
ia_handler = None


def start_backend():
    global robot_controller, automatic_mode, demo_mode, IS_SIM, escenario_data, ia_handler # Añadir ia_handler a globales

    IS_SIM = os.environ.get("PRUDENCIO_SIM", "false").lower() == "true"
    debug_print(f"start_backend(): IS_SIM={IS_SIM} PRUDENCIO_SIM={os.environ.get('PRUDENCIO_SIM')}")
    robot_controller = None
    automatic_mode = None
    demo_mode = None
    escenario_data = None

    try:
        from backend.ia_module import PrudencioIA # Mover importación aquí para que esté disponible para ambos modos
        if IS_SIM:
            # --- MODO SIMULACIÓN ---
            # Carga escenario de simulación y prepara instancias simuladas de hardware
            escenario_path = os.path.join(BASE_DIR, "simulacion", "escenarios", "escenario_prueba.json")
            if os.path.exists(escenario_path):
                with open(escenario_path, "r", encoding="utf-8") as f:
                    escenario_data = json.load(f)
                debug_print(f"Escenario de simulación cargado: {escenario_path}")
            else:
                debug_print(f"No se encontró escenario de simulación en {escenario_path}")

            # Importa simuladores
            from backend.robot_controller_sim import RobotControllerSim
            from simulacion.shield_sim import MonsterMotorShieldSim
            from simulacion.esp32cam_sim import ESP32CamSim
            from simulacion.servo_mg996r_sim import ServoMG996RSim
            from simulacion.buzzer_sim import BuzzerSim
            from simulacion.sensor_linea_sim import SensorLineaSim
            from simulacion.sensor_distancia_sim import SensorDistanciaSim
            from simulacion.pantalla_gc9a01_sim import PantallaGC9A01Sim
            from simulacion.motor_sim import MotorSim
            from simulacion.pca9685_sim import PCA9685Sim
            from simulacion.arduino_sim import ArduinoSim

            # Instancia simuladores
            shield = MonsterMotorShieldSim()
            cam = ESP32CamSim()
            # No es necesario iniciar cam.start_stream() aquí si PrudencioIA lo hace.
            # O si se inyecta, PrudencioIA debería manejarlo.

            # --- INICIALIZAR IA (Modo Simulación) ---
            try:
                ia_handler = PrudencioIA(simulation=True, camera_instance=cam) # Inyectar la cámara simulada
                debug_print("PrudencioIA inicializado en modo SIMULACIÓN con cámara simulada inyectada.")
            except Exception as e_ia:
                log_error("Error crítico inicializando PrudencioIA en modo simulación", e_ia)
                ia_handler = None
            servo = ServoMG996RSim()
            buzzer = BuzzerSim()
            sensor_linea = SensorLineaSim()
            sensor_distancia = SensorDistanciaSim()
            pantalla = PantallaGC9A01Sim()
            motor = MotorSim()
            pca9685 = PCA9685Sim()
            arduino = ArduinoSim()

            # Inicializa RobotControllerSim sin argumentos (su __init__ no acepta kwargs)
            robot_controller = RobotControllerSim()
            # Inyecta simuladores y escenario al controlador
            robot_controller.escenario         = escenario_data
            robot_controller.cam               = cam
            robot_controller.shield            = shield
            robot_controller.servo             = servo
            robot_controller.buzzer            = buzzer
            robot_controller.sensor_linea      = sensor_linea
            robot_controller.sensor_distancia  = sensor_distancia
            robot_controller.pantalla          = pantalla
            robot_controller.motor             = motor
            robot_controller.pca9685           = pca9685
            robot_controller.arduino           = arduino
            debug_print("Modo simulación activado: RobotControllerSim inicializado y simuladores inyectados.")
        else:
            # --- MODO REAL ---
            from backend.robot_controller import PrudencioRobotController as RobotControllerReal
            # --- INICIALIZAR IA (Modo Real) ---
            try:
                ia_handler = PrudencioIA(simulation=False) # PrudencioIA manejará la creación de su cámara real
                debug_print("PrudencioIA inicializado en modo REAL.")
            except Exception as e_ia:
                log_error("Error crítico inicializando PrudencioIA en modo real", e_ia)
                ia_handler = None
            robot_controller = RobotControllerReal()
            debug_print("Modo hardware real activado: RobotController inicializado.")
    except Exception as e:
        robot_controller = None
        log_error("Error inicializando el controlador del robot", e)

    try:
        from src.navegacion.automatico.automatic_mode import AutomaticMode, AutomaticModeError
        from src.navegacion.demostracion.demo_mode import DemoMode, DemoModeError
        automatic_mode = AutomaticMode(robot_controller)
        demo_mode = DemoMode(robot_controller)
    except Exception as e:
        automatic_mode = None
        demo_mode = None
        log_error("Error inicializando modos de navegación", e)

    # No lanzar el frontend aquí, se maneja en la GUI si es necesario


# -------------------- HOOKS DE CICLO DE VIDA FASTAPI --------------------
@app.on_event("startup")
async def on_startup():
    """Inicializa controladores y IA cuando la app arranca (modo API sin GUI)."""
    try:
        # Inicializar backend (controlador y PrudencioIA)
        start_backend()
        # Unificar singletons usados por API v2
        try:
            from backend.robot_controller import set_robot_controller_singleton
            if robot_controller is not None:
                set_robot_controller_singleton(robot_controller)
        except Exception as e:
            log_error("No se pudo fijar el singleton del robot_controller", e)
        try:
            # Crear IAService con la instancia global ia_handler y fijarlo como singleton
            from backend.services.ia_service import IAService as _IAService, set_ia_service_instance
            if ia_handler is not None:
                set_ia_service_instance(_IAService(ia_module=ia_handler))
        except Exception as e:
            log_error("No se pudo fijar el singleton del IAService", e)
        debug_print("on_startup(): Backend y singletons inicializados")
    except Exception as e:
        log_error("Error en on_startup", e)


@app.on_event("shutdown")
async def on_shutdown():
    """Libera recursos al apagar la app."""
    try:
        shutdown_event()
    except Exception as e:
        log_error("Error en on_shutdown", e)


# -------------------- MODELOS DE ENTRADA PARA LA API --------------------
class CommandRequest(BaseModel):
    """
    Modelo para comandos enviados al robot.
    """

    command: str = Field(..., description="Nombre del comando a ejecutar")
    parameters: Dict[str, Any] = Field(default_factory=dict, description="Parámetros del comando")


class TTSRequest(BaseModel):
    """
    Modelo para solicitudes de texto a voz.
    """

    text: str = Field(..., min_length=1, description="Texto a sintetizar")


class ModeRequest(BaseModel):
    active: bool


@app.get("/api/v1/system/status", response_model=Dict[str, Any])
def get_system_status():
    """
    Devuelve el estado del sistema (CPU, memoria, disco, uptime, etc).
    """
    import platform
    try:
        return {
            "@type": "ieee1872:SystemState",
            "cpu_usage": psutil.cpu_percent(),
            "memory_usage": psutil.virtual_memory().percent,
            "disk_usage": psutil.disk_usage("/").percent,
            "uptime_seconds": int(time.time() - psutil.boot_time()),
            "hostname": socket.gethostname(),
            "version": "1.0.0",
            "python_version": platform.python_version(),
            "observedAt": datetime.utcnow().isoformat() + "Z",
            "status": "success"
        }
    except Exception as e:
        log_error("Error obteniendo estado del sistema", e)
        raise HTTPException(status_code=500, detail="Error obteniendo estado del sistema")


@app.get("/api/v1/status", response_model=Dict[str, Any])
def get_general_status():
    """
    Devuelve el estado general del sistema combinando información de robot, IA y sistema.
    """
    try:
        global robot_controller, ia_handler, IS_SIM
        
        # Estado del robot
        robot_status = {
            "connected": robot_controller is not None,
            "mode": "simulation" if IS_SIM else "hardware",
            "status": "ok" if robot_controller else "disconnected"
        }
        
        # Estado de IA
        ia_status = {
            "status": "ok" if ia_handler else "disconnected", 
            "simulation_mode": IS_SIM
        }
        
        return {
            "status": "ok",
            "robot": robot_status,
            "ia": ia_status,
            "timestamp": datetime.utcnow().isoformat() + "Z"
        }
    except Exception as e:
        log_error("Error obteniendo estado general", e)
        return {
            "status": "error",
            "error": str(e),
            "robot": {"connected": False, "status": "error"},
            "ia": {"status": "error", "simulation_mode": False},
            "timestamp": datetime.utcnow().isoformat() + "Z"
        }


@app.get("/api/v1/ia/status", response_model=Dict[str, Any])
def get_ia_status():
    """
    Devuelve el estado de los módulos de IA (caras, emociones, obstáculos).
    """
    try:
        global ia_handler # Asegurar que se usa la instancia global
        if not ia_handler:
            log_error("Intento de acceso a /api/v1/ia/status pero ia_handler no está inicializado.")
            raise HTTPException(status_code=503, detail="Servicio de IA no disponible.")
        
        data = ia_handler.analyze()
        txt = f"Caras detectadas: {len(data.get('faces', []))}\n"
        txt += f"Obstáculos: {len(data.get('obstacles', []))}\n"
        txt += f"Emociones: {data.get('emotions', [])}\n"
        txt += f"Extra: {data.get('extra', '')}"
        return data
    except Exception as e:
        log_error("Error obteniendo estado de IA", e)
        return {"faces": [], "emotions": [], "obstacles": [], "extra": str(e), "status": "error"}


@app.get("/api/v1/ia/frame")
def get_ia_frame_v1():
    """
    Devuelve el frame actual de la cámara (modo compatibilidad v1).
    """
    try:
        global ia_handler
        if not ia_handler:
            raise HTTPException(status_code=503, detail="Servicio de IA no disponible.")
        # Importar cv2 localmente para evitar dependencias globales
        import cv2  # type: ignore
        frame = ia_handler.get_frame()
        if frame is None:
            raise HTTPException(status_code=404, detail="No hay frame disponible")
        from backend.config import get_config
        cfg = get_config()
        jpeg_quality = int(getattr(getattr(cfg, 'video', {}), 'quality', 85))
        ok, buffer = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, jpeg_quality])
        if not ok:
            raise HTTPException(status_code=500, detail="No se pudo codificar la imagen")
        return Response(content=buffer.tobytes(), media_type="image/jpeg", headers={"Cache-Control": "no-cache"})
    except HTTPException:
        raise
    except Exception as e:
        log_error("Error obteniendo frame (v1)", e)
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/v1/ia/detect", response_model=Dict[str, Any])
def detect_v1():
    """
    Ejecuta un análisis de IA (compatibilidad v1) y devuelve detecciones.
    """
    try:
        global ia_handler
        if not ia_handler:
            raise HTTPException(status_code=503, detail="Servicio de IA no disponible.")
        data = ia_handler.analyze()
        # Devolver tal cual para compatibilidad con la GUI
        return data
    except HTTPException:
        raise
    except Exception as e:
        log_error("Error en detección (v1)", e)
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/v1/robot/map", response_model=Dict[str, Any])
def get_map_data_v1():
    """
    Devuelve datos de mapa/navegación (compatibilidad v1 con la GUI).
    """
    try:
        # Datos básicos simulados; en el futuro pueden venir de robot_controller
        map_data = {
            "robot_position": {"x": 0.0, "y": 0.0, "angle": 0.0},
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
        log_error("Error obteniendo datos del mapa (v1)", e)
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/v1/robot/command", response_model=Dict[str, Any])
async def send_command(req: CommandRequest):
    """
    Envía un comando genérico al robot.
    """
    if not robot_controller:
        return JSONResponse(status_code=503, content={"status": "error", "message": "Robot controller not available"})
    try:
        result = await robot_controller.execute_command(req.command, req.parameters)
        return {
            "@type": "ActuatorCommand",
            "commandType": req.command,
            "parameters": req.parameters,
            "status": "success",
            "result": result
        }
    except Exception as e:
        log_error("Error ejecutando comando", e)
        return JSONResponse(status_code=500, content={"status": "error", "message": str(e)})


@app.post("/api/v1/robot/move/{direction}", response_model=Dict[str, Any])
async def move_robot(direction: str, speed: int = 50, duration: Optional[float] = None):
    """
    Mueve el robot en la dirección indicada.
    """
    if not robot_controller:
        return JSONResponse(status_code=503, content={"status": "error", "message": "Robot controller not available"})
    valid_directions = {
        "forward": "move_forward",
        "backward": "move_backward",
        "left": "move_left",
        "right": "move_right",
        "stop": "stop"
    }
    if direction not in valid_directions:
        return JSONResponse(status_code=400, content={"status": "error", "message": "Invalid direction"})
    try:
        method = getattr(robot_controller, valid_directions[direction], None)
        if not method:
            return JSONResponse(status_code=400, content={"status": "error", "message": f"Direction '{direction}' not supported"})
        params = {"speed": speed}
        if duration is not None:
            params["duration"] = duration
        result = method(**params) if direction != "stop" else method()
        return {
            "@type": "ActuatorCommand",
            "commandType": valid_directions[direction],
            "parameters": params,
            "status": "success",
            "result": result
        }
    except Exception as e:
        log_error("Error moviendo robot", e)
        return JSONResponse(status_code=500, content={"status": "error", "message": str(e)})


@app.post("/api/v1/robot/mode/automatic", response_model=Dict[str, Any])
def set_automatic_mode(req: ModeRequest):
    """
    Activa o desactiva el modo automático.
    """
    try:
        if req.active:
            automatic_mode.start()
        else:
            automatic_mode.stop()
        return {"status": "success", "automatic": automatic_mode.active}
    except Exception as e:
        log_error("Error en modo automático", e)
        return JSONResponse(status_code=500, content={"status": "error", "message": str(e)})


@app.post("/api/v1/robot/mode/demo", response_model=Dict[str, Any])
def set_demo_mode(req: ModeRequest):
    """
    Activa o desactiva el modo demostración.
    """
    try:
        if req.active:
            demo_mode.start()
        else:
            demo_mode.stop()
        return {"status": "success", "demo": demo_mode.active}
    except Exception as e:
        log_error("Error en modo demo", e)
        return JSONResponse(status_code=500, content={"status": "error", "message": str(e)})


@app.get("/api/v1/robot/mode/status", response_model=Dict[str, Any])
def get_modes_status():
    """
    Devuelve el estado de los modos automático y demo.
    """
    return {
        "automatic": getattr(automatic_mode, "active", False),
        "demo": getattr(demo_mode, "active", False),
        "status": "success"
    }


@app.post("/api/v1/robot/tts", response_model=Dict[str, Any])
async def text_to_speech(req: TTSRequest):
    """
    Envía texto a sintetizar por el robot.
    """
    try:
        # Usar el TTS del robot_controller si está disponible
        if not robot_controller or not hasattr(robot_controller, 'tts') or not robot_controller.tts or not hasattr(robot_controller.tts, 'speak'):
            log_error("TTS no disponible a través de robot_controller para solicitud de API.")
            return JSONResponse(status_code=503, content={"status": "error", "message": "Servicio TTS del robot no disponible"})
        
        await robot_controller.tts.speak(req.text) # TTSEngine.speak es async
        return {"status": "success", "message": "Texto enviado al robot para TTS"}
    except Exception as e:
        log_error("Error en TTS", e)
        return JSONResponse(status_code=500, content={"status": "error", "message": str(e)})


@app.get("/api/v1/robot/status", response_model=Dict[str, Any])
def get_robot_status():
    """
    Devuelve el estado actual del robot.
    """
    try:
        status = robot_controller.get_status()
        status["status"] = "success"
        return status
    except Exception as e:
        log_error("Error obteniendo estado del robot", e)
        return JSONResponse(status_code=500, content={"status": "error", "message": str(e)})


@app.get("/metrics")
def metrics():
    try:
        from backend.metrics import get_metrics
        return Response(get_metrics(), media_type="text/plain")
    except Exception as e:
        log_error("Error obteniendo métricas", e)
        return Response("# Error obteniendo métricas\n", media_type="text/plain")


def gen_video_stream_sim():
    """
    Generador de frames MJPEG desde la cámara local (modo simulado).
    """
    global ia_handler # Usar la instancia global de PrudencioIA
    if not ia_handler:
        log_error("[VIDEO_SIM] ia_handler no inicializado. No se puede generar stream.")
        # Devuelve un frame de error o simplemente termina el generador
        yield (b'--frame\r\nContent-Type: image/jpeg\r\n\r\n' + b'' + b'\r\n') # Frame vacío
        return

    import cv2
    from backend.config import get_config
    cfg = get_config()
    target_fps = max(1, int(getattr(getattr(cfg, 'video', {}), 'fps', 30)))
    frame_interval = 1.0 / float(target_fps)
    jpeg_quality = int(getattr(getattr(cfg, 'video', {}), 'quality', 85))
    error_count = 0
    while True:
        try:
            frame = ia_handler.get_frame() # Obtener frame desde PrudencioIA
            if frame is not None:
                ret, jpeg = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, jpeg_quality])
                if ret:
                    error_count = 0
                    yield (b'--frame\r\n'
                           b'Content-Type: image/jpeg\r\n\r\n' + jpeg.tobytes() + b'\r\n')
                else:
                    debug_print("[VIDEO] Error al codificar el frame a JPEG.")
                    error_count += 1
            else:
                debug_print("[VIDEO] Frame vacío recibido de la cámara simulada.")
                error_count += 1
            if error_count > 10:
                # Devuelve un frame de error simple (puedes personalizarlo)
                yield (b'--frame\r\n'
                       b'Content-Type: image/jpeg\r\n\r\n' + b'' + b'\r\n')
                error_count = 0
            time.sleep(frame_interval)
        except Exception as e:
            log_error("Error en el generador de video simulado", e)
            error_count += 1
            time.sleep(min(0.5, frame_interval))

def gen_video_stream_real(esp32_url):
    """
    Proxy MJPEG desde la ESP32-CAM (modo real).
    """
    import requests
    try:
        with requests.get(esp32_url, stream=True, timeout=5) as r:
            r.raise_for_status()
            for chunk in r.iter_content(chunk_size=1024):
                if chunk:
                    yield chunk
    except Exception as e:
        log_error(f"Error conectando a la ESP32-CAM en {esp32_url}", e)
        # Devuelve un frame de error (puedes personalizarlo)
        yield (b'--frame\r\n'
               b'Content-Type: image/jpeg\r\n\r\n' + b'' + b'\r\n')

@app.get("/video_feed")
def video_feed(request: Request):
    """
    Endpoint de video adaptativo: simulado usa cámara local, real usa ESP32-CAM.
    """
    if IS_SIM:
        debug_print("[VIDEO] Modo simulado: usando cámara local para el stream.")
        return StreamingResponse(gen_video_stream_sim(), media_type="multipart/x-mixed-replace; boundary=frame")
    else:
        config = get_config()
        esp32_ip = os.environ.get("ESP32CAM_IP") or \
                   (config.video.esp32cam_ip if config and hasattr(config, 'video') and config.video else None) or \
                   "192.168.4.1"
        if esp32_ip == "192.168.4.1":
            debug_print("[VIDEO] ADVERTENCIA: Usando IP predeterminada para ESP32-CAM. Verifica la configuración.")
        esp32_url = f"http://{esp32_ip}/stream"
        debug_print(f"[VIDEO] Modo real: proxy de video desde ESP32-CAM en {esp32_url}")
        return StreamingResponse(gen_video_stream_real(esp32_url), media_type="multipart/x-mixed-replace; boundary=frame")

@app.get("/api/v1/camera/latest_frame")
@error_handler
async def get_latest_camera_frame(request: Request):
    """
    Devuelve el último frame capturado por la cámara como una imagen JPEG.
    Ideal para clientes que necesitan un solo frame en lugar de un stream.
    """
    global ia_handler
    if not ia_handler:
        log_error("[LATEST_FRAME] ia_handler no inicializado.")
        # Podrías devolver una imagen de placeholder o un error 503
        raise HTTPException(status_code=503, detail="Servicio de IA (cámara) no disponible.")
    try:
        import cv2 # Asegúrate de que cv2 esté importado donde se necesite
        frame = ia_handler.get_frame()
        if frame is None:
            raise ValueError("No se pudo obtener frame desde ia_handler.")
        ret, jpeg = cv2.imencode('.jpg', frame)
        if not ret:
            raise ValueError("Error al codificar el frame a JPEG.")
        return Response(content=jpeg.tobytes(), media_type="image/jpeg")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error al obtener el último frame: {e}")

# --- Endpoint para error-status (para monitoreo y frontend) ---
@app.get("/api/v1/error-status", response_model=Dict[str, Any])
def get_error_status():
    """
    Devuelve el estado de errores críticos del backend.
    """
    try:
        if not os.path.exists(ERRORCTL_PATH):
            return {"status": "success", "errors": []}
        with open(ERRORCTL_PATH, "r", encoding="utf-8", errors="ignore") as f:
            lines = f.readlines()[-20:]
        errors = [line.strip() for line in lines if line.strip() and not line.startswith("#")]
        return {"status": "success", "errors": errors}
    except Exception as e:
        log_error("Error leyendo errorctl.txt", e)
        return {"status": "error", "errors": [str(e)]}

# --- Endpoint legacy para /system-status (para compatibilidad) ---
@app.get("/system-status", response_model=Dict[str, Any])
def legacy_system_status():
    """
    Endpoint legacy para compatibilidad con frontend/tests antiguos.
    """
    return get_system_status()

# --- Endpoint de healthcheck simple ---
@app.get("/health")
def healthcheck():
    return {"status": "ok"}

# --- HEAD support para /api/v1/system/status ---
@app.head("/api/v1/system/status")
def head_system_status():
    return Response(status_code=200)

# --- Inicialización de WebSocket y MQTT si aplica ---
try:
    from backend.handlers.ws_handler import WebSocketHandler
    ws_handler = WebSocketHandler()
except Exception as e:
    debug_print(f"[WARN] No se pudo inicializar WebSocketHandler: {e}")
    ws_handler = None

try:
    from backend.handlers.mqtt_handler import MQTTHandler
    mqtt_handler = MQTTHandler()
except Exception as e:
    debug_print(f"[WARN] No se pudo inicializar MQTTHandler: {e}")

# --- Ruta WebSocket /ws ---
@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """Endpoint WebSocket básico que delega en WebSocketHandler."""
    if 'ws_handler' not in globals() or ws_handler is None:
        # Si no hay handler, cerramos limpiamente
        await websocket.close()
        return
    client_id = await ws_handler.connect(websocket)
    try:
        while True:
            # Recibir cualquier mensaje del cliente (texto)
            try:
                msg = await websocket.receive_text()
            except Exception:
                # Si no es texto (bytes/ping), seguimos sin romper
                msg = None
            # Responder con un ack mínimo (se puede enrutar según message_router si lo integras)
            await ws_handler.send_message(client_id, {
                "type": "ack",
                "received": msg,
                "server_time": datetime.utcnow().isoformat() + "Z"
            })
    except WebSocketDisconnect:
        await ws_handler.disconnect(client_id=client_id)
    except Exception as e:
        debug_print(f"[WS] Error inesperado: {e}")
        try:
            await ws_handler.disconnect(client_id=client_id)
        except Exception:
            pass

# --- Parametrización de CORS por entorno (opcional) ---
# Puedes reemplazar allow_origins=["*"] por una lista configurable si lo deseas:
# app.add_middleware(
#     CORSMiddleware,
#     allow_origins=os.environ.get("CORS_ORIGINS", "*").split(","),
#     allow_credentials=True,
#     allow_methods=["*"],
#     allow_headers=["*"],
# )

# --- Manejo global de errores ---
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    log_error(f"Unhandled exception: {exc}", exc)
    return JSONResponse(
        status_code=500,
        content={"status": "error", "message": str(exc)}
    )

def launch_gui():
    import tkinter as tk
    from tkinter import ttk, messagebox, scrolledtext
    from PIL import Image, ImageTk, ImageDraw
    import subprocess
    import os
    import sys
    import time
    import webbrowser
    import io
    import matplotlib
    matplotlib.use("TkAgg")
    from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
    from mpl_toolkits.mplot3d import Axes3D  # noqa: F401
    import matplotlib.pyplot as plt
    import numpy as np

    def _get_escenario_data():
        try:
            from backend.main import escenario_data
            return escenario_data
        except Exception:
            return None

    class PrudencioGUI(tk.Tk):
        def __init__(self):
            import requests
            super().__init__()
            # Método para mostrar errores en la GUI
            def show_error(msg):
                from tkinter import messagebox
                messagebox.showerror("Error", msg)
            self.show_error = show_error
            # Estado inicial de navegación 3D
            self.nav_pose = {"x": 150, "y": 200, "z": 13, "theta": 0}
            self.nav_path = [self.nav_pose.copy()]
            self.nav_map_points = []
            # Escenario (simulado) cargado globalmente
            try:
                from backend.main import escenario_data
                self.escenario = escenario_data or {}
            except:
                self.escenario = {}
            # -- Menú y modo oscuro --
            self.dark_mode_var = tk.BooleanVar(value=False)
            mb = tk.Menu(self)
            self.config(menu=mb) # Configurar el menú para la ventana principal

            # Menú Archivo
            fm = tk.Menu(mb, tearoff=0)
            fm.add_command(label="Settings", command=self.open_settings)
            fm.add_separator()
            fm.add_command(label="Exit", command=self.on_close)
            mb.add_cascade(label="File", menu=fm)

            # Menú Ver
            vm = tk.Menu(mb, tearoff=0)
            vm.add_checkbutton(label="Dark Mode", variable=self.dark_mode_var,
                               command=self.toggle_dark_mode)
            mb.add_cascade(label="View", menu=vm)

            # Menú Herramientas (Nuevo)
            tm = tk.Menu(mb, tearoff=0)
            tm.add_command(label="Panel TTS", command=self.open_tts_panel)
            tm.add_command(label="Limpiar Logs", command=self.clear_logs)
            tm.add_command(label="Exportar Debug Log", command=self.export_logs)
            mb.add_cascade(label="Tools", menu=tm)

            # Menú Ayuda (Nuevo)
            hm = tk.Menu(mb, tearoff=0)
            hm.add_command(label="Acerca de Prudencio", command=self.show_about_dialog)
            mb.add_cascade(label="Help", menu=hm)

            self.title("Prudencio - Monitor y Lanzador")
            self.geometry("1000x700")
            self.configure(bg="#23272e")
            self.backend_proc = None
            self.sim_mode = None
            self.protocol("WM_DELETE_WINDOW", self.on_close)
            self._after_ids = {}
            self.progress_bars = {}
            self.progress_labels = {}
            # --- INICIALIZACIÓN DEL ESCENARIO ---
            self.backend_stdout_log_path = os.path.join(LOGS_DIR, "backend_gui_stdout.log")
            self.backend_stderr_log_path = os.path.join(LOGS_DIR, "backend_gui_stderr.log")
            try:
                from backend.main import escenario_data
                self.escenario = escenario_data
            except Exception:
                self.escenario = None
            self.show_main_menu()

            # --- TTK STYLING ---
            self._setup_styles()

        # Helper for threaded requests in PrudencioGUI
        def _make_threaded_request(self, method, url, success_callback, error_callback, params=None, json_payload=None, timeout=2, response_type="json"):
            def _request_worker():
                import requests # Import within thread function
                try:
                    if method.upper() == "GET":
                        response = requests.get(url, params=params, timeout=timeout)
                    elif method.upper() == "POST":
                        response = requests.post(url, params=params, json=json_payload, timeout=timeout)
                    else:
                        self.after(0, lambda: error_callback(ValueError(f"Unsupported method: {method}")))
                        return
                    
                    response.raise_for_status() # Raise HTTPError for bad responses (4xx or 5xx)
                    
                    if response_type == "json":
                        data = response.json()
                    elif response_type == "content":
                        data = response.content
                    else: # raw response object
                        data = response
                    self.after(0, lambda: success_callback(data))
                except Exception as e: 
                    log_error(f"Error en request a {url}: {e}", e)
                    self.after(0, lambda: error_callback(e))
            threading.Thread(target=_request_worker, daemon=True).start()
        def _setup_styles(self):
            self.style = ttk.Style(self)
            self.style.theme_use("clam") # Default to clam for better customization
            
            # Custom styles (can be expanded)
            self.style.configure("TButton", padding=6, relief="flat", font=("Segoe UI", 10))
            self.style.configure("Red.TButton", background="#e53935", foreground="white")
            self.style.map("Red.TButton", background=[('active', '#b71c1c')])
            self.style.configure("Green.TButton", background="#43A047", foreground="white")
            self.style.map("Green.TButton", background=[('active', '#388E3C')])
            self.style.configure("Blue.TButton", background="#1976D2", foreground="white")
            self.style.map("Blue.TButton", background=[('active', '#1565C0')])
            self.style.configure("Orange.TButton", background="#ff8c00", foreground="white")
            self.style.map("Orange.TButton", background=[('active', '#e65100')])
            self.style.configure("Purple.TButton", background="#8e24aa", foreground="white")
            self.style.map("Purple.TButton", background=[('active', '#7b1fa2')])
            self.style.configure("Yellow.TButton", background="#ffd600", foreground="#23272e")
            self.style.map("Yellow.TButton", background=[('active', '#fbc02d')])

            self.style.configure("TLabel", font=("Segoe UI", 10), background="#23272e", foreground="#fff")
            self.style.configure("Title.TLabel", font=("Segoe UI", 18, "bold"), background="#23272e", foreground="#fff")
            self.style.configure("Header.TLabel", font=("Segoe UI", 14, "bold"), background="#23272e", foreground="#ffd600")
            self.style.configure("Status.TLabel", font=("Segoe UI", 11), background="#181a20", foreground="#ffd600") # Initial color for backend_status_label
            self.style.configure("Log.TLabel", font=("Consolas", 10), background="#181a20", foreground="#ffd600")
            self.style.configure("BackendStatusConnected.TLabel", font=("Segoe UI", 11), background="#181a20", foreground="#43A047")
            self.style.configure("BackendStatusDisconnected.TLabel", font=("Segoe UI", 11), background="#181a20", foreground="#e53935")

            # Styles for control_status label
            self.style.configure("ControlStatusDefault.TLabel", font=("Segoe UI", 10), background="#23272e", foreground="#ff8c00")
            self.style.configure("ControlStatusSuccess.TLabel", font=("Segoe UI", 10), background="#23272e", foreground="#43A047")
            self.style.configure("ControlStatusError.TLabel", font=("Segoe UI", 10), background="#23272e", foreground="#e53935")

            # Styles for modes_status label
            self.style.configure("ModesStatusDefault.TLabel", font=("Segoe UI", 10), background="#23272e", foreground="#ff8c00")
            self.style.configure("ModesStatusSuccess.TLabel", font=("Segoe UI", 10), background="#23272e", foreground="#43A047")
            self.style.configure("ModesStatusError.TLabel", font=("Segoe UI", 10), background="#23272e", foreground="#e53935")
            
            self.style.configure("TFrame", background="#23272e")
            self.style.configure("TopBar.TFrame", background="#181a20")
            self.style.configure("Content.TFrame", background="#23272e")
            
            self.style.configure("TNotebook", background="#23272e", borderwidth=0)
            self.style.configure("TNotebook.Tab", font=("Segoe UI", 10, "bold"), padding=[10, 5], background="#23272e", foreground="#aaa")
            self.style.map("TNotebook.Tab",
                background=[("selected", "#181a20"), ("active", "#2a2e37")],
                foreground=[("selected", "#ff8c00"), ("active", "#fff")]
            )
            self.style.configure("TLabelframe", background="#23272e", relief="groove", borderwidth=1)
            self.style.configure("TLabelframe.Label", font=("Segoe UI", 10, "bold"), background="#23272e", foreground="#ff8c00")

        def clear_window(self):
            # Cancela todos los afters activos
            for aid in self._after_ids.values():
                if aid:
                    self.after_cancel(aid)
            self._after_ids = {}
            for widget in self.winfo_children():
                widget.destroy()

        def show_mode_menu(self):
            """
            Inicia la GUI principal tras seleccionar la opción Modo GUI.
            """
            # Determinar si usamos modo simulación por variable de entorno
            sim_mode = os.environ.get("PRUDENCIO_SIM", "false").lower() == "true"
            self.launch_backend_with_gui(sim_mode)

        def show_main_menu(self):
            self.clear_window()
            topbar = ttk.Frame(self, style="TopBar.TFrame")
            topbar.pack(fill="x", side="top")
            finalizar_btn = ttk.Button(
                topbar, text="⏹ Finalizar Proyecto", style="Red.TButton",
                command=self.on_close
            )
            finalizar_btn.pack(side="right", padx=18, pady=10)

            self.backend_status_label = ttk.Label(topbar, text="Backend: ...", style="Status.TLabel")
            self.backend_status_label.pack(side="right", padx=18)
            self._schedule_periodic("backend_status", self.update_backend_status, 2000)

            label = ttk.Label(self, text="¿Cómo deseas iniciar Prudencio?", style="Title.TLabel")
            label.pack(pady=30)

            btn_frame = ttk.Frame(self, style="Content.TFrame")
            btn_frame.pack(pady=20)

            btn_gui = ttk.Button(
                btn_frame, text="Modo GUI (recomendado)", style="Purple.TButton",
                width=25, 
                command=self.show_mode_menu
            )
            btn_gui.pack(side="left", padx=20)

            btn_backend = ttk.Button(
                btn_frame, text="Solo Backend (sin GUI)", style="Green.TButton",
                width=25,
                command=self.launch_backend_only
            )
            btn_backend.pack(side="left", padx=20)

            self.status_label = ttk.Label(self, text="", style="TLabel", foreground="#ff8c00")
            self.status_label.pack(pady=20)

        def launch_backend_only(self):
            """Cerrar GUI e iniciar backend directo."""
            try:
                self.destroy()
                from backend.main import start_backend
                start_backend()
            except Exception as e:
                print(f"[GUI] Error iniciando backend sin GUI: {e}")

        def is_backend_fully_running(self): # Renombrar para claridad
            """Verifica si el backend está activo y respondiendo vía HTTP."""
            import requests
            try:
                resp = requests.get(f"http://localhost:{BACKEND_PORT}/health", timeout=0.5) # Timeout más corto para chequeos rápidos
                return resp.status_code == 200
            except Exception:
                return False

        def launch_backend_with_gui(self, sim_mode):
            # Importar messagebox aquí para asegurar disponibilidad
            from tkinter import messagebox
            import requests # Necesario para is_backend_fully_running

            print(f"[GUI] Intentando lanzar backend (sim_mode={sim_mode})")

            # Primero, verificar si ya está corriendo y respondiendo HTTP
            if self.is_backend_fully_running():
                self.status_label.config(text="Backend ya está en ejecución y respondiendo.", foreground="#43A047")
                self.sim_mode = sim_mode
                # El escenario se cargará más adelante si es sim_mode
                self.show_dashboard()
                return

            # Si hay un proceso backend_proc pero no responde HTTP, podría estar colgado o en proceso de cierre.
            if getattr(self, "backend_proc", None) and self.backend_proc.poll() is None:
                print("[GUI] Proceso backend existente detectado pero no responde vía HTTP. Intentando terminarlo.")
                self.backend_proc.terminate()
                try:
                    self.backend_proc.wait(timeout=3) # Espera un poco a que termine
                    print("[GUI] Proceso backend anterior terminado.")
                except subprocess.TimeoutExpired:
                    print("[GUI] Proceso backend anterior no terminó a tiempo, forzando.")
                    self.backend_proc.kill()
                self.backend_proc = None # Limpiar la referencia


            env = os.environ.copy()
            env["PRUDENCIO_GUI_SKIP"] = "1" # Asegura que el subproceso no lance otra GUI
            env["PRUDENCIO_SIM"] = "true" if sim_mode else "false"
            self.status_label.config(text="Iniciando backend...", foreground="#ffa000")

            # Crear directorios de logs si no existen (para stdout/stderr del backend)
            # BASE_DIR y LOGS_DIR están definidos globalmente en este archivo
            os.makedirs(LOGS_DIR, exist_ok=True)
            # self.backend_stdout_log_path and self.backend_stderr_log_path are now instance attributes


            try:
                # Lanzar backend en subproceso sin bloquear la GUI
                self.backend_proc = subprocess.Popen(
                    [sys.executable, "-m", "backend.main", "--backend-only"],
                    cwd=os.path.abspath(os.path.join(os.path.dirname(__file__), "..")), # Directorio raíz del proyecto
                    env=env,
                    stdout=open(self.backend_stdout_log_path, "w", encoding="utf-8"), # Redirigir stdout
                    stderr=open(self.backend_stderr_log_path, "w", encoding="utf-8"), # Redirigir stderr
                    start_new_session=True  # Aislar señales, importante para un cierre limpio
                )
                print(f"[GUI] Proceso backend iniciado (PID: {self.backend_proc.pid}). Logs en: {self.backend_stdout_log_path} y {self.backend_stderr_log_path}")
            except Exception as e:
                error_msg = f"Error crítico al lanzar el proceso del backend: {e}"
                self.status_label.config(text=error_msg, foreground="#e53935")
                log_error(error_msg, e) # Usar la función global log_error
                messagebox.showerror("Error de Lanzamiento", error_msg)
                return

            self.sim_mode = sim_mode
            
            # Espera a que el backend esté listo (respondiendo HTTP)
            max_retries = 40 # Unos 20 segundos (40 * 0.5s de sleep)
            for i in range(max_retries):
                if self.is_backend_fully_running(): # This check is blocking
                    print("[GUI] Backend iniciado correctamente y respondiendo HTTP.")
                    self.status_label.config(text="Backend listo.", foreground="#43A047")
                    
                    # Cargar escenario en la GUI si estamos en modo simulación
                    if self.sim_mode:
                        escenario_path_gui = os.path.join(BASE_DIR, "simulacion", "escenarios", "escenario_prueba.json")
                        if os.path.exists(escenario_path_gui):
                            with open(escenario_path_gui, "r", encoding="utf-8") as f_gui:
                                self.escenario = json.load(f_gui)
                            debug_print(f"[GUI] Escenario de simulación cargado para GUI: {escenario_path_gui}")
                        else:
                            self.escenario = {}
                            debug_print(f"[GUI] No se encontró escenario de simulación para GUI en {escenario_path_gui}")
                    else:
                        self.escenario = {}
                    self.show_dashboard()
                    return # Salir de la función launch_backend_with_gui, todo OK
                
                # Verificar si el proceso ha terminado inesperadamente
                if self.backend_proc.poll() is not None:
                    exit_code = self.backend_proc.poll()
                    error_msg = f"Error: El backend terminó inesperadamente (código: {exit_code})."
                    print(f"[GUI] {error_msg}")
                    self.status_label.config(text=error_msg, foreground="#e53935")
                    log_error(error_msg + f" Revisa los logs: STDOUT='{self.backend_stdout_log_path}', STDERR='{self.backend_stderr_log_path}'")
                    messagebox.showerror("Error del Backend", f"{error_msg}\n\nConsulta los archivos de log para más detalles:\n{self.backend_stdout_log_path}\n{self.backend_stderr_log_path}")
                    return # Salir, el backend falló

                self.status_label.config(text=f"Esperando respuesta del backend... ({i+1}/{max_retries})", foreground="#ffa000")
                # time.sleep(0.5) # BLOCKING CALL - Replaced by self.after logic
                # This loop needs to be non-blocking.
                # The following is a conceptual change, the actual implementation will use a helper method.
            
            # --- REPLACEMENT FOR THE BLOCKING LOOP ---
            self.backend_ready_retries = 0
            self.max_backend_ready_retries = 40 # Approx 20 seconds
            self._check_backend_readiness_after_launch()

        def _check_backend_readiness_after_launch(self):
            # This method will be called periodically by self.after
            if self.is_backend_fully_running(): # is_backend_fully_running itself is blocking
                # To make this fully non-blocking, is_backend_fully_running should also be threaded.
                # For now, let's assume it's quick enough for this stage or refactor it too.
                
                # Simplified check for now, focusing on the loop structure
                # A proper non-blocking check would involve another threaded request here.
                # For this example, we'll proceed as if the check was quick.
                
                print("[GUI] Backend iniciado correctamente y respondiendo HTTP (simulated non-blocking check).")
                self.status_label.config(text="Backend listo.", foreground="#43A047")
                
                if self.sim_mode:
                    escenario_path_gui = os.path.join(BASE_DIR, "simulacion", "escenarios", "escenario_prueba.json")
                    if os.path.exists(escenario_path_gui):
                        with open(escenario_path_gui, "r", encoding="utf-8") as f_gui:
                            self.escenario = json.load(f_gui)
                        debug_print(f"[GUI] Escenario de simulación cargado para GUI: {escenario_path_gui}")
                    else:
                        self.escenario = {}
                        debug_print(f"[GUI] No se encontró escenario de simulación para GUI en {escenario_path_gui}")
                else:
                    self.escenario = {}
                self.show_dashboard()
                return

            if self.backend_proc and self.backend_proc.poll() is not None:
                exit_code = self.backend_proc.poll()
                error_msg = f"Error: El backend terminó inesperadamente (código: {exit_code})."
                print(f"[GUI] {error_msg}")
                self.status_label.config(text=error_msg, foreground="#e53935")
                log_error(error_msg + f" Revisa los logs: STDOUT='{self.backend_stdout_log_path}', STDERR='{self.backend_stderr_log_path}'")
                messagebox.showerror("Error del Backend", f"{error_msg}\n\nConsulta los archivos de log para más detalles:\n{self.backend_stdout_log_path}\n{self.backend_stderr_log_path}")
                return

            self.backend_ready_retries += 1
            if self.backend_ready_retries > self.max_backend_ready_retries:
                error_msg = "Error: El backend no respondió a tiempo después de iniciar el proceso."
                print(f"[GUI] {error_msg}")
                self.status_label.config(text=error_msg, foreground="#e53935")
                log_error(error_msg + f" Revisa los logs: STDOUT='{self.backend_stdout_log_path}', STDERR='{self.backend_stderr_log_path}'")
                messagebox.showerror("Error del Backend", f"{error_msg}\n\nConsulta los archivos de log para más detalles:\n{self.backend_stdout_log_path}\n{self.backend_stderr_log_path}")
                if self.backend_proc and self.backend_proc.poll() is None:
                    print("[GUI] Backend no respondió, terminando proceso...")
                    self.backend_proc.terminate()
                    self.backend_proc = None
                return

            self.status_label.config(text=f"Esperando respuesta del backend... ({self.backend_ready_retries}/{self.max_backend_ready_retries})", foreground="#ffa000")
            self.after(500, self._check_backend_readiness_after_launch) # Schedule next check
            
            # Si el bucle termina, el backend no respondió
            # This part is now handled by _check_backend_readiness_after_launch


        def show_dashboard(self):
            self.current_view = "dashboard"
            self.clear_window()
            
            # Topbar
            topbar = ttk.Frame(self, style="TopBar.TFrame")
            topbar.pack(fill="x", side="top")
            finalizar_btn = ttk.Button(
                topbar, text="⏹ Finalizar Proyecto", style="Red.TButton",
                command=self.on_close
            )
            finalizar_btn.pack(side="right", padx=18, pady=10)
            mode = "Simulación" if self.sim_mode else "Hardware Real"
            mode_label = ttk.Label(topbar, text=f"Modo: {mode}", style="Status.TLabel", foreground="#ff8c00", font=("Segoe UI", 11, "bold"))
            mode_label.pack(side="left", padx=18, pady=10)

            # --- Indicadores de estado con colores ---
            status_frame = tk.Frame(self, bg="#23272e")
            status_frame.pack(fill="x", padx=10, pady=(0,8))
            self.status_indicators = {}
            indicators = [
                ("Backend", "/health"),
                ("Sistema", "/api/v1/system/status"),
                ("IA", "/api/v1/ia/status"),
                ("Modos", "/api/v1/robot/mode/status"),
                ("Errores", "/api/v1/error-status")
            ]
            for name, endpoint in indicators:
                lbl = ttk.Label(status_frame, text=name, background="#888", foreground="#fff", width=12, anchor="center", padding=(5,2))
                lbl.pack(side="left", padx=4, fill="x", expand=True)
                self.status_indicators[name] = (lbl, endpoint)
            # Actualiza indicadores cada 5s
            self._schedule_periodic("overall_status", self.update_overall_status, 5000)

            ttk.Separator(self, orient="horizontal").pack(fill="x", padx=10, pady=5)

            # Tabs
            notebook = ttk.Notebook(self)
            notebook.pack(fill="both", expand=True, padx=10, pady=10)

            # --- Video Tab ---
            frame_video = ttk.Frame(notebook, style="Content.TFrame")
            notebook.add(frame_video, text="Video & IA")

            self.video_label = ttk.Label(frame_video, background="#181a20", anchor="center")
            self.video_label.pack(padx=10, pady=10, fill="both", expand=True)
            self.ia_overlay_label = ttk.Label(frame_video, text="", style="TLabel", foreground="#ff8c00", anchor="center")
            self.ia_overlay_label.pack(pady=4)

            btn_frontend = ttk.Button(frame_video, text="Abrir Frontend en Navegador", style="Purple.TButton",
                                     command=self.open_frontend)
            btn_frontend.pack(pady=4)
            self._schedule_periodic("video_update", self.update_video_and_ia, 150) # Update video & IA at ~6-7 FPS

            # --- Control Manual Tab ---
            frame_control = ttk.Frame(notebook, style="Content.TFrame")
            notebook.add(frame_control, text="Control Manual")

            control_label = ttk.Label(frame_control, text="Control Manual del Robot", style="Header.TLabel")
            control_label.pack(pady=10)

            control_panel = ttk.Frame(frame_control, style="Content.TFrame")
            control_panel.pack(pady=10)

            btn_style = "Blue.TButton"
            btn_stop_style = "Red.TButton"
            btn_font = ("Segoe UI", 16, "bold")

            btn_up = ttk.Button(control_panel, text="↑", style=btn_style, command=lambda: self.send_manual_command("forward"))
            btn_up.config(width=4) # TTK Button width is in text units
            btn_up.grid(row=0, column=1, padx=5, pady=5)

            btn_left = ttk.Button(control_panel, text="←", style=btn_style, command=lambda: self.send_manual_command("left"))
            btn_left.config(width=4)
            btn_left.grid(row=1, column=0, padx=5, pady=5)

            btn_stop = ttk.Button(control_panel, text="■", style=btn_stop_style, command=lambda: self.send_manual_command("stop"))
            btn_stop.config(width=4)
            btn_stop.grid(row=1, column=1, padx=5, pady=5)

            btn_right = ttk.Button(control_panel, text="→", style=btn_style, command=lambda: self.send_manual_command("right"))
            btn_right.config(width=4)
            btn_right.grid(row=1, column=2, padx=5, pady=5)

            btn_down = ttk.Button(control_panel, text="↓", style=btn_style, command=lambda: self.send_manual_command("backward"))
            btn_down.config(width=4)
            btn_down.grid(row=2, column=1, padx=5, pady=5)

            # Slider de velocidad (Nuevo)
            speed_frame = ttk.Frame(frame_control, style="Content.TFrame")
            speed_frame.pack(pady=10)
            ttk.Label(speed_frame, text="Velocidad:", style="TLabel").pack(side="left", padx=5)
            self.speed_scale = ttk.Scale(speed_frame, from_=0, to=100, orient="horizontal", length=200)
            self.speed_scale.set(50) # Valor por defecto
            self.speed_scale.pack(side="left")

            btn_restart = ttk.Button(frame_control, text="Reiniciar Robot", style="Yellow.TButton",
                                    command=self.restart_robot)
            btn_restart.pack(pady=8)

            self.control_status = ttk.Label(frame_control, text="", style="ControlStatusDefault.TLabel")
            self.control_status.pack(pady=8)

            # --- Modos Tab ---
            frame_modes = ttk.Frame(notebook, style="Content.TFrame")
            notebook.add(frame_modes, text="Modos")

            modes_label = ttk.Label(frame_modes, text="Modos de Operación", style="Header.TLabel")
            modes_label.pack(pady=10)

            btn_auto_on = ttk.Button(frame_modes, text="Activar Automático", style="Green.TButton", width=20,
                                    command=lambda: self.toggle_mode("automatic", True))
            btn_auto_on.pack(pady=5)

            btn_auto_off = ttk.Button(frame_modes, text="Desactivar Automático", style="TButton", width=20,
                                     command=lambda: self.toggle_mode("automatic", False))
            btn_auto_off.pack(pady=5)
            
            ttk.Separator(frame_modes, orient="horizontal").pack(fill="x", pady=10, padx=20)

            btn_demo_on = ttk.Button(frame_modes, text="Iniciar Demostración", style="Blue.TButton", width=20,
                                    command=lambda: self.toggle_mode("demo", True))
            btn_demo_on.pack(pady=5)

            btn_demo_off = ttk.Button(frame_modes, text="Detener Demostración", style="TButton", width=20,
                                     command=lambda: self.toggle_mode("demo", False))
            btn_demo_off.pack(pady=5)

            self.modes_status = ttk.Label(frame_modes, text="", style="ModesStatusDefault.TLabel")
            self.modes_status.pack(pady=8)

            # --- Estado del Sistema Tab ---
            frame_sys = ttk.Frame(notebook, style="Content.TFrame")
            notebook.add(frame_sys, text="Estado Sistema")
            self.sys_status = scrolledtext.ScrolledText(frame_sys, font=("Consolas", 11), bg="#181a20", fg="#e0e0e0", height=8, relief="flat", borderwidth=0)
            self.sys_status.pack(padx=10, pady=10, anchor="nw", fill="both", expand=True)
            btn_open_logs = ttk.Button(frame_sys, text="Abrir debug.log en explorador", style="Yellow.TButton",
                                      command=lambda: webbrowser.open(os.path.abspath(LOG_PATH)))
            btn_open_logs.pack(pady=2)
            # Actualiza estado del sistema cada 2s
            self._schedule_periodic("system_status", self.update_system_status, 2000)

            # --- Logs Tab ---
            frame_logs = ttk.Frame(notebook, style="Content.TFrame")
            notebook.add(frame_logs, text="Logs")
            self.logs_text = scrolledtext.ScrolledText(frame_logs, font=("Consolas", 9), bg="#181a20", fg="#ffd600", relief="flat", borderwidth=0)
            self.logs_text.pack(fill="both", expand=True, padx=10, pady=10)
            # Actualiza logs cada 3s
            self._schedule_periodic("logs_update", self.update_logs, 3000) # Corregido para llamar a update_logs

            # --- Errores Tab ---
            frame_err = ttk.Frame(notebook, style="Content.TFrame")
            notebook.add(frame_err, text="Errores")
            self.err_text = scrolledtext.ScrolledText(frame_err, font=("Consolas", 9), bg="#181a20", fg="#e53935", relief="flat", borderwidth=0)
            self.err_text.pack(fill="both", expand=True, padx=10, pady=10)
            btn_open_errs = ttk.Button(frame_err, text="Abrir errorctl.txt en explorador", style="Yellow.TButton",
                                      command=lambda: webbrowser.open(os.path.abspath(ERRORCTL_PATH)))
            btn_open_errs.pack(pady=2)
            # Actualiza errores cada 5s
            self._schedule_periodic("errors", self.update_errors, 5000)

            # --- Backend Process Logs Tab ---
            frame_backend_logs = ttk.Frame(notebook, style="Content.TFrame")
            notebook.add(frame_backend_logs, text="Backend Process Logs")
            
            backend_logs_pane = tk.PanedWindow(frame_backend_logs, orient=tk.HORIZONTAL, sashrelief=tk.RAISED, bg="#23272e")
            backend_logs_pane.pack(fill="both", expand=True, padx=10, pady=10)

            stdout_frame = ttk.Labelframe(backend_logs_pane, text="Backend STDOUT", style="TLabelframe")
            self.backend_stdout_text = scrolledtext.ScrolledText(stdout_frame, font=("Consolas", 9), bg="#181a20", fg="#c0c0c0", relief="flat", borderwidth=0)
            self.backend_stdout_text.pack(fill="both", expand=True, padx=5, pady=5)
            backend_logs_pane.add(stdout_frame, stretch="always")

            stderr_frame = ttk.Labelframe(backend_logs_pane, text="Backend STDERR", style="TLabelframe")
            self.backend_stderr_text = scrolledtext.ScrolledText(stderr_frame, font=("Consolas", 9), bg="#181a20", fg="#ff6b6b", relief="flat", borderwidth=0)
            self.backend_stderr_text.pack(fill="both", expand=True, padx=5, pady=5)
            backend_logs_pane.add(stderr_frame, stretch="always")

            self._schedule_periodic("backend_process_logs_update", self.update_backend_process_logs, 3000)

            # --- Navegación Tab ---
            frame_nav = ttk.Frame(notebook, style="Content.TFrame")
            notebook.add(frame_nav, text="Navegación")
            # Inicia el refresco de estado de navegación
            self.update_navigation()

            # Configura datos de navegación
            self.nav_map_points = []

            # --- Visualización 3D de navegación y mapeo ---
            self.fig_nav = plt.figure(figsize=(5.5, 4.5), facecolor="#23272e") # Match GUI bg
            self.ax_nav = self.fig_nav.add_subplot(111, projection='3d')
            self.canvas_nav = FigureCanvasTkAgg(self.fig_nav, master=frame_nav)
            self.canvas_nav.get_tk_widget().pack(side="left", fill="both", expand=True, padx=10, pady=10)

            # --- Panel lateral de controles y leyenda ---
            side_panel = ttk.Frame(frame_nav, style="Content.TFrame", width=250) # Give it a fixed width
            side_panel.pack(side="right", fill="y", padx=(0,10), pady=10) # No left padding if it's against canvas

            # Instrucciones rápidas
            instr = (
                "Controles de Navegación:\n"
                "↑/↓: Avanzar/Retroceder\n"
                "←/→: Girar\n"
                "⟳: Resetear pose\n"
                "Agregar Punto: Añade punto al mapa\n"
                "Limpiar Mapa: Borra puntos\n"
                "Centrar Vista: Ajusta la cámara\n"
                "Zoom +/-: Acerca/aleja\n"
                "Exportar Imagen: Guarda la escena 3D"
            )
            instr_frame = ttk.Labelframe(side_panel, text="Instrucciones", style="TLabelframe")
            instr_frame.pack(fill="x", pady=4)
            ttk.Label(instr_frame, text=instr, style="TLabel", font=("Consolas", 8), justify="left", wraplength=220).pack(padx=5, pady=5)

            # Controles de navegación simulada
            nav_ctrl_frame = ttk.Labelframe(side_panel, text="Controles Navegación", style="TLabelframe")
            nav_ctrl_frame.pack(fill="x", pady=4)
            nav_btns = [
                ("↑", lambda: self._move_nav_car(10, 0)),
                ("←", lambda: self._move_nav_car(0, -np.pi/12)),
                ("→", lambda: self._move_nav_car(0, np.pi/12)),
                ("↓", lambda: self._move_nav_car(-10, 0)),
                ("⟳ Reset", self._reset_nav_pose)
            ]
            btn_grid = ttk.Frame(nav_ctrl_frame, style="Content.TFrame")
            btn_grid.pack(pady=4)
            for i, (txt, cmd) in enumerate(nav_btns):
                b_style = "Yellow.TButton" if "Reset" in txt else "Blue.TButton"
                ttk.Button(btn_grid, text=txt, style=b_style, command=cmd, width=7).grid(row=i//3, column=i%3, padx=2, pady=2)

            # Mapeo
            map_ctrl_frame = ttk.Labelframe(side_panel, text="Mapeo", style="TLabelframe")
            map_ctrl_frame.pack(fill="x", pady=4)
            ttk.Button(map_ctrl_frame, text="Agregar Punto", style="Green.TButton", command=self._add_nav_map_point).pack(fill="x", pady=2, padx=5)
            ttk.Button(map_ctrl_frame, text="Limpiar Mapa", style="Red.TButton", command=self._clear_nav_map).pack(fill="x", pady=2, padx=5)

            # Vista y exportar
            view_ctrl_frame = ttk.Labelframe(side_panel, text="Vista 3D", style="TLabelframe")
            view_ctrl_frame.pack(fill="x", pady=4)
            ttk.Button(view_ctrl_frame, text="Centrar Vista", style="Blue.TButton", command=self._center_nav_view).pack(fill="x", pady=2, padx=5)
            ttk.Button(view_ctrl_frame, text="Zoom +", style="Yellow.TButton", command=lambda: self._zoom_nav(1.2)).pack(fill="x", pady=2, padx=5)
            ttk.Button(view_ctrl_frame, text="Zoom -", style="Yellow.TButton", command=lambda: self._zoom_nav(0.8)).pack(fill="x", pady=2, padx=5)
            ttk.Button(view_ctrl_frame, text="Exportar Imagen", style="Purple.TButton", command=self._export_nav_scene).pack(fill="x", pady=2, padx=5)

            # --- Resource Loading Progress ---
            loading_frame = ttk.Labelframe(side_panel, text="Cargando Recursos", style="TLabelframe")
            loading_frame.pack(fill="x", pady=(10,4))

            # Re-initialize progress bars and labels for this view to avoid issues if dashboard is re-shown
            self.progress_bars = {} 
            self.progress_labels = {}

            progress_items = [
                ("map", "Mapa Escenario"),
                ("nav_ai", "IA Navegación"),
                ("car_model", "Modelo 3D Carro")
            ]

            for key, text in progress_items:
                # Create Label for the progress bar
                label = ttk.Label(loading_frame, text=f"{text}:", style="TLabel", font=("Segoe UI", 9))
                label.pack(anchor="w", padx=5, pady=(2,0), fill="x")
                self.progress_labels[key] = label
                # Create Progressbar
                p_bar = ttk.Progressbar(loading_frame, orient="horizontal", length=150, mode="determinate", value=0)
                p_bar.pack(fill="x", padx=5, pady=(0,5))
                self.progress_bars[key] = p_bar

            # Leyenda
            legend_frame = ttk.Labelframe(side_panel, text="Leyenda", style="TLabelframe")
            legend_frame.pack(fill="x", pady=4)
            legend_items = [
                ("Trayectoria", "#43A047"),
                ("Mapa", "#FFD600"),
                ("Calle/Rotonda", "#888"),
                ("Intersección", "#FFD600"),
                ("Paso Peatonal", "#fff"),
                ("Semáforo", "#e53935"),
                ("Persona", "#43A047"),
                ("Vehículo", "#1976D2"),
                ("Obstáculo", "#FF1744"),
                ("Zona Prohibida", "#e53935"),
                ("Carro", "#1976D2"),
                ("Orientación", "#FFD600"),
            ]
            for name, color in legend_items:
                f_legend_item = ttk.Frame(legend_frame, style="Content.TFrame")
                f_legend_item.pack(anchor="w", pady=1, fill="x", padx=5)
                ttk.Label(f_legend_item, width=2, background=color, text="").pack(side="left", padx=(0,5))
                ttk.Label(f_legend_item, text=name, style="TLabel", font=("Segoe UI", 8)).pack(side="left")

            # Inicial pose y render
            self._reset_nav_pose()
            self.nav_pose_label = ttk.Label(side_panel, text="", style="TLabel", font=("Segoe UI", 9))
            self.nav_pose_label.pack(pady=6)
            self._update_nav_pose_label()
            self._update_nav_3d_scene()

            # Estado textual de navegación
            self.nav_status = scrolledtext.ScrolledText(frame_nav, font=("Consolas", 10), bg="#181a20", fg="#e0e0e0", height=6, relief="flat", borderwidth=0)
            self.nav_status.pack(padx=10, pady=(0,5), anchor="nw", fill="x") # No expand in y
            self.nav_status.config(state="disabled")

            btn_refresh_nav = ttk.Button(frame_nav, text="Actualizar Estado Navegación", style="Yellow.TButton",
                                        width=25,
                                        command=self.update_navigation)
            btn_refresh_nav.pack(pady=4)

            # Simula la carga de recursos al abrir el tab
            self.after(100, self._simulate_loading_resources)

            # Refresco automático de la escena 3D
            def refresh_nav_3d():
                self._update_nav_3d_scene()
                self.after(500, refresh_nav_3d)
            refresh_nav_3d()

        def update_video_and_ia(self):
            if not hasattr(self, "video_label") or not self.video_label.winfo_exists():
                return

            def success_callback_video(image_content):
                try:
                    import io
                    from PIL import Image, ImageTk
                    image = Image.open(io.BytesIO(image_content))
                    # TODO: Add resizing logic if needed, e.g., to fit self.video_label
                    # current_width = self.video_label.winfo_width()
                    # current_height = self.video_label.winfo_height()
                    # if current_width > 1 and current_height > 1:
                    #     image = image.resize((current_width, current_height), Image.Resampling.LANCZOS)
                    photo = ImageTk.PhotoImage(image)
                    if hasattr(self, "video_label") and self.video_label.winfo_exists():
                        self.video_label.config(image=photo)
                        self.video_label.image = photo # Keep a reference!
                    # Now fetch IA data
                    self._update_ia_overlay_data()
                except Exception as e:
                    log_error("Error procesando frame de video en GUI", e)
                    if hasattr(self, "video_label") and self.video_label.winfo_exists():
                        self.video_label.config(image=None, text="Error Video")
                        self.video_label.image = None

            def error_callback_video(error):
                log_error(f"Error obteniendo frame de video: {error}")
                if hasattr(self, "video_label") and self.video_label.winfo_exists():
                    self.video_label.config(image=None, text="Video No Disponible")
                    self.video_label.image = None
                # Still try to update IA overlay, it might be independent or show an error
                self._update_ia_overlay_data()

            self._make_threaded_request("GET", f"http://localhost:{BACKEND_PORT}/api/v1/camera/latest_frame",
                                        success_callback_video, error_callback_video, timeout=0.5, response_type="content")

        def _update_ia_overlay_data(self):
            if not hasattr(self, "ia_overlay_label") or not self.ia_overlay_label.winfo_exists():
                return
            def success_callback_ia(ia_data):
                ia_text = f"Caras: {len(ia_data.get('faces', []))}, Obst: {len(ia_data.get('obstacles', []))}, Emociones: {len(ia_data.get('emotions',[]))}"
                self.ia_overlay_label.config(text=ia_text)
            def error_callback_ia(error):
                self.ia_overlay_label.config(text="IA: Error")
            self._make_threaded_request("GET", f"http://localhost:{BACKEND_PORT}/api/v1/ia/status", success_callback_ia, error_callback_ia, timeout=0.5)

        def _schedule_periodic(self, key, func, interval_ms):
            """Ejecuta periódicamente una función usando after, identificada por key."""
            if not hasattr(self, "_after_ids"):
                self._after_ids = {}
            def wrapper():
                func()
                self._after_ids[key] = self.after(interval_ms, wrapper)
            # Si ya existe, cancela el anterior
            if key in self._after_ids and self._after_ids[key]:
                self.after_cancel(self._after_ids[key])
            self._after_ids[key] = self.after(interval_ms, wrapper)

        def _update_nav_3d_scene(self):
            self.ax_nav.clear()
            self.ax_nav.set_facecolor("#1c1f26") # Darker than main bg for contrast
            # Axis labels color
            ax_label_color = "#a0a0a0"
            self.ax_nav.set_xlabel("X (px)", color=ax_label_color)
            self.ax_nav.set_ylabel("Y (px)", color=ax_label_color)
            self.ax_nav.set_zlabel("Z (cm)", color=ax_label_color)
            self.ax_nav.view_init(elev=30, azim=135)
            # Tick colors
            self.ax_nav.tick_params(axis='x', colors=ax_label_color)
            self.ax_nav.tick_params(axis='y', colors=ax_label_color)
            self.ax_nav.tick_params(axis='z', colors=ax_label_color)

            try:
                # Trayectoria (actualizada)
                if len(self.nav_path) > 1:
                    xs = [p["x"] for p in self.nav_path]
                    ys = [p["y"] for p in self.nav_path]
                    zs = [p["z"] for p in self.nav_path]
                    self.ax_nav.plot(xs, ys, zs, color="#43A047", linewidth=2, label="Trayectoria")

                # Puntos de mapeo
                if self.nav_map_points:
                    mx, my, mz = zip(*self.nav_map_points)
                    self.ax_nav.scatter(mx, my, mz, c="#FFD600", s=30, label="Mapa")

                import requests
                try:
                    resp = requests.get(f"http://localhost:{BACKEND_PORT}/api/v1/robot/mode/status", timeout=2)
                    data = resp.json()
                    txt = (
                        f"Modo automático: {'Activo' if data.get('automatic') else 'Inactivo'}\n"
                        f"Modo demo: {'Activo' if data.get('demo') else 'Inactivo'}"
                    )
                except Exception as e:
                    txt = f"Error: {e}"

                # Dibuja calles y rotondas del escenario
                if self.escenario:
                    for calle in self.escenario.get("calles", []):
                        if "inicio" in calle and "fin" in calle:
                            x0, y0 = calle["inicio"]
                            x1, y1 = calle["fin"]
                            ancho = calle.get("ancho", 20)
                            self.ax_nav.plot([x0, x1], [y0, y1], [0, 0], color="#888", linewidth=ancho/8, alpha=0.5, label="Calle")
                        if "centro" in calle and "radio" in calle:
                            centro = calle["centro"]
                            radio = calle["radio"]
                            theta_c = np.linspace(0, 2*np.pi, 100)
                            x = centro[0] + radio * np.cos(theta_c)
                            y = centro[1] + radio * np.sin(theta_c)
                            self.ax_nav.plot(x, y, [0]*len(x), color="#888", linewidth=calle.get("ancho", 20)/8, alpha=0.5, label="Rotonda")
                    for inter in self.escenario.get("intersecciones", []):
                        pos = inter.get("posicion", None)
                        if pos:
                            self.ax_nav.scatter([pos[0]], [pos[1]], [0], c="#FFD600", s=40, marker="x", alpha=0.7, label="Intersección")
                    for paso in self.escenario.get("pasos_peatonales", []):
                        if "inicio" in paso and "fin" in paso:
                            x0, y0 = paso["inicio"]
                            x1, y1 = paso["fin"]
                            self.ax_nav.plot([x0, x1], [y0, y1], [0, 0], color="#fff", linewidth=paso.get("ancho", 8)/4, alpha=0.7, label="Paso Peatonal")
                    for sem in self.escenario.get("semaforos", []):
                        pos = sem.get("posicion", None)
                        color = {"rojo": "#e53935", "verde": "#43A047", "amarillo": "#FFD600"}.get(sem.get("estado", "rojo"), "#FFD600")
                        if pos:
                            self.ax_nav.scatter([pos[0]], [pos[1]], [0], c=color, s=60, marker="^", alpha=0.9, label="Semáforo")
                    for persona in self.escenario.get("personas", []):
                        pos = persona.get("posicion", None)
                        if pos:
                            self.ax_nav.scatter([pos[0]], [pos[1]], [0], c="#43A047", s=40, marker="s", alpha=0.7, label="Persona")
                    for veh in self.escenario.get("vehiculos", []):
                        pos = veh.get("posicion", None)
                        color = veh.get("color", "#1976D2")
                        if pos:
                            self.ax_nav.scatter([pos[0]], [pos[1]], [0], c=color, s=40, marker="D", alpha=0.7, label="Vehículo")
                    for obs in self.escenario.get("obstaculos", []):
                        pos = obs.get("posicion", None)
                        radio = obs.get("radio", 8)
                        if pos:
                            self.ax_nav.scatter([pos[0]], [pos[1]], [0], c="#FF1744", s=radio*10, marker="o", alpha=0.7, label="Obstáculo")
                    for det in self.escenario.get("detalles_urbanos", []):
                        pos = det.get("posicion", None)
                        tipo = det.get("tipo", "")
                        color = "#00BCD4" if tipo == "arbol" else "#FFD600"
                        if pos:
                            self.ax_nav.scatter([pos[0]], [pos[1]], [0], c=color, s=30, marker="^", alpha=0.5, label=tipo.capitalize())
                    for zona in self.escenario.get("zonas_prohibidas", []):
                        poligono = zona.get("poligono", [])
                        if len(poligono) > 2:
                            poly = np.array(poligono)
                            self.ax_nav.plot(np.append(poly[:,0], poly[0][0]), np.append(poly[:,1], poly[0][1]), [0]*(len(poly)+1), color="#e53935", linewidth=2, alpha=0.4, label="Zona Prohibida")

                # Carro (modelo 3D)
                x = self.nav_pose["x"]
                y = self.nav_pose["y"]
                z = self.nav_pose["z"]
                theta = self.nav_pose["theta"]
                dibujar_carro(self.ax_nav, x, y, z, theta)
                # Flecha de orientación del carro
                arrow_len = 40
                x2 = x + arrow_len * np.cos(theta)
                y2 = y + arrow_len * np.sin(theta)
                self.ax_nav.plot([x, x2], [y, y2], [z + 25, z + 25], color="#FFD600", linewidth=3, label="Orientación")

                # Leyenda matplotlib (solo elementos únicos)
                handles, labels = self.ax_nav.get_legend_handles_labels()
                unique = dict(zip(labels, handles))
                self.ax_nav.legend(unique.values(), unique.keys(), loc="upper left", fontsize=7, facecolor="#2a2e37", labelcolor="#c0c0c0")
                # Autoajuste de ejes
                self._auto_scale_nav_axes()
            except Exception as e:
                # Fallback: cuboide simple si falla
                x = self.nav_pose["x"]
                y = self.nav_pose["y"]
                z = self.nav_pose["z"]
                theta = self.nav_pose["theta"]
                l = CAR_LENGTH_CM / SCALE
                w = CAR_WIDTH_CM / SCALE
                h = CAR_HEIGHT_CM
                corners = np.array([
                    [-l/2, -w/2, 0], [l/2, -w/2, 0], [l/2, w/2, 0], [-l/2, w/2, 0],
                    [-l/2, -w/2, h], [l/2, -w/2, h], [l/2, w/2, h], [-l/2, w/2, h]
                ])
                R = np.array([
                    [math.cos(theta), -math.sin(theta), 0],
                    [math.sin(theta), math.cos(theta), 0],
                    [0, 0, 1]
                ])
                rotated = np.dot(corners, R.T)
                translated = rotated + np.array([x, y, z])
                faces = [
                    [0, 1, 2, 3], [4, 5, 6, 7],
                    [0, 1, 5, 4], [1, 2, 6, 5],
                    [2, 3, 7, 6], [3, 0, 4, 7]
                ]
                from mpl_toolkits.mplot3d.art3d import Poly3DCollection
                for face in faces:
                    self.ax_nav.add_collection3d(
                        Poly3DCollection(
                            [translated[face]],
                            facecolors="#1E88E5", linewidths=0.5, edgecolors="#111", alpha=0.7
                        )
                    )
                # Flecha de orientación
                arrow_len = 40
                x2 = x + arrow_len * math.cos(theta)
                y2 = y + arrow_len * math.sin(theta)
                self.ax_nav.plot([x, x2], [y, y2], [z + h/2, z + h/2], color="#FFD600", linewidth=3)
                self._auto_scale_nav_axes()
            self.canvas_nav.draw()

        def _auto_scale_nav_axes(self):
            # Calcula los límites automáticamente para que todo sea visible
            xs, ys, zs = [], [], []
            for p in self.nav_path:
                xs.append(p["x"])
                ys.append(p["y"])
                zs.append(p["z"])
            for px, py, pz in self.nav_map_points:
                xs.append(px)
                ys.append(py)
                zs.append(pz)
            if self.escenario:
                # Añadir límites del escenario simulado
                for calle in self.escenario.get("calles", []):
                    if "inicio" in calle and "fin" in calle:
                        xs += [calle["inicio"][0], calle["fin"][0]]
                        ys += [calle["inicio"][1], calle["fin"][1]]
                        zs += [0, 0]
                    if "centro" in calle and "radio" in calle:
                        centro = calle["centro"]
                        radio = calle["radio"]
                        xs += [centro[0] + radio, centro[0] - radio]
                        ys += [centro[1] + radio, centro[1] - radio]
                        zs += [0, 0]
            if xs and ys and zs:
                self.ax_nav.auto_scale_xyz(xs, ys, zs)

        def _center_nav_view(self):
            # Centra la vista en el centro de los datos
            xs, ys, zs = [], [], []
            for p in self.nav_path:
                xs.append(p["x"])
                ys.append(p["y"])
                zs.append(p["z"])
            for px, py, pz in self.nav_map_points:
                xs.append(px)
                ys.append(py)
                zs.append(pz)
            if xs and ys and zs:
                xmid = (min(xs) + max(xs)) / 2
                ymid = (min(ys) + max(ys)) / 2
                zmid = (min(zs) + max(zs)) / 2
                self.ax_nav.set_xlim(xmid-150, xmid+150)
                self.ax_nav.set_ylim(ymid-100, ymid+100)
                self.ax_nav.set_zlim(zmid-30, zmid+30)
                self.canvas_nav.draw()

        def _zoom_nav(self, factor):
            # Zoom in/out multiplicando el rango actual
            xlim = self.ax_nav.get_xlim()
            ylim = self.ax_nav.get_ylim()
            zlim = self.ax_nav.get_zlim()
            xmid = (xlim[0] + xlim[1]) / 2
            ymid = (ylim[0] + ylim[1]) / 2
            zmid = (zlim[0] + zlim[1]) / 2
            xspan = (xlim[1] - xlim[0]) * factor / 2
            yspan = (ylim[1] - ylim[0]) * factor / 2
            zspan = (zlim[1] - zlim[0]) * factor / 2
            self.ax_nav.set_xlim(xmid - xspan, xmid + xspan)
            self.ax_nav.set_ylim(ymid - yspan, ymid + yspan)
            self.ax_nav.set_zlim(zmid - zspan, zmid + zspan)
            self.canvas_nav.draw()

        def _export_nav_scene(self):
            # Exporta la escena 3D a imagen PNG
            from tkinter import filedialog, messagebox
            file_path = filedialog.asksaveasfilename(
                defaultextension=".png",
                filetypes=[("PNG Image", "*.png"), ("All Files", "*.*")]
            )
            if file_path:
                self.fig_nav.savefig(file_path, dpi=180)
                messagebox.showinfo("Exportar Imagen", f"Escena exportada a:\n{file_path}")

        def ensure_exclusive_modes(self, mode_to_activate):
            """
            Desactiva el otro modo si está activo antes de activar el solicitado.
            """
            import requests # Ensure requests is imported here if not already
            if not hasattr(self, "modes_status") or not self.modes_status.winfo_exists():
                return
            try:
                resp = requests.get(f"http://localhost:{BACKEND_PORT}/api/v1/robot/mode/status", timeout=2)
                data = resp.json()
                if mode_to_activate == "automatic" and data.get("demo"):
                    # Desactiva demo si está activo
                    requests.post(
                        f"http://localhost:{BACKEND_PORT}/api/v1/robot/mode/demo",
                        json={"active": False}, timeout=3
                    )
                elif mode_to_activate == "demo" and data.get("automatic"):
                    # Desactiva automático si está activo
                    requests.post(
                        f"http://localhost:{BACKEND_PORT}/api/v1/robot/mode/automatic",
                        json={"active": False}, timeout=3
                    )
            except Exception as e:
                self.modes_status.config(text=f"Error asegurando exclusividad de modos: {e}", style="ModesStatusError.TLabel")

        def toggle_mode(self, mode, active):
            import requests # Ensure requests is imported here if not already
            """
            Activa/desactiva modo automático o demo, asegurando exclusividad.
            """
            if not hasattr(self, "modes_status") or not self.modes_status.winfo_exists():
                return
            endpoint = "automatic" if mode == "automatic" else "demo"
            try:
                if active:
                    self.ensure_exclusive_modes(mode)
                resp = requests.post(
                    f"http://localhost:{BACKEND_PORT}/api/v1/robot/mode/{endpoint}",
                    json={"active": active}, timeout=3
                )
                data = resp.json()
                if data.get("status") == "success":
                    estado = "activado" if active else "desactivado"
                    self.modes_status.config(text=f"Modo {mode} {estado}", style="ModesStatusSuccess.TLabel")
                else:
                    self.modes_status.config(text=f"Error: {data.get('message', '')}", style="ModesStatusError.TLabel")
            except Exception as e:
                self.show_error("Error Modos", str(e))
                self.modes_status.config(text=f"Error: {e}", style="ModesStatusError.TLabel")

        @error_handler
        def update_backend_status(self):
            import requests # Ensure requests is imported here
            # Solo actualiza si el label existe y es un widget válido
            if not hasattr(self, "backend_status_label") or \
               (hasattr(self, "backend_status_label") and self.backend_status_label and not self.backend_status_label.winfo_exists()):
                return
            try:
                resp = requests.get(f"http://localhost:{BACKEND_PORT}/health", timeout=1)
                style_name = "BackendStatusConnected.TLabel" if resp.status_code == 200 else "BackendStatusDisconnected.TLabel"
                text  = "Backend: Conectado" if resp.status_code == 200 else "Backend: Desconectado"
                self.backend_status_label.config(text=text, style=style_name)
            except Exception:
                self.backend_status_label.config(text="Backend: Desconectado", style="BackendStatusDisconnected.TLabel")

        def send_manual_command(self, direction: str):
            import requests # Ensure requests is imported here
            """
            Envía un comando manual al robot y muestra feedback.
            Ahora usa la velocidad del slider.
            """
            if not hasattr(self, "control_status") or not self.control_status.winfo_exists():
                return
            speed = self.speed_scale.get() # Obtener velocidad del slider
            try:
                if direction == "stop":
                    resp = requests.post(
                        f"http://localhost:{BACKEND_PORT}/api/v1/robot/move/stop",
                        timeout=2
                    )
                else:
                    resp = requests.post(
                        f"http://localhost:{BACKEND_PORT}/api/v1/robot/move/{direction}",
                        params={"speed": int(speed)}, timeout=2 # Usar velocidad del slider
                    )
                data = resp.json()
                if resp.ok and data.get("status") == "success": # Verificar también el status code HTTP
                    self.control_status.config(text=f"Comando '{direction}' @ {int(speed)}% enviado", style="ControlStatusSuccess.TLabel")
                else:
                    self.control_status.config(text=f"Error: {data.get('message', '')}", style="ControlStatusError.TLabel")
            except Exception as e:
                self.show_error("Error Control", str(e))
                self.control_status.config(text=f"Error: {e}", style="ControlStatusError.TLabel")

        def restart_robot(self):
            import requests # Ensure requests is imported here
            if not hasattr(self, "control_status") or not self.control_status.winfo_exists():
                return
            try:
                resp = requests.post(f"http://localhost:{BACKEND_PORT}/api/v1/robot/command",
                                     json={"command": "restart", "parameters": {}}, timeout=3)
                data = resp.json()
                if data.get("status") == "success":
                    self.control_status.config(text="Robot reiniciado", style="ControlStatusSuccess.TLabel")
                else:
                    self.control_status.config(text=f"Error: {data.get('message', '')}", style="ControlStatusError.TLabel")
            except Exception as e:
                self.control_status.config(text=f"Error: {e}", style="ControlStatusError.TLabel")

        def update_navigation(self):
            def fetch_status():
                import requests
                try:
                    resp = requests.get(f"http://localhost:{BACKEND_PORT}/api/v1/robot/mode/status", timeout=2)
                    data = resp.json()
                    txt = (
                        f"Modo automático: {'Activo' if data.get('automatic') else 'Inactivo'}\n"
                        f"Modo demo: {'Activo' if data.get('demo') else 'Inactivo'}"
                    )
                except Exception as e:
                    txt = f"Error: {e}"
                # Actualiza la GUI en el hilo principal
                self.after(0, lambda: self._update_nav_status_text(txt))
                self.after(6000, self.update_navigation)

            threading.Thread(target=fetch_status, daemon=True).start()

        def _update_nav_status_text(self, txt):
            self.nav_status.config(state="normal")
            self.nav_status.delete(1.0, tk.END)
            self.nav_status.insert(tk.END, txt)
            self.nav_status.config(state="disabled")

        def _move_nav_car(self, distance_cm, dtheta):
            theta = self.nav_pose["theta"] + dtheta
            x = self.nav_pose["x"] + (distance_cm / 3) * np.cos(theta)
            y = self.nav_pose["y"] + (distance_cm / 3) * np.sin(theta)
            self.nav_pose = {"x": x, "y": y, "z": 13, "theta": theta}
            self.nav_path.append(self.nav_pose.copy())
            self._update_nav_pose_label()
            self._update_nav_3d_scene()

        def _reset_nav_pose(self):
            """
            Reestablece la pose de navegación y ruta.
            Solo actualiza la escena si ya existe el contexto 3D.
            """
            self.nav_pose = {"x": 150, "y": 200, "z": 13, "theta": 0}
            self.nav_path = [self.nav_pose.copy()]
            # Si ya está inicializado el gráfico 3D, actualiza
            if hasattr(self, "ax_nav"):
                self._update_nav_3d_scene()
            if hasattr(self, "nav_pose_label"):
                self._update_nav_pose_label()

        def _add_nav_map_point(self):
            px, py, pz = self.nav_pose["x"], self.nav_pose["y"], self.nav_pose["z"]
            self.nav_map_points.append((px, py, pz))
            self._update_nav_3d_scene()

        def _clear_nav_map(self):
            self.nav_map_points.clear()
            self._update_nav_3d_scene()

        def _update_nav_pose_label(self):
            # Actualiza la etiqueta con la pose actual del robot
            pose = self.nav_pose
            txt = f"Pose: x={pose['x']:.1f}, y={pose['y']:.1f}, z={pose['z']:.1f}, θ={np.degrees(pose['theta']):.1f}°"
            self.nav_pose_label.config(text=txt)

        def _simulate_loading_resources(self):
            # Simula la carga de mapa
            self._set_progress("map", 0)
            self._set_progress("nav_ai", 0)
            self._set_progress("car_model", 0)
            def step(key, target, delay=30):
                current_progress_bar = self.progress_bars.get(key)
                current_label = self.progress_labels.get(key)

                if not current_progress_bar:
                    # Loguear el error pero no detener la GUI si es posible
                    log_message = f"[GUI] Advertencia: La barra de progreso para '{key}' no existe en self.progress_bars al llamar a step()."
                    print(log_message) # También a consola para visibilidad inmediata
                    log_error(log_message) # A los archivos de log
                    if current_label:
                         current_label.config(text=f"{key.upper()}: Error", foreground="#e53935")
                    return # No continuar para esta clave

                val = current_progress_bar["value"] # Esto es para ttk.Progressbar
                if val < target:
                    current_progress_bar["value"] = val + 5
                    self.after(delay, lambda: step(key, target, delay))
                else:
                    if current_label: # Asegurarse de que la etiqueta exista
                        current_label.config(foreground="#43A047")
            # Simula cargas en paralelo
            self.after(50, lambda: step("map", 100)) # Pequeño delay para asegurar que la GUI esté completamente dibujada
            self.after(400, lambda: step("nav_ai", 100))
            self.after(800, lambda: step("car_model", 100))

        def _set_progress(self, key, value): # Esta función ya es segura
            if key in self.progress_bars and self.progress_bars[key]:
                self.progress_bars[key]["value"] = value # Para ttk.Progressbar
                if key in self.progress_labels and self.progress_labels[key]:
                    if value >= 100:
                        self.progress_labels[key].config(foreground="#43A047")
                        self.progress_labels[key].config(text=f"{self.progress_labels[key].cget('text').split(':')[0]}: Completo!")
                    else:
                        self.progress_labels[key].config(foreground="#FFFFFF")

        def update_overall_status(self): # Usa ttk.Label
            """Actualiza color de cada indicador según estado HTTP o contenido."""
            for name, (lbl, endpoint) in self.status_indicators.items():
                url = f"http://localhost:{BACKEND_PORT}{endpoint}"

                # Define success_callback and error_callback for each indicator
                def create_callbacks(current_lbl, current_name):
                    def success_cb(data):
                        color = "#43A047" # Verde por defecto para éxito
                        if current_name == "Errores":
                            color = "#43A047" if not data.get("errors") else "#FFA000"
                        
                        style_name = ("StatusOk.TLabel" if color == "#43A047" else
                                      "StatusWarn.TLabel" if color == "#FFA000" else
                                      "StatusErr.TLabel") # Fallback
                        if current_lbl.winfo_exists():
                           current_lbl.config(style=style_name)

                    def error_cb(error):
                        style_name = "StatusErr.TLabel" # Rojo para errores de conexión o HTTP
                        if isinstance(error, requests.exceptions.HTTPError) and error.response.status_code != 500:
                             style_name = "StatusWarn.TLabel" # Amarillo para errores HTTP no 500
                        if current_lbl.winfo_exists():
                            current_lbl.config(style=style_name)
                    return success_cb, error_cb

                success_callback, error_callback = create_callbacks(lbl, name)
                self._make_threaded_request("GET", url, success_callback, error_callback, timeout=1.5)

        def update_backend_status(self):
            if not hasattr(self, "backend_status_label") or not self.backend_status_label.winfo_exists():
                return

            def success_cb(data): # data is not used from /health, only status matters
                if self.backend_status_label.winfo_exists():
                    self.backend_status_label.config(text="Backend: Conectado", style="BackendStatusConnected.TLabel")

            def error_cb(error):
                 if self.backend_status_label.winfo_exists():
                    self.backend_status_label.config(text="Backend: Desconectado", style="BackendStatusDisconnected.TLabel")

            self._make_threaded_request("GET", f"http://localhost:{BACKEND_PORT}/health", success_cb, error_cb, timeout=1)

        def send_manual_command(self, direction: str):
            if not hasattr(self, "control_status") or not self.control_status.winfo_exists():
                return
            speed = self.speed_scale.get()
            
            payload = None
            params = None
            url = f"http://localhost:{BACKEND_PORT}/api/v1/robot/move/{direction}"
            if direction != "stop":
                params = {"speed": int(speed)}

            def success_cb(data):
                if self.control_status.winfo_exists():
                    if data.get("status") == "success":
                        self.control_status.config(text=f"Comando '{direction}' @ {int(speed)}% enviado", style="ControlStatusSuccess.TLabel")
                    else:
                        self.control_status.config(text=f"Error: {data.get('message', '')}", style="ControlStatusError.TLabel")

            def error_cb(error):
                if self.control_status.winfo_exists():
                    self.control_status.config(text=f"Error: {error}", style="ControlStatusError.TLabel")
                self.show_error("Error Control", str(error))

            self._make_threaded_request("POST", url, success_cb, error_cb, params=params, json_payload=payload)

        def restart_robot(self):
            if not hasattr(self, "control_status") or not self.control_status.winfo_exists():
                return
            
            def success_cb(data):
                if self.control_status.winfo_exists():
                    if data.get("status") == "success":
                        self.control_status.config(text="Robot reiniciado", style="ControlStatusSuccess.TLabel")
                    else:
                        self.control_status.config(text=f"Error: {data.get('message', '')}", style="ControlStatusError.TLabel")
            
            def error_cb(error):
                if self.control_status.winfo_exists():
                    self.control_status.config(text=f"Error: {error}", style="ControlStatusError.TLabel")

            self._make_threaded_request("POST", f"http://localhost:{BACKEND_PORT}/api/v1/robot/command",
                                        success_cb, error_cb, 
                                        json_payload={"command": "restart", "parameters": {}}, 
                                        timeout=3)

        def toggle_mode(self, mode, active):
            if not hasattr(self, "modes_status") or not self.modes_status.winfo_exists():
                return
            endpoint_path = "automatic" if mode == "automatic" else "demo"
            url = f"http://localhost:{BACKEND_PORT}/api/v1/robot/mode/{endpoint_path}"

            # Primero, asegurar exclusividad si se está activando un modo
            if active:
                # Esta llamada también debería ser no bloqueante si es necesario,
                # pero por simplicidad la dejamos síncrona aquí, asumiendo que es rápida
                # o que el impacto es menor. Para una solución completa, ensure_exclusive_modes
                # también necesitaría ser asíncrona o usar callbacks.
                self.ensure_exclusive_modes(mode) 

            def success_cb(data):
                if self.modes_status.winfo_exists():
                    if data.get("status") == "success":
                        estado = "activado" if active else "desactivado"
                        self.modes_status.config(text=f"Modo {mode} {estado}", style="ModesStatusSuccess.TLabel")
                    else:
                        self.modes_status.config(text=f"Error: {data.get('message', '')}", style="ModesStatusError.TLabel")

            def error_cb(error):
                if self.modes_status.winfo_exists():
                    self.modes_status.config(text=f"Error: {error}", style="ModesStatusError.TLabel")
                self.show_error(f"Error Modo {mode.capitalize()}", str(error))

            self._make_threaded_request("POST", url, success_cb, error_cb, 
                                        json_payload={"active": active}, timeout=3)

        def update_system_status(self):
            if not hasattr(self, "sys_status") or not self.sys_status.winfo_exists():
                return

            def success_cb(data):
                if self.sys_status.winfo_exists():
                    txt = json.dumps(data, indent=2)
                    self.sys_status.config(state="normal")
                    self.sys_status.delete(1.0, tk.END)
                    self.sys_status.insert(tk.END, txt)
                    self.sys_status.config(state="disabled")

            def error_cb(error):
                if self.sys_status.winfo_exists():
                    txt = f"Error obteniendo estado del sistema:\n{error}"
                    self.sys_status.config(state="normal")
                    self.sys_status.delete(1.0, tk.END)
                    self.sys_status.insert(tk.END, txt)
                    self.sys_status.config(state="disabled")
            
            self._make_threaded_request("GET", f"http://localhost:{BACKEND_PORT}/api/v1/system/status",
                                        success_cb, error_cb, timeout=1.5)

        def on_close(self):
            # Termina el backend si fue lanzado por la GUI
            if self.backend_proc and self.backend_proc.poll() is None:
                import signal
                print("[GUI] Enviando señal de apagado al backend")
                self.backend_proc.send_signal(signal.SIGTERM) # o SIGINT en algunos sistemas
                try:
                    self.backend_proc.wait(timeout=5) # Espera a que termine
                    print("[GUI] Proceso backend terminado limpiamente.")
                except subprocess.TimeoutExpired:
                    print("[GUI] Proceso backend no terminó a tiempo, forzando.")
                    self.backend_proc.kill()
                except Exception as e:
                    print(f"[GUI] Error esperando al proceso backend: {e}")
                    self.backend_proc.kill() # Asegurar que se mata si hay otro error
            self.destroy()

        # ---------- NUEVAS FUNCIONES DE HERRAMIENTAS ----------

        def toggle_dark_mode(self):
            """Alterna tema claro/oscuro."""
            if self.dark_mode_var.get():
                self.style.theme_use("clam") # O un tema oscuro personalizado
                # Actualizar colores base de la ventana y widgets tk si es necesario
                self.configure(bg="#23272e") 
                # Reconfigurar estilos para widgets ttk
                self.style.configure("TLabel", background="#23272e", foreground="#fff")
                self.style.configure("TopBar.TFrame", background="#181a20")
                self.style.configure("Content.TFrame", background="#23272e")
                self.style.configure("TNotebook.Tab", background="#23272e", foreground="#aaa")
                self.style.map("TNotebook.Tab", background=[("selected", "#181a20"), ("active", "#2a2e37")], foreground=[("selected", "#ff8c00"), ("active", "#fff")])
                if hasattr(self, 'fig_nav'): self.fig_nav.set_facecolor("#23272e")
                if hasattr(self, 'ax_nav'): self.ax_nav.set_facecolor("#1c1f26")

            else:
                self.style.theme_use("default") # O un tema claro personalizado
                self.configure(bg="SystemButtonFace") # Color por defecto de ventana
                # Reconfigurar estilos para widgets ttk
                self.style.configure("TLabel", background="SystemButtonFace", foreground="SystemWindowText")
                # ... y así sucesivamente para otros estilos si quieres un tema claro completo
                if hasattr(self, 'fig_nav'): self.fig_nav.set_facecolor("SystemButtonFace")
                if hasattr(self, 'ax_nav'): self.ax_nav.set_facecolor("#f0f0f0")

            if hasattr(self, "current_view") and self.current_view == "dashboard":
                self.show_dashboard() # Redraw dashboard to apply styles

        def open_settings(self):
            """Ventana de configuración."""
            win = tk.Toplevel(self); win.configure(bg="#23272e")
            win.title("Settings")
            win.geometry("450x350")
            ttk.Label(win, text="Configuración de Prudencio", style="Header.TLabel").pack(pady=10)
            ttk.Label(win, text="API Timeout (s):", style="TLabel").pack(anchor="w", padx=20, pady=5)
            to_var = tk.IntVar(value=int(os.environ.get("API_TIMEOUT", "2")))
            ttk.Spinbox(win, from_=1, to=10, textvariable=to_var, width=5).pack(padx=20)
            
            ttk.Label(win, text="Voz TTS (simulado):", style="TLabel").pack(anchor="w", padx=20, pady=(10,0))
            tts_voice_var = tk.StringVar(value="spanish")
            ttk.Combobox(win, textvariable=tts_voice_var, values=["spanish", "english", "spanish-latin-am"], state="readonly").pack(padx=20, pady=5)

            auto_open_var = tk.BooleanVar(value=True)
            ttk.Checkbutton(win, text="Abrir Frontend automáticamente al iniciar", variable=auto_open_var, style="TCheckbutton").pack(padx=20, pady=10)

            def save_settings():
                os.environ["API_TIMEOUT"] = str(to_var.get())
                # Aquí guardarías tts_voice_var.get() y auto_open_var.get() a un archivo de config o similar
                messagebox.showinfo("Guardado", "Configuración (simulada) guardada.", parent=win)
                win.destroy()

            ttk.Button(win, text="Guardar y Cerrar", style="Green.TButton", command=save_settings).pack(pady=20)

        def clear_logs(self):
            """Borra archivos de log."""
            for name in ("debug.log", "errorctl.txt"):
                path = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "logs", name))
                try: open(path, "w").close()
                except: pass
            if hasattr(self, 'update_logs'): self.update_logs()
            if hasattr(self, 'update_errors'): self.update_errors()

        def export_logs(self):
            """Exporta debug.log vía diálogo."""
            from tkinter import filedialog, messagebox
            dest = filedialog.asksaveasfilename(defaultextension=".txt",
                        filetypes=[("Text Files","*.txt"),("All Files","*.*")])
            if dest:
                src = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "logs", "debug.log"))
                shutil.copy(src, dest)
                messagebox.showinfo("Export Logs", f"Logs exported to:\n{dest}")

        def open_tts_panel(self):
            """Abre una ventana Toplevel para enviar comandos TTS."""
            tts_window = tk.Toplevel(self); tts_window.configure(bg="#23272e")
            tts_window.title("Panel TTS")
            tts_window.geometry("400x200")

            ttk.Label(tts_window, text="Texto a Sintetizar:", style="TLabel", font=("Segoe UI", 12)).pack(pady=10)
            
            tts_text_widget = scrolledtext.ScrolledText(tts_window, height=5, width=40, font=("Segoe UI", 10), wrap=tk.WORD,
                                                        bg="#181a20", fg="#fff", insertbackground="#fff", relief="flat")
            tts_text_widget.pack(pady=5, padx=10, fill="x", expand=True)
            tts_text_widget.focus()

            def _send_tts_command_threaded():
                text_to_speak = tts_text_widget.get("1.0", tk.END).strip()
                if not text_to_speak:
                    messagebox.showwarning("Texto Vacío", "Por favor, ingresa texto para sintetizar.", parent=tts_window)
                    return

                def success_cb(data):
                    messagebox.showinfo("TTS Enviado", "Comando TTS enviado al robot.", parent=tts_window)
                    tts_window.destroy()

                def error_cb(error):
                    messagebox.showerror("Error TTS", f"No se pudo enviar el comando TTS:\n{error}", parent=tts_window)

                self._make_threaded_request("POST", f"http://localhost:{BACKEND_PORT}/api/v1/robot/tts",
                                            success_cb, error_cb,
                                            json_payload={"text": text_to_speak},
                                            timeout=int(os.environ.get("API_TIMEOUT", "5"))) # Longer timeout for TTS

            send_button = ttk.Button(tts_window, text="Hablar", style="Green.TButton", command=_send_tts_command_threaded)
            send_button.pack(pady=10)

        def open_system_info_panel(self):
            """Muestra información del sistema."""
            info_win = tk.Toplevel(self); info_win.configure(bg="#23272e")
            info_win.title("Información del Sistema")
            info_win.geometry("400x250")
            info_text = (
                f"Python Version: {sys.version.split()[0]}\n"
                f"Operating System: {platform.system()} {platform.release()}\n"
                f"Project Path: {BASE_DIR}\n"
                f"GUI Log (stdout): {self.backend_stdout_log_path}\n"
                f"GUI Log (stderr): {self.backend_stderr_log_path}"
            )
            ttk.Label(info_win, text="Información del Sistema", style="Header.TLabel").pack(pady=10)
            info_display = scrolledtext.ScrolledText(info_win, height=8, width=50, font=("Consolas", 9), wrap=tk.WORD,
                                                     bg="#181a20", fg="#e0e0e0", relief="flat")
            info_display.insert(tk.END, info_text)
            info_display.config(state="disabled")
            info_display.pack(pady=10, padx=10, fill="both", expand=True)
            ttk.Button(info_win, text="Cerrar", style="TButton", command=info_win.destroy).pack(pady=10)

        def show_about_dialog(self):
            """Muestra información "Acerca de"."""
            messagebox.showinfo("Acerca de Prudencio",
                                "Prudencio - Sistema Robótico Inteligente\n\nVersión: 1.0.0\nDesarrollado por: [Tu Nombre/Equipo]")

    # Crear e iniciar la aplicación GUI
    prudencio_gui_app = PrudencioGUI()
    prudencio_gui_app.mainloop()

# -------------------- PUNTO DE ENTRADA Y MANEJO DE SEÑALES --------------------

def main_entrypoint():
    # Registrar manejadores de señales para un apagado limpio
    for s_signal in (signal.SIGINT, signal.SIGTERM):
        try:
            signal.signal(s_signal, handle_signal)
        except ValueError: # En Windows, SIGTERM puede no ser válido para signal.signal
            print(f"Advertencia: No se pudo registrar el manejador para la señal {s_signal}", file=sys.stderr)
        except Exception as e:
            print(f"Error registrando señal {s_signal}: {e}", file=sys.stderr)

    debug_print(f"main_entrypoint(): sys.argv={sys.argv} PRUDENCIO_GUI_SKIP={os.environ.get('PRUDENCIO_GUI_SKIP')}")
    
    # Si se especifica --backend-only, lanzar solo el backend sin GUI.
    if "--backend-only" in sys.argv:
        debug_print("Arrancando solo el backend (modo backend-only por argumento)")
        start_backend() # Inicializa controladores (robot, IA, etc.)
        uvicorn.run(app, host="0.0.0.0", port=BACKEND_PORT, log_config=None) # log_config=None para evitar conflicto con logger global
        sys.exit(0)

    # Determinar si se debe lanzar la GUI o el backend puro.
    if should_launch_gui():
        debug_print("Arrancando GUI principal (PrudencioGUI)")
        # Ejecutar la función launch_gui que contiene la definición de PrudencioGUI
        launch_gui()
    else:
        debug_print("Arrancando backend puro (sin GUI)")
        start_backend() # Inicializa controladores
        uvicorn.run(app, host="0.0.0.0", port=BACKEND_PORT, log_config=None)

def shutdown_event():
    """
    Evento de apagado para liberar recursos y detener el robot de forma segura.
    """
    global robot_controller, automatic_mode, demo_mode, ia_handler
    debug_print("Iniciando secuencia de apagado...")

    try:
        if automatic_mode and hasattr(automatic_mode, 'active') and automatic_mode.active:
            if hasattr(automatic_mode, 'stop') and callable(automatic_mode.stop):
                automatic_mode.stop()
                debug_print("Modo automático detenido.")
        if demo_mode and hasattr(demo_mode, 'active') and demo_mode.active:
            if hasattr(demo_mode, 'stop') and callable(demo_mode.stop):
                demo_mode.stop()
                debug_print("Modo demo detenido.")
    except Exception as e:
        log_error("Error deteniendo modos durante apagado", e)

    try:
        if robot_controller and hasattr(robot_controller, 'shutdown') and callable(robot_controller.shutdown):
            # Asumiendo que shutdown es async, pero desde signal handler no podemos usar await.
            # Si es síncrono, está bien. Si es async, esto es problemático.
            # RobotController.shutdown y PrudencioRobotController.shutdown son async.
            # Esto necesita ser manejado por el loop de asyncio si es posible, o hacer shutdown síncrono.
            # Por ahora, si es async, no se llamará correctamente desde aquí.
            # Una mejor solución es que uvicorn maneje el shutdown de los componentes async.
            # Aquí nos enfocaremos en lo que podemos hacer síncronamente.
            if hasattr(robot_controller, 'stop') and callable(robot_controller.stop):
                 robot_controller.stop() # Asegurar que el robot físico se detiene
            debug_print("Comando de parada enviado al robot controller.")
            # Idealmente, el shutdown del robot_controller (que es async) se manejaría
            # en el `finally` del `main` de `backend.core` si se usara ese entrypoint.
            # Aquí, desde un signal handler síncrono, es más complejo.
    except Exception as e:
        log_error("Error durante el apagado del robot_controller", e)

    try:
        if ia_handler and hasattr(ia_handler, "release"):
            ia_handler.release()
            debug_print("Módulo IA (cámara) liberado.")
    except Exception as e:
        log_error("Error liberando IA handler", e)

    debug_print("Apagado limpio (parcial desde signal handler) completado.")
    # os._exit(0) # Forzar salida puede ser abrupto. Uvicorn debería salir por la señal.

def handle_signal(sig, frame):
    """
    Maneja señales del sistema para apagado limpio.
    """
    debug_print(f"Señal recibida: {signal.Signals(sig).name}. Iniciando apagado...")
    shutdown_event() 
    # Permitir que Uvicorn maneje el cierre después de nuestra limpieza.
    # Si Uvicorn no cierra, sys.exit() podría ser necesario, pero es mejor que Uvicorn lo haga.
    # sys.exit(0) # Comentado para permitir que Uvicorn cierre.

# Este bloque __main__ es el punto de entrada cuando se ejecuta `python backend/main.py`
if __name__ == "__main__":
    main_entrypoint()

# La función main() al final del archivo es redundante si __name__ == "__main__" ya llama a main_entrypoint().
# Eliminarla para evitar confusión.
# def main():
#     """
#     Entrypoint principal. Siempre arranca el flujo adecuado.
#     """
#     main_entrypoint()
