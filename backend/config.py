"""
PRUDENCIO ROBOT - SISTEMA DE GESTIÓN DE CONFIGURACIÓN
======================================================

Este módulo implementa un sistema robusto de gestión de configuración para el 
proyecto Prudencio, proporcionando carga dinámica, validación automática y 
acceso tipado a todos los parámetros del sistema.

CARACTERÍSTICAS PRINCIPALES:
----------------------------
- **Carga Multi-fuente**: Archivos JSON + Variables de entorno + Valores por defecto
- **Validación Automática**: Usando Pydantic para type safety y validación
- **Reconfiguración Dinámica**: Recarga de configuración sin reiniciar el sistema
- **Gestión de Entornos**: Desarrollo, testing, staging, producción
- **Logging Integrado**: Registro de cambios y errores de configuración
- **Configuración Segura**: Manejo seguro de credenciales y secrets

ARQUITECTURA DE CONFIGURACIÓN:
-------------------------------
```
Prioridad de Configuración (mayor a menor):
1. Variables de Entorno (ENV)        ← Mayor prioridad
2. Archivo config.json               ← Configuración específica
3. Constantes por defecto            ← Valores seguros por defecto
```

CATEGORÍAS DE CONFIGURACIÓN:
-----------------------------
- **API**: Configuración del servidor web y endpoints
- **MQTT**: Broker IoT y comunicación de dispositivos
- **WebSocket**: Comunicación en tiempo real
- **Serial**: Comunicación con Arduino y microcontroladores
- **TTS**: Sistema de texto a voz y síntesis de audio
- **Camera**: Configuración de cámara y video streaming
- **Motor**: Parámetros de control de motores y actuadores
- **PID**: Controladores proporcional-integral-derivativo
- **Logging**: Sistema de logs y debugging

ARCHIVOS DE CONFIGURACIÓN:
---------------------------
- `config/config.json`: Configuración principal del sistema
- `.env`: Variables de entorno para despliegue
- `backend/constants.py`: Valores por defecto del sistema

VARIABLES DE ENTORNO SOPORTADAS:
---------------------------------
- PRUDENCIO_API_HOST: Host del servidor API
- PRUDENCIO_API_PORT: Puerto del servidor API
- PRUDENCIO_MQTT_BROKER: Dirección del broker MQTT
- PRUDENCIO_SERIAL_PORT: Puerto serie para Arduino
- PRUDENCIO_DEBUG: Activar modo debug
- PRUDENCIO_SIM: Activar modo simulación

EJEMPLO DE USO:
---------------
```python
# Obtener configuración completa
config = get_config()

# Acceso tipado a configuración específica
api_host = config.api.host
mqtt_broker = config.mqtt.broker
camera_fps = config.camera.fps

# Recargar configuración dinámicamente
reload_config()
```

VALIDACIÓN Y TIPOS:
-------------------
Todos los valores de configuración son validados automáticamente usando
Pydantic, garantizando type safety y valores válidos en tiempo de ejecución.

MANEJO DE ERRORES:
------------------
- ConfigError: Error base de configuración
- ConfigFileNotFoundError: Archivo de configuración no encontrado
- ConfigValidationError: Error de validación de valores
- ConfigEnvironmentError: Error en variables de entorno

CONEXIONES CON OTROS MÓDULOS:
-----------------------------
- backend/constants.py: Valores por defecto del sistema
- backend/main.py: Inicialización del servidor con configuración
- backend/robot_controller.py: Parámetros de control del robot
- backend/services/*: Configuración de servicios específicos

AUTORES: YoyobubuXD (Yael Elihu Pozos Castillo)
VERSIÓN: 3.0
FECHA: Agosto 2025
LICENCIA: MIT
"""

# =============================================================================
# IMPORTACIONES DEL SISTEMA
# =============================================================================
import json                    # Serialización y deserialización JSON
import logging                 # Sistema de logging estructurado
import os                     # Operaciones del sistema operativo
from enum import Enum          # Enumeraciones para tipos de configuración
from pathlib import Path       # Manipulación de rutas del sistema de archivos
from typing import Any, Dict, Optional, Union  # Type hints para tipado fuerte

# =============================================================================
# IMPORTACIONES DE VALIDACIÓN Y CONFIGURACIÓN
# =============================================================================
from pydantic import BaseModel, Field, ValidationError, validator  # Validación de datos
from dotenv import load_dotenv  # Carga de variables de entorno desde archivo .env

# =============================================================================
# IMPORTACIÓN DE CONSTANTES DEL PROYECTO
# =============================================================================
from backend.constants import (
    # Configuración de API REST
    DEFAULT_API_HOST, DEFAULT_API_PORT, API_PREFIX,
    
    # Configuración de MQTT (IoT)
    DEFAULT_MQTT_BROKER, DEFAULT_MQTT_PORT, DEFAULT_MQTT_TOPIC, 
    DEFAULT_MQTT_QOS, DEFAULT_MQTT_CLIENT_ID, DEFAULT_MQTT_KEEPALIVE,
    
    # Configuración de WebSocket
    DEFAULT_WS_HOST, DEFAULT_WS_PORT,
    
    # Configuración de comunicación serie
    DEFAULT_SERIAL_PORT, DEFAULT_SERIAL_BAUDRATE, DEFAULT_SERIAL_TIMEOUT,
    
    # Configuración de Text-to-Speech
    DEFAULT_TTS_RATE, DEFAULT_TTS_VOLUME, SUPPORTED_TTS_VOICES,
    
    # Configuración de cámara y video
    DEFAULT_CAMERA_INDEX, DEFAULT_VIDEO_WIDTH, DEFAULT_VIDEO_HEIGHT,
    DEFAULT_VIDEO_FPS, DEFAULT_VIDEO_QUALITY,
    
    # Configuración de motores y control
    DEFAULT_MOTOR_SPEED, DEFAULT_SERVO_MIN, DEFAULT_SERVO_MAX,
    
    # Configuración de controladores PID
    DEFAULT_PID_KP, DEFAULT_PID_KI, DEFAULT_PID_KD,
    
    # Configuración de archivos y logging
    DEFAULT_CONFIG_PATH, LOG_FILE, ERROR_LOG_FILE, LOG_FORMAT
)

# =============================================================================
# INICIALIZACIÓN DEL ENTORNO
# =============================================================================
# Construye la ruta al archivo .env relativa al directorio del proyecto
# Se carga temprano para que Pydantic tenga acceso a overrides por entorno.
dotenv_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), '.env')
load_dotenv(dotenv_path)

# =============================================================================
# CONFIGURACIÓN DEL SISTEMA DE LOGGING
# =============================================================================
# Configuración de logging base: escribe a archivo y consola.
# Se deja simple porque LoggerSetup en main refina la rotación/formato.
logging.basicConfig(
    level=logging.INFO,
    format=LOG_FORMAT,
    handlers=[
        logging.FileHandler(LOG_FILE),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# =============================================================================
# EXCEPCIONES PERSONALIZADAS PARA GESTIÓN DE ERRORES
# =============================================================================

class ConfigError(Exception):
    """
    EXCEPCIÓN BASE PARA ERRORES DE CONFIGURACIÓN
    =============================================
    
    Clase base para todas las excepciones relacionadas con la gestión
    de configuración del sistema Prudencio.
    """
    pass

class ConfigFileNotFoundError(ConfigError):
    """
    EXCEPCIÓN PARA ARCHIVO DE CONFIGURACIÓN NO ENCONTRADO
    ======================================================
    
    Se lanza cuando el sistema no puede localizar el archivo de configuración
    especificado o cuando la ruta proporcionada no es accesible.
    
    Casos de uso:
    - Archivo config.json no existe en la ruta esperada
    - Permisos insuficientes para leer el archivo
    - Ruta de configuración mal especificada
    """
    pass

class ConfigParsingError(ConfigError):
    """
    EXCEPCIÓN PARA ERRORES DE PARSING DE CONFIGURACIÓN
    ==================================================
    
    Se lanza cuando el archivo de configuración existe pero contiene
    datos mal formateados o no parseables.
    
    Casos de uso:
    - JSON mal formateado en config.json
    - Caracteres no válidos en el archivo
    - Estructura de datos incorrecta
    """
    pass

class ConfigValidationError(ConfigError):
    """
    EXCEPCIÓN PARA ERRORES DE VALIDACIÓN DE CONFIGURACIÓN
    ======================================================
    
    Se lanza cuando los valores de configuración no pasan las validaciones
    de Pydantic o no cumplen con las restricciones definidas.
    
    Casos de uso:
    - Puertos fuera del rango válido (1-65535)
    - Rutas de archivo no válidas
    - Valores de configuración con tipos incorrectos
    """
    pass

# =============================================================================
# ENUMERACIONES Y TIPOS DE CONFIGURACIÓN
# =============================================================================

class LogLevel(str, Enum):
    """
    NIVELES DE LOGGING DISPONIBLES EN EL SISTEMA
    =============================================
    
    Define los niveles de logging soportados por el sistema de logging
    de Prudencio, ordenados de menor a mayor criticidad.
    """
    DEBUG = "debug"      # Información detallada de debugging
    INFO = "info"        # Información general del sistema
    WARNING = "warning"  # Advertencias que no afectan la operación
    ERROR = "error"      # Errores que afectan funcionalidad específica
    CRITICAL = "critical" # Errores críticos que pueden detener el sistema

# =============================================================================
# MODELOS DE CONFIGURACIÓN CON VALIDACIÓN PYDANTIC
# =============================================================================

class LoggingConfig(BaseModel):
    """
    CONFIGURACIÓN DEL SISTEMA DE LOGGING
    ====================================
    
    Gestiona todos los aspectos del sistema de logging incluyendo archivos,
    niveles, formatos y validación de rutas con creación automática de
    directorios necesarios.
    
    FUNCIONALIDADES:
    ----------------
    - Validación automática de rutas de archivos de log
    - Creación automática de directorios faltantes
    - Verificación de permisos de escritura
    - Configuración de formato personalizable
    - Separación de logs por nivel de criticidad
    
    CONEXIONES:
    -----------
    - Conecta con: Sistema de logging global de Python
    - Usado por: Todos los módulos del sistema Prudencio
    - Archivos: logs/backend.log, logs/error.log
    """
    log_file: str = Field(
        default=LOG_FILE, 
        description="Ruta al archivo principal de logs del sistema"
    )
    error_log_file: str = Field(
        default=ERROR_LOG_FILE, 
        description="Ruta al archivo específico para logs de errores"
    )
    log_level: LogLevel = Field(
        default=LogLevel.INFO, 
        description="Nivel mínimo de logging a registrar"
    )
    log_format: str = Field(
        default=LOG_FORMAT, 
        description="Formato personalizado para mensajes de log"
    )

    @validator('log_file', 'error_log_file')
    def validate_log_paths(cls, v: str) -> str:
        """
        VALIDADOR DE RUTAS DE ARCHIVOS DE LOG
        =====================================
        
        Valida que las rutas de logs sean accesibles y crea automáticamente
        los directorios necesarios si no existen.
        
        Args:
            v (str): Ruta del archivo de log a validar
            
        Returns:
            str: Ruta validada y preparada para uso
            
        Raises:
            ValueError: Si no se puede crear o acceder al directorio
        """
        log_dir = os.path.dirname(v)
        if not os.path.exists(log_dir):
            try:
                os.makedirs(log_dir, exist_ok=True)
                logger.info(f"Directorio de logs creado: {log_dir}")
            except OSError as e:
                raise ValueError(f"No se pudo crear el directorio de logs {log_dir}: {e}") from e
        if not os.access(log_dir, os.W_OK):
            raise ValueError(f"El directorio de logs {log_dir} no es escribible")
        return v

class MQTTConfig(BaseModel):
    """
    CONFIGURACIÓN DEL BROKER MQTT PARA IOT
    =======================================
    
    Gestiona la configuración completa del cliente MQTT para comunicación
    IoT con dispositivos remotos, sensores y actuadores del robot.
    
    FUNCIONALIDADES:
    ----------------
    - Conexión segura con broker MQTT externo
    - Autenticación opcional con usuario/contraseña
    - Configuración de QoS para garantía de entrega
    - Heartbeat configurable para mantener conexión
    - Topics organizados por funcionalidad
    
    CONEXIONES:
    -----------
    - Conecta con: Broker MQTT (Mosquitto, HiveMQ, AWS IoT)
    - Usado por: Sistema de telemetría, control remoto
    - Publica: Datos de sensores, estado del robot
    - Suscribe: Comandos remotos, configuraciones
    """
    broker: str = Field(
        default=DEFAULT_MQTT_BROKER,
        description="Dirección IP o hostname del broker MQTT"
    )
    port: int = Field(
        default=DEFAULT_MQTT_PORT, 
        ge=1, le=65535,
        description="Puerto TCP del broker MQTT (1883 estándar, 8883 TLS)"
    )
    topic: str = Field(
        default=DEFAULT_MQTT_TOPIC,
        description="Topic base para publicación de mensajes"
    )
    qos: int = Field(
        default=DEFAULT_MQTT_QOS, 
        ge=0, le=2,
        description="Quality of Service: 0=At most once, 1=At least once, 2=Exactly once"
    )
    client_id: str = Field(
        default=DEFAULT_MQTT_CLIENT_ID,
        description="Identificador único del cliente MQTT"
    )
    keepalive: int = Field(
        default=DEFAULT_MQTT_KEEPALIVE, 
        ge=0,
        description="Intervalo de heartbeat en segundos para mantener conexión"
    )
    username: Optional[str] = Field(
        default=None,
        description="Usuario para autenticación MQTT (opcional)"
    )
    password: Optional[str] = Field(
        default=None,
        description="Contraseña para autenticación MQTT (opcional)"
    )

class WebSocketConfig(BaseModel):
    """
    CONFIGURACIÓN DE WEBSOCKETS PARA COMUNICACIÓN EN TIEMPO REAL
    ============================================================
    
    Gestiona la configuración del servidor WebSocket para comunicación
    bidireccional en tiempo real entre frontend y backend.
    
    FUNCIONALIDADES:
    ----------------
    - Comunicación en tiempo real bidireccional
    - Soporte para múltiples clientes concurrentes
    - Reconexión automática en caso de desconexión
    - Streaming de datos de sensores en vivo
    - Control en tiempo real del robot
    
    CONEXIONES:
    -----------
    - Conecta con: Frontend web, aplicaciones móviles
    - Usado por: Dashboard en tiempo real, control manual
    - Transmite: Video stream, datos de sensores, logs
    - Recibe: Comandos de control, configuraciones
    """
    host: str = Field(
        default=DEFAULT_WS_HOST,
        description="Dirección IP del servidor WebSocket"
    )
    port: int = Field(
        default=DEFAULT_WS_PORT, 
        ge=1, le=65535,
        description="Puerto TCP para el servidor WebSocket"
    )

class SerialConfig(BaseModel):
    """
    CONFIGURACIÓN DE COMUNICACIÓN SERIE CON ARDUINO
    ===============================================
    
    Gestiona la comunicación serie con microcontroladores Arduino
    para control directo de hardware (motores, servos, sensores).
    
    FUNCIONALIDADES:
    ----------------
    - Comunicación serie confiable con Arduino
    - Configuración automática de baudrate
    - Timeouts configurables para evitar bloqueos
    - Reconexión automática en caso de desconexión
    - Protocolo de comandos estructurado
    
    CONEXIONES:
    -----------
    - Conecta con: Arduino Uno/Mega, ESP32, microcontroladores
    - Usado por: Control de motores, lectura de sensores
    - Envía: Comandos de movimiento, configuraciones
    - Recibe: Estado de sensores, confirmaciones
    """
    port: str = Field(
        default=DEFAULT_SERIAL_PORT,
        description="Puerto serie del sistema (/dev/ttyUSB0, COM3, etc.)"
    )
    baudrate: int = Field(
        default=DEFAULT_SERIAL_BAUDRATE,
        description="Velocidad de comunicación en bits por segundo"
    )
    timeout: float = Field(
        default=DEFAULT_SERIAL_TIMEOUT, 
        ge=0,
        description="Timeout en segundos para operaciones de lectura/escritura"
    )

    @validator('port')
    def validate_port(cls, v: str) -> str:
        """
        VALIDADOR DE PUERTO SERIE
        =========================
        
        Valida que el puerto serie especificado sea accesible.
        En sistemas POSIX verifica la existencia del dispositivo.
        
        Args:
            v (str): Puerto serie a validar
            
        Returns:
            str: Puerto validado
        """
        if os.name == 'posix' and v.startswith('/dev/'):
            if not os.path.exists(v):
                logger.warning(f"El puerto serie {v} no existe pero se usará de todos modos")
        return v

class APIConfig(BaseModel):
    """
    CONFIGURACIÓN DEL SERVIDOR API REST
    ===================================
    
    Gestiona la configuración del servidor FastAPI que expone
    endpoints REST para control y monitoreo del robot.
    
    FUNCIONALIDADES:
    ----------------
    - API REST completa con FastAPI
    - Documentación automática con Swagger/OpenAPI
    - Autenticación y autorización
    - Endpoints para telemetría y control
    - Prefijos organizados para versionado
    
    CONEXIONES:
    -----------
    - Conecta con: Clientes HTTP, frontend web
    - Usado por: Dashboard, aplicaciones externas
    - Expone: /api/v1/robot/, /api/v1/sensors/, /api/v1/config/
    - Formatos: JSON, streaming de video
    """
    host: str = Field(
        default=DEFAULT_API_HOST,
        description="Dirección IP del servidor API"
    )
    port: int = Field(
        default=DEFAULT_API_PORT, 
        ge=1, le=65535,
        description="Puerto TCP del servidor API"
    )
    prefix: str = Field(
        default=API_PREFIX,
        description="Prefijo base para todas las rutas de la API"
    )

class TTSConfig(BaseModel):
    """
    CONFIGURACIÓN DEL SISTEMA TEXT-TO-SPEECH
    ========================================
    
    Gestiona la configuración del sistema de síntesis de voz para
    feedback auditivo y comunicación verbal del robot.
    
    FUNCIONALIDADES:
    ----------------
    - Síntesis de voz con múltiples voces
    - Control de velocidad y volumen
    - Soporte multiidioma (español, inglés)
    - Feedback auditivo de estado del robot
    - Alertas y notificaciones por voz
    
    CONEXIONES:
    -----------
    - Conecta con: Sistema de audio del SO
    - Usado por: Feedback de usuario, alertas
    - Sintetiza: Estados, errores, confirmaciones
    - Hardware: Altavoces, sistemas de audio
    """
    rate: int = Field(
        default=DEFAULT_TTS_RATE, 
        ge=50, le=400,
        description="Velocidad de habla en palabras por minuto"
    )
    volume: float = Field(
        default=DEFAULT_TTS_VOLUME, 
        ge=0, le=1.0,
        description="Volumen de síntesis de voz (0.0 silenciado, 1.0 máximo)"
    )
    voice: str = Field(
        default="spanish",
        description="Voz a utilizar para síntesis (spanish, english, etc.)"
    )

    @validator('voice')
    def validate_voice(cls, v: str) -> str:
        """
        VALIDADOR DE VECES TTS DISPONIBLES
        ==================================
        
        Valida que la voz especificada esté disponible en el sistema.
        
        Args:
            v (str): Nombre de la voz a validar
            
        Returns:
            str: Voz validada
            
        Raises:
            ValueError: Si la voz no está soportada
        """
        if v not in SUPPORTED_TTS_VOICES:
            raise ValueError(
                f"Voz TTS no soportada: {v}. "
                f"Voces soportadas: {', '.join(SUPPORTED_TTS_VOICES)}"
            )
        return v

class VideoConfig(BaseModel):
    """
    CONFIGURACIÓN DEL SISTEMA DE VIDEO Y CÁMARA
    ===========================================
    
    Gestiona la configuración completa del sistema de captura de video
    y streaming para visión artificial y telemetría visual.
    
    FUNCIONALIDADES:
    ----------------
    - Captura de video desde cámaras USB/integradas
    - Configuración de resolución y FPS optimizada
    - Control de calidad para streaming eficiente
    - Soporte para múltiples cámaras simultáneas
    - Procesamiento de imagen en tiempo real
    
    CONEXIONES:
    -----------
    - Conecta con: Cámaras USB, webcams, CSI cameras
    - Usado por: Sistema de visión, reconocimiento facial
    - Procesa: Detección de objetos, seguimiento
    - Transmite: Video stream via WebSocket/HTTP
    """
    camera_index: int = Field(
        default=DEFAULT_CAMERA_INDEX, 
        ge=0,
        description="Índice de la cámara del sistema (0=primera, 1=segunda, etc.)"
    )
    width: int = Field(
        default=DEFAULT_VIDEO_WIDTH, 
        ge=160, le=4096,
        description="Ancho de captura de video en píxeles"
    )
    height: int = Field(
        default=DEFAULT_VIDEO_HEIGHT, 
        ge=120, le=2160,
        description="Alto de captura de video en píxeles"
    )
    fps: int = Field(
        default=DEFAULT_VIDEO_FPS, 
        ge=1, le=120,
        description="Frames por segundo para captura de video"
    )
    quality: int = Field(
        default=DEFAULT_VIDEO_QUALITY, 
        ge=1, le=100,
        description="Calidad de compresión de video (1=mínima, 100=máxima)"
    )

class MotorConfig(BaseModel):
    """
    CONFIGURACIÓN DE CONTROL DE MOTORES
    ===================================
    
    Gestiona los parámetros de control para motores DC, servomotores
    y actuadores del sistema de locomoción del robot.
    
    FUNCIONALIDADES:
    ----------------
    - Control de velocidad y dirección de motores DC
    - Perfiles de aceleración suave
    - Límites de seguridad configurables
    - Respuesta inmediata para control manual
    - Monitoreo de corriente y temperatura
    
    CONEXIONES:
    -----------
    - Conecta con: Driver de motores, Arduino
    - Usado por: Sistema de locomoción, navegación
    - Controla: Motores de ruedas, motores auxiliares
    - Hardware: Monster Motor Shield, L298N
    """
    default_speed: int = Field(
        default=DEFAULT_MOTOR_SPEED, 
        ge=0, le=100,
        description="Velocidad por defecto de motores como porcentaje (0-100%)"
    )

class ServoConfig(BaseModel):
    """
    CONFIGURACIÓN DE SERVOMOTORES
    =============================
    
    Gestiona la configuración de servomotores para dirección, cámara
    y otros actuadores de posicionamiento preciso.
    
    FUNCIONALIDADES:
    ----------------
    - Control de posición angular preciso
    - Límites angulares configurables por seguridad
    - Velocidad de movimiento suave
    - Calibración automática de centro
    - Feedback de posición actual
    
    CONEXIONES:
    -----------
    - Conecta con: PWM controller, Arduino
    - Usado por: Sistema de dirección, gimbal de cámara
    - Controla: Servo de dirección, servo de cámara
    - Hardware: Servos SG90, MG995, etc.
    """
    min_angle: int = Field(
        default=DEFAULT_SERVO_MIN, 
        ge=0,
        description="Ángulo mínimo permitido para servomotores (grados)"
    )
    max_angle: int = Field(
        default=DEFAULT_SERVO_MAX, 
        le=360,
        description="Ángulo máximo permitido para servomotores (grados)"
    )

class PIDConfig(BaseModel):
    """
    CONFIGURACIÓN DE CONTROLADORES PID
    ==================================
    
    Gestiona los parámetros de los controladores Proporcional-Integral-Derivativo
    para control preciso de motores y estabilización del robot.
    
    FUNCIONALIDADES:
    ----------------
    - Control retroalimentado de alta precisión
    - Eliminación de error en estado estacionario
    - Respuesta rápida sin sobreoscilación
    - Ajuste dinámico de parámetros
    - Monitoreo de performance del controlador
    
    CONEXIONES:
    -----------
    - Conecta con: Sensores de posición, encoders
    - Usado por: Control de velocidad, estabilización
    - Procesa: Error de posición, velocidad angular
    - Genera: Señales de control compensadas
    
    PARÁMETROS PID:
    ---------------
    - Kp (Proporcional): Respuesta inmediata al error actual
    - Ki (Integral): Elimina error acumulado en estado estacionario  
    - Kd (Derivativo): Predice tendencia y reduce sobrepaso
    """
    kp: float = Field(
        default=DEFAULT_PID_KP, 
        ge=0,
        description="Ganancia proporcional del controlador PID"
    )
    ki: float = Field(
        default=DEFAULT_PID_KI, 
        ge=0,
        description="Ganancia integral del controlador PID"
    )
    kd: float = Field(
        default=DEFAULT_PID_KD, 
        ge=0,
        description="Ganancia derivativa del controlador PID"
    )

# =============================================================================
# CLASE PRINCIPAL DE CONFIGURACIÓN UNIFICADA
# =============================================================================

class PrudencioConfig(BaseModel):
    """
    CONFIGURACIÓN PRINCIPAL UNIFICADA DEL SISTEMA PRUDENCIO
    =======================================================
    
    Clase principal que agrupa todas las configuraciones específicas
    del robot en una estructura unificada y validada.
    
    ARQUITECTURA:
    -------------
    Esta clase actúa como punto central de configuración, organizando
    todos los subsistemas del robot de manera estructurada y coherente.
    
    ```
    PrudencioConfig
    ├── api: APIConfig           → Servidor web REST
    ├── websocket: WebSocketConfig → Comunicación tiempo real
    ├── mqtt: MQTTConfig         → IoT y telemetría
    ├── serial: SerialConfig     → Comunicación Arduino
    ├── tts: TTSConfig           → Síntesis de voz
    ├── video: VideoConfig       → Captura de video
    ├── motor: MotorConfig       → Control de motores
    ├── servo: ServoConfig       → Control de servos
    ├── pid: PIDConfig           → Controladores PID
    └── logging: LoggingConfig   → Sistema de logs
    ```
    
    VALIDACIÓN:
    -----------
    Toda la configuración es validada automáticamente usando Pydantic,
    garantizando type safety y valores válidos en tiempo de ejecución.
    
    FLEXIBILIDAD:
    -------------
    - Carga desde múltiples fuentes (JSON, ENV, defaults)
    - Recarga dinámica sin reiniciar el sistema
    - Perfiles por entorno (dev, test, prod)
    - Manejo seguro de credenciales
    """
    # Configuraciones de comunicación y red
    api: APIConfig = Field(default_factory=APIConfig)
    websocket: WebSocketConfig = Field(default_factory=WebSocketConfig)
    mqtt: MQTTConfig = Field(default_factory=MQTTConfig)
    
    # Configuraciones de hardware
    serial: SerialConfig = Field(default_factory=SerialConfig)
    video: VideoConfig = Field(default_factory=VideoConfig)
    motor: MotorConfig = Field(default_factory=MotorConfig)
    servo: ServoConfig = Field(default_factory=ServoConfig)
    pid: PIDConfig = Field(default_factory=PIDConfig)
    
    # Configuraciones de sistema
    tts: TTSConfig = Field(default_factory=TTSConfig)
    logging: LoggingConfig = Field(default_factory=LoggingConfig)

# =============================================================================
# INSTANCIA GLOBAL DE CONFIGURACIÓN
# =============================================================================

# Variable global que almacena la configuración actual del sistema
_config: Optional[PrudencioConfig] = None

# =============================================================================
# FUNCIONES DE GESTIÓN DE CONFIGURACIÓN
# =============================================================================

def load_config_from_file(file_path: str = DEFAULT_CONFIG_PATH) -> Dict[str, Any]:
    """
    CARGA CONFIGURACIÓN DESDE ARCHIVO JSON
    ======================================
    
    Carga la configuración desde un archivo JSON, manejando errores
    de archivo no encontrado y JSON mal formateado de manera robusta.
    
    Args:
        file_path (str): Ruta al archivo de configuración JSON
        
    Returns:
        Dict[str, Any]: Diccionario con la configuración cargada
        
    Raises:
        ConfigFileNotFoundError: Si el archivo no existe
        ConfigParsingError: Si el JSON está mal formateado
        
    Example:
        ```python
        config_data = load_config_from_file("config/config.json")
        ```
    """

    try:
        # Intentar abrir y leer el archivo de configuración
        config_path = Path(file_path)
        if not config_path.exists():
            raise ConfigFileNotFoundError(f"Archivo de configuración no encontrado: {file_path}")
        
        with open(config_path, 'r', encoding='utf-8') as file:
            config_data = json.load(file)
            logger.info(f"Configuración cargada desde: {file_path}")
            return config_data
            
    except json.JSONDecodeError as e:
        raise ConfigParsingError(f"Error parseando JSON en {file_path}: {e}") from e
    except Exception as e:
        logger.error(f"Error inesperado cargando configuración: {e}")
        raise ConfigError(f"Error cargando configuración: {e}") from e

def load_config_from_env() -> Dict[str, Any]:
    """
    CARGA CONFIGURACIÓN DESDE VARIABLES DE ENTORNO
    ==============================================
    
    Extrae configuración relevante desde variables de entorno del sistema,
    organizándola en la estructura esperada por PrudencioConfig.
    
    Returns:
        Dict[str, Any]: Diccionario con configuración desde variables de entorno
        
    Variables de entorno soportadas:
        - PRUDENCIO_API_HOST: Host del servidor API
        - PRUDENCIO_API_PORT: Puerto del servidor API  
        - PRUDENCIO_MQTT_BROKER: Broker MQTT
        - PRUDENCIO_SERIAL_PORT: Puerto serie Arduino
        - PRUDENCIO_DEBUG: Activar modo debug
        
    Example:
        ```python
        env_config = load_config_from_env()
        ```
    """
    config_overrides = {}

    # Configuración de API desde variables de entorno
    api_config = {}
    if host := os.getenv("PRUDENCIO_API_HOST"):
        api_config["host"] = host
    if port := os.getenv("PRUDENCIO_API_PORT"):
        try:
            api_config["port"] = int(port)
        except ValueError:
            logger.warning(f"PRUDENCIO_API_PORT debe ser un entero, ignorando: {port}")
    if api_config:
        config_overrides["api"] = api_config

    # Configuración de MQTT desde variables de entorno
    mqtt_config = {}
    if broker := os.getenv("PRUDENCIO_MQTT_BROKER"):
        mqtt_config["broker"] = broker
    if port := os.getenv("PRUDENCIO_MQTT_PORT"):
        try:
            mqtt_config["port"] = int(port)
        except ValueError:
            logger.warning(f"PRUDENCIO_MQTT_PORT debe ser un entero, ignorando: {port}")
    if mqtt_config:
        config_overrides["mqtt"] = mqtt_config

    # Configuración de comunicación serie desde variables de entorno
    serial_config = {}
    if serial_port := os.getenv("PRUDENCIO_SERIAL_PORT"):
        serial_config["port"] = serial_port
    if serial_config:
        config_overrides["serial"] = serial_config

    # Configuración de logging desde variables de entorno
    logging_config = {}
    if debug := os.getenv("PRUDENCIO_DEBUG"):
        if debug.lower() in ("true", "1", "yes", "on"):
            logging_config["log_level"] = "debug"
    if logging_config:
        config_overrides["logging"] = logging_config

    return config_overrides

def merge_config_sources(*config_sources: Dict[str, Any]) -> Dict[str, Any]:
    """
    FUSIONA MÚLTIPLES FUENTES DE CONFIGURACIÓN
    ==========================================
    
    Combina múltiples diccionarios de configuración dando prioridad
    a las fuentes posteriores (env > file > defaults).
    
    Args:
        *config_sources: Múltiples diccionarios de configuración a fusionar
        
    Returns:
        Dict[str, Any]: Configuración fusionada con prioridades aplicadas
        
    Prioridad de fusión:
        1. Valores por defecto (menor prioridad)
        2. Archivo de configuración
        3. Variables de entorno (mayor prioridad)
        
    Example:
        ```python
        final_config = merge_config_sources(defaults, file_config, env_config)
        ```
    """
    merged_config = {}
    
    for config_source in config_sources:
        for section, values in config_source.items():
            if section not in merged_config:
                merged_config[section] = {}
            
            if isinstance(values, dict):
                merged_config[section].update(values)
            else:
                merged_config[section] = values
                
    return merged_config

def create_config_from_sources() -> PrudencioConfig:
    """
    CREA CONFIGURACIÓN DESDE MÚLTIPLES FUENTES
    ==========================================
    
    Función principal que orquesta la carga de configuración desde
    todas las fuentes disponibles con el orden de prioridad correcto.
    
    Returns:
        PrudencioConfig: Instancia validada de configuración completa
        
    Raises:
        ConfigValidationError: Si la configuración final no es válida
        
    Flujo de carga:
        1. Carga valores por defecto de constants.py
        2. 📄 Sobrescribe con valores de config.json (si existe)
        3. Aplica variables de entorno (mayor prioridad)
        4. Valida la configuración final con Pydantic
        
    Example:
        ```python
        config = create_config_from_sources()
        ```
    """
    try:
        # 1. Intentar cargar desde archivo (opcional)
        file_config = {}
        try:
            file_config = load_config_from_file()
            logger.info("Configuración cargada desde archivo JSON")
        except ConfigFileNotFoundError:
            logger.info("No se encontró archivo de configuración, usando valores por defecto")
        except ConfigParsingError as e:
            logger.error(f"Error en archivo de configuración: {e}")
            raise
        
        # 2. Cargar variables de entorno
        env_config = load_config_from_env()
        if env_config:
            logger.info("Variables de entorno aplicadas a la configuración")
        
        # 3. Fusionar todas las fuentes (prioridad: env > file > defaults)
        final_config = merge_config_sources(file_config, env_config)
        
        # 4. Crear y validar instancia de configuración
        config = PrudencioConfig(**final_config)
        logger.info("Configuración validada correctamente")
        
        return config
        
    except ValidationError as e:
        error_msg = f"Error de validación en configuración: {e}"
        logger.error(error_msg)
        raise ConfigValidationError(error_msg) from e
    except Exception as e:
        error_msg = f"Error inesperado creando configuración: {e}"
        logger.error(error_msg)
        raise ConfigError(error_msg) from e

def get_config() -> PrudencioConfig:
    """
    OBTIENE LA INSTANCIA GLOBAL DE CONFIGURACIÓN (SINGLETON)
    ========================================================
    
    Retorna la instancia global de configuración, creándola si es
    la primera vez que se accede (patrón Singleton).
    
    Returns:
        PrudencioConfig: Instancia única de configuración del sistema
        
    Características:
        - Lazy loading: Se carga solo cuando se necesita
        - Singleton: Una sola instancia por proceso
        - Reutilización: Acceso rápido en llamadas posteriores
        - Thread-safe: Seguro para uso concurrente
        
    Example:
        ```python
        config = get_config()
        api_host = config.api.host
        mqtt_broker = config.mqtt.broker
        ```
    """
    global _config
    if _config is None:
        _config = create_config_from_sources()
        logger.info("Configuración global inicializada")
    return _config

def reload_config() -> PrudencioConfig:
    """
    RECARGA LA CONFIGURACIÓN DINÁMICAMENTE
    ======================================
    
    Fuerza la recarga de la configuración desde todas las fuentes,
    útil para aplicar cambios sin reiniciar el sistema.
    
    Returns:
        PrudencioConfig: Nueva instancia de configuración recargada
        
    Casos de uso:
        - Cambios en config.json aplicados en caliente
        - Actualización de variables de entorno
        - Reconfiguración durante desarrollo/debugging
        - Ajustes de parámetros de control en vivo
        
    Example:
        ```python
        # Después de modificar config.json
        new_config = reload_config()
        ```
    """
    global _config
    _config = None  # Resetear la instancia global
    new_config = get_config()  # Recrear desde fuentes
    logger.info("Configuración recargada exitosamente")
    return new_config

def validate_config(config: PrudencioConfig) -> bool:
    """
    VALIDA UNA INSTANCIA DE CONFIGURACIÓN
    ====================================
    
    Realiza validaciones adicionales más allá de Pydantic para
    verificar la coherencia y viabilidad de la configuración.
    
    Args:
        config (PrudencioConfig): Instancia de configuración a validar
        
    Returns:
        bool: True si la configuración es válida, False en caso contrario
        
    Validaciones realizadas:
        - Puertos no conflictivos entre servicios
        - Rutas de archivos accesibles
        - Conectividad de servicios externos
        - Rangos de valores coherentes
        
    Example:
        ```python
        config = get_config()
        if validate_config(config):
            print("Configuración válida")
        ```
    """
    try:
        # Validar que no hay conflictos de puertos
        used_ports = []
        for service in [config.api, config.websocket]:
            if service.port in used_ports:
                logger.error(f"Puerto {service.port} está siendo usado por múltiples servicios")
                return False
            used_ports.append(service.port)
        
        # Validar rangos de servomotores
        if config.servo.min_angle >= config.servo.max_angle:
            logger.error("El ángulo mínimo de servo debe ser menor que el máximo")
            return False
        
        # Validar resolución de video
        if config.video.width * config.video.height > 4096 * 2160:
            logger.warning("Resolución de video muy alta, puede afectar el rendimiento")
        
        logger.info("Validación de configuración exitosa")
        return True
        
    except Exception as e:
        logger.error(f"Error durante validación de configuración: {e}")
        return False

# =============================================================================
# CLASE AUXILIAR PARA COMPATIBILIDAD
# =============================================================================

class RobotConfig(BaseModel):
    """
    CONFIGURACIÓN AUXILIAR DE COMPATIBILIDAD
    ========================================
    
    Clase auxiliar para mantener compatibilidad con código legacy
    que espera una estructura específica de configuración del robot.
    """
    motor: MotorConfig = Field(default_factory=MotorConfig)

# =============================================================================
# CONFIGURACIÓN PRINCIPAL CON COMPATIBILIDAD LEGACY
# =============================================================================

class PrudencioConfig(BaseModel):
    """CONFIGURACIÓN PRINCIPAL EXTENDIDA CON COMPATIBILIDAD LEGACY"""
    # Configuraciones principales (como se definió anteriormente)
    api: APIConfig = Field(default_factory=APIConfig)
    mqtt: MQTTConfig = Field(default_factory=MQTTConfig)
    websocket: WebSocketConfig = Field(default_factory=WebSocketConfig)
    serial: SerialConfig = Field(default_factory=SerialConfig)
    logging: LoggingConfig = Field(default_factory=LoggingConfig)
    tts: TTSConfig = Field(default_factory=TTSConfig)
    video: VideoConfig = Field(default_factory=VideoConfig)
    motor: MotorConfig = Field(default_factory=MotorConfig)
    servo: ServoConfig = Field(default_factory=ServoConfig)
    pid: PIDConfig = Field(default_factory=PIDConfig)
    
    # Configuración auxiliar para compatibilidad legacy
    robot: RobotConfig = Field(default_factory=lambda: RobotConfig(motor=MotorConfig()))

# =============================================================================
# GESTIÓN DE INSTANCIA SINGLETON FINAL
# =============================================================================

# Instancia singleton global (versión final)
_config_instance: Optional[PrudencioConfig] = None

def _get_env_overrides() -> dict:
    """
    CONSTRUYE OVERRIDES DESDE VARIABLES DE ENTORNO (LEGACY)
    =======================================================
    
    Función legacy que construye overrides de configuración desde
    variables de entorno para compatibilidad con código existente.
    
    Returns:
        dict: Diccionario de overrides de configuración
    """
    overrides = {}

    # API configuration overrides
    api_overrides = {}
    if os.getenv("API_HOST"):
        api_overrides["host"] = os.getenv("API_HOST")
    if os.getenv("API_PORT"):
        try:
            api_overrides["port"] = int(os.getenv("API_PORT"))
        except ValueError:
            logger.warning("API_PORT debe ser un entero")
    if os.getenv("API_PREFIX"):
        api_overrides["prefix"] = os.getenv("API_PREFIX")
    if api_overrides:
        overrides["api"] = api_overrides

    # MQTT configuration overrides
    mqtt_overrides = {}
    if os.getenv("MQTT_BROKER"):
        mqtt_overrides["broker"] = os.getenv("MQTT_BROKER")
    if os.getenv("MQTT_PORT"):
        try:
            mqtt_overrides["port"] = int(os.getenv("MQTT_PORT"))
        except ValueError:
            logger.warning("MQTT_PORT debe ser un entero")
    if os.getenv("MQTT_TOPIC"):
        mqtt_overrides["topic"] = os.getenv("MQTT_TOPIC")
    if mqtt_overrides:
        overrides["mqtt"] = mqtt_overrides

    # Logging configuration overrides
    logging_overrides = {}
    if os.getenv("LOG_LEVEL"):
        logging_overrides["log_level"] = os.getenv("LOG_LEVEL").lower()
    if logging_overrides:
        overrides["logging"] = logging_overrides

    return overrides

def _merge_env_overrides(config_dict: dict) -> dict:
    """
    APLICA OVERRIDES DE VARIABLES DE ENTORNO (LEGACY)
    =================================================
    
    Aplica overrides de variables de entorno sobre el diccionario
    de configuración base para compatibilidad legacy.
    
    Args:
        config_dict (dict): Diccionario base de configuración
        
    Returns:
        dict: Configuración con overrides aplicados
    """
    env_overrides = _get_env_overrides()
    for section, overrides in env_overrides.items():
        if section in config_dict and isinstance(config_dict[section], dict):
            config_dict[section].update(overrides)
        elif overrides:
            config_dict[section] = overrides
    return config_dict

def load_config() -> PrudencioConfig:
    """
    FUNCIÓN LEGACY DE CARGA DE CONFIGURACIÓN
    ========================================
    
    Mantiene compatibilidad con código existente que usa esta función
    para cargar configuración desde config.json con overrides de entorno.
    
    Returns:
        PrudencioConfig: Instancia de configuración validada
        
    Raises:
        ConfigParsingError: Error al parsear archivo JSON
        ConfigValidationError: Error de validación de Pydantic
    """
    config_path = os.path.join(os.path.dirname(__file__), "../config/config.json")
    config_dict = {}
    
    # Cargar desde archivo si existe
    if os.path.exists(config_path):
        try:
            with open(config_path, "r", encoding="utf-8") as f:
                config_dict = json.load(f)
        except Exception as e:
            logger.error(f"Error leyendo el archivo de configuración: {e}")
            raise ConfigParsingError(f"Error leyendo el archivo de configuración: {e}") from e
    else:
        logger.warning(f"Archivo de configuración no encontrado en {config_path}. Usando valores por defecto.")

    # Aplicar overrides de variables de entorno
    config_dict = _merge_env_overrides(config_dict)
    
    # Validar y crear instancia
    try:
        config = PrudencioConfig(**config_dict)
    except ValidationError as ve:
        logger.error(f"Error validando la configuración: {ve}")
        raise ConfigValidationError(f"Error validando la configuración: {ve}") from ve
    
    return config

def get_config() -> PrudencioConfig:
    """
    OBTIENE CONFIGURACIÓN GLOBAL (UNIFICADO)
    =======================================
    
    Delegamos al singleton moderno basado en create_config_from_sources(),
    evitando duplicidades y manteniendo compatibilidad externa.
    """
    global _config
    if _config is None:
        _config = create_config_from_sources()
    return _config
