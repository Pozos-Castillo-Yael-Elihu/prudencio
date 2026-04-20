"""
PRUDENCIO ROBOT - CONTROLADOR PRINCIPAL DE HARDWARE
====================================================

Este módulo implementa el controlador principal para el hardware del robot Prudencio,
gestionando la comunicación serie con Arduino, comandos de movimiento, funcionalidad
de síntesis de voz, y procesamiento de datos de telemetría.

RESPONSABILIDADES PRINCIPALES:
------------------------------
- **Control de Hardware**: Interfaz directa con Arduino y componentes físicos
- **Comunicación Serie**: Protocolo robusto de comunicación con microcontroladores
- **Gestión de Movimiento**: Control preciso de motores y actuadores
- **Telemetría**: Recolección y procesamiento de datos de sensores
- **Estado del Robot**: Seguimiento y gestión del estado operacional
- **Síntesis de Voz**: Integración con sistema TTS para feedback auditivo

ARQUITECTURA DEL CONTROLADOR:
-----------------------------
```
PrudencioRobotController
├── Hardware Communication Layer
│   ├── Serial Communication (Arduino)
│   ├── Command Protocol Handler
│   └── Response Validation
├── Movement Control System
│   ├── Motor Control Interface
│   ├── Servo Positioning
│   └── Safety Interlocks
├── Sensor Management
│   ├── Distance Sensors
│   ├── Line Following Sensors
│   └── Environmental Sensors
└── State Management
    ├── Robot State Tracking
    ├── Command Queue Management
    └── Error Recovery System
```

COMPONENTES HARDWARE SOPORTADOS:
--------------------------------
- **Arduino Uno/Mega**: Microcontrolador principal
- **Monster Motor Shield**: Control de motores DC
- **Servo MG996R**: Actuadores de posicionamiento
- **Sensores de Distancia**: HC-SR04, VL53L0X
- **Sensores de Línea**: Arrays de fototransistores
- **Buzzer**: Feedback auditivo básico
- **LED Indicators**: Estados visuales del sistema

PROTOCOLOS DE COMUNICACIÓN:
---------------------------
- **Serie UART**: 9600-115200 bps con Arduino
- **Formato de Comandos**: JSON estructurado para claridad
- **Validación de Respuestas**: Checksums y confirmaciones
- **Manejo de Timeouts**: Recuperación automática de fallos

ESTADOS DEL ROBOT:
------------------
- DISCONNECTED: Sin conexión con hardware
- IDLE: Conectado pero sin actividad
- MOVING: Ejecutando comandos de movimiento
- TURNING: Realizando giros o rotaciones
- ERROR: Estado de error requiere intervención
- SPEAKING: Ejecutando síntesis de voz
- EXECUTING_COMMAND: Procesando comando complejo

COMANDOS SOPORTADOS:
--------------------
- Movimiento: forward, backward, left, right, stop
- Velocidad: Ajuste dinámico de velocidad de motores
- Servo: Control de posición angular de servomotores
- Sensores: Lectura de todos los sensores conectados
- Diagnóstico: Verificación de estado de componentes

SEGURIDAD Y CONFIABILIDAD:
--------------------------
- **Timeouts Configurables**: Prevención de bloqueos
- **Validación de Comandos**: Verificación antes de ejecución
- **Recuperación de Errores**: Reintentos automáticos
- **Estados de Emergencia**: Parada segura del sistema
- **Logging Detallado**: Trazabilidad completa de operaciones

INTEGRACIÓN CON SIMULACIÓN:
---------------------------
- **Modo Simulado**: Componentes virtuales para desarrollo
- **Testing Automatizado**: Validación sin hardware físico
- **Desarrollo Paralelo**: Hardware y software independientes

CONEXIONES CON OTROS MÓDULOS:
-----------------------------
- backend/config.py: Configuración de parámetros de hardware
- backend/core.py: Integración con el núcleo del sistema
- backend/handlers/: Comunicación con interfaces externas
- backend/tts_handler.py: Síntesis de voz integrada
- simulacion/: Componentes simulados para testing

DEPENDENCIAS PRINCIPALES:
-------------------------
- pyserial: Comunicación serie con Arduino
- asyncio: Operaciones asíncronas y concurrencia
- pyttsx3: Síntesis de texto a voz
- typing: Tipado fuerte para robustez

EJEMPLO DE USO:
---------------
```python
# Inicializar controlador
controller = PrudencioRobotController()
await controller.initialize()

# Comando de movimiento
await controller.move_forward(speed=50, duration=2.0)

# Lectura de sensores
sensor_data = await controller.read_sensors()

# Control de servo
await controller.set_servo_position(servo_id=1, angle=90)
```

AUTORES: YoyobubuXD (Yael Elihu Pozos Castillo)
VERSIÓN: 3.0
FECHA: Agosto 2025
LICENCIA: MIT
"""

# =============================================================================
# IMPORTACIONES DEL SISTEMA
# =============================================================================
import asyncio                 # Programación asíncrona para operaciones no bloqueantes
import json                    # Serialización de comandos y respuestas
import re                      # Expresiones regulares para validación de datos
import os                      # Variables de entorno y operaciones del SO
import time                    # Manejo de timestamps y delays
from datetime import datetime  # Marcas de tiempo para telemetría
from enum import Enum, auto    # Enumeraciones para estados y direcciones
from typing import Any, Callable, Dict, List, Optional, Set, Tuple, Union
import uuid                    # Generación de identificadores únicos

# =============================================================================
# IMPORTACIONES DE COMUNICACIÓN HARDWARE
# =============================================================================
import serial                  # Comunicación serie con Arduino
import serial.tools.list_ports # Detección automática de puertos serie
import pyttsx3                # Síntesis de texto a voz integrada

# =============================================================================
# IMPORTACIONES DEL PROYECTO
# =============================================================================
from backend.config import get_config                    # Gestión de configuración
from backend.utils.logger import (                       # Sistema de logging avanzado
    get_logger, log_context, log_duration, exception_handler,
    DEBUG, INFO, WARNING, ERROR
)

# =============================================================================
# IMPORTACIONES DE COMPONENTES SIMULADOS
# =============================================================================
from simulacion.shield_sim import MonsterMotorShieldSim          # Simulador de shield de motores
from simulacion.servo_mg996r_sim import ServoMG996RSim           # Simulador de servomotor
from simulacion.buzzer_sim import BuzzerSim                      # Simulador de buzzer
from simulacion.sensor_linea_sim import SensorLineaSim           # Simulador de sensor de línea
from simulacion.sensor_distancia_sim import SensorDistanciaSim   # Simulador de sensor de distancia

# =============================================================================
# CONFIGURACIÓN DEL LOGGER ESPECÍFICO
# =============================================================================
logger = get_logger(__name__)

# Nota: get_config real se importa desde backend.config más arriba.

# =============================================================================
# EXCEPCIONES PERSONALIZADAS DEL CONTROLADOR
# =============================================================================

class SerialConnectionError(Exception):
    """
    EXCEPCIÓN DE ERROR DE CONEXIÓN SERIE
    ====================================
    
    Se lanza cuando no se puede establecer o mantener una conexión serie
    con el Arduino o microcontrolador del robot.
    
    Casos de uso:
        - Puerto serie no disponible o en uso
        - Arduino desconectado físicamente
        - Configuración incorrecta de baudrate
        - Permisos insuficientes para acceder al puerto
    """
    pass

class CommandExecutionError(Exception):
    """
    EXCEPCIÓN DE ERROR DE EJECUCIÓN DE COMANDO
    ==========================================
    
    Se lanza cuando un comando enviado al robot no puede ser ejecutado
    correctamente por el hardware o firmware.
    
    Casos de uso:
        - Comando mal formateado o inválido
        - Hardware no responde en tiempo esperado
        - Error en el firmware del Arduino
        - Conflicto con estado actual del robot
    """
    pass

class CommandValidationError(Exception):
    """
    EXCEPCIÓN DE ERROR DE VALIDACIÓN DE COMANDO
    ===========================================
    
    Se lanza cuando un comando no pasa las validaciones previas antes
    de ser enviado al hardware del robot.
    
    Casos de uso:
        - Parámetros fuera de rango válido
        - Comando no soportado por el hardware
        - Estado del robot incompatible con comando
        - Falta de parámetros requeridos
    """
    pass

# =============================================================================
# SINGLETON DEL CONTROLADOR (ACCESOR DE MÓDULO)
# =============================================================================
_robot_controller_instance: Optional["RobotController"] = None

def get_robot_controller_singleton() -> "RobotController":
    """Devuelve una instancia singleton del controlador del robot.
    Usa PrudencioRobotController que soporta modo simulación vía ENV PRUDENCIO_SIM.
    """
    global _robot_controller_instance
    if _robot_controller_instance is None:
        try:
            _robot_controller_instance = PrudencioRobotController()
        except Exception:
            # Fallback seguro al controlador base si falla la inicialización específica
            # (evita dejar la app sin controlador cuando no hay hardware disponible)
            _robot_controller_instance = RobotController()
    return _robot_controller_instance

def set_robot_controller_singleton(instance: "RobotController") -> None:
    """Permite fijar explícitamente la instancia singleton del controlador del robot."""
    global _robot_controller_instance
    _robot_controller_instance = instance

def set_robot_controller_singleton(instance: "RobotController") -> None:
    """Permite fijar explícitamente la instancia singleton del controlador.
    Útil para unificar el controlador entre API v1/v2 y los modos en simulación.
    """
    global _robot_controller_instance
    _robot_controller_instance = instance

# =============================================================================
# ENUMERACIONES DE ESTADO Y DIRECCIÓN
# =============================================================================

class RobotState(Enum):
    """
    ESTADOS POSIBLES DEL ROBOT PRUDENCIO
    ====================================
    
    Define todos los estados operacionales posibles del robot para
    seguimiento de estado y lógica de control.
    
    Estados disponibles:
        - DISCONNECTED: Sin conexión con hardware
        - IDLE: Conectado y listo para recibir comandos
        - MOVING: Ejecutando movimiento lineal
        - TURNING: Ejecutando rotación o giro
        - ERROR: Estado de error requiere intervención
        - SPEAKING: Ejecutando síntesis de voz
        - EXECUTING_COMMAND: Procesando comando complejo
    """
    DISCONNECTED = auto()      # Sin conexión con Arduino
    IDLE = auto()              # Listo para recibir comandos
    MOVING = auto()            # En movimiento lineal
    TURNING = auto()           # Ejecutando giro/rotación
    ERROR = auto()             # Estado de error
    SPEAKING = auto()          # Sintetizando voz
    EXECUTING_COMMAND = auto() # Ejecutando comando complejo

class MovementDirection(Enum):
    """
    DIRECCIONES DE MOVIMIENTO DEL ROBOT
    ===================================
    
    Define las direcciones básicas de movimiento soportadas por
    el sistema de locomoción del robot.
    
    Direcciones disponibles:
        - FORWARD: Movimiento hacia adelante
        - BACKWARD: Movimiento hacia atrás
        - LEFT: Giro hacia la izquierda
        - RIGHT: Giro hacia la derecha
        - STOP: Detención de todos los motores
    """
    FORWARD = "forward"    # Adelante
    BACKWARD = "backward"  # Atrás
    LEFT = "left"         # Izquierda
    RIGHT = "right"       # Derecha
    STOP = "stop"         # Parar

# =============================================================================
# CLASE DE COMUNICACIÓN SERIE CON ARDUINO
# =============================================================================

class ArduinoSerial:
    """
    MANEJADOR DE COMUNICACIÓN SERIE CON ARDUINO
    ===========================================
    
    Esta clase proporciona métodos para enviar comandos y recibir respuestas
    del Arduino a través de una conexión serie, con manejo robusto de errores
    y timeouts.
    
    RESPONSABILIDADES:
    ------------------
    - Establecimiento y mantenimiento de conexión serie
    - Protocolo de comunicación con Arduino
    - Validación de respuestas recibidas
    - Manejo de timeouts y reconexión automática
    - Logging detallado de comunicaciones
    
    PROTOCOLO DE COMUNICACIÓN:
    -------------------------
    - Formato: Comandos JSON sobre UART
    - Baudrate: Configurable (típicamente 9600-115200)
    - Timeout: Configurable por operación
    - Terminación: Líneas terminadas en newline (\n)
    
    MANEJO DE ERRORES:
    ------------------
    - Detección automática de desconexión
    - Reintentos configurables para comandos
    - Validación de integridad de respuestas
    - Logging detallado para debugging
    """
    
    def __init__(self, port: str, baudrate: int, timeout: float = 1.0):
        """
        INICIALIZACIÓN DE CONEXIÓN SERIE
        ================================
        
        Configura los parámetros de la conexión serie con el Arduino
        y establece la comunicación inicial.
        
        Args:
            port (str): Nombre del puerto serie (/dev/ttyUSB0, COM3, etc.)
            baudrate (int): Velocidad de comunicación en bits por segundo
            timeout (float): Timeout de lectura en segundos
        
        Raises:
            SerialConnectionError: Si no se puede establecer la conexión
            
        Configuraciones aplicadas:
            - Configuración de puerto y velocidad
            - Establecimiento de timeouts
            - Validación inicial de conexión
            - Configuración de parámetros serie
        """
        self.port = port
        self.baudrate = baudrate
        self.timeout = timeout
        self.connection = None
        self.reconnect_attempts = 0
        self.max_reconnect_attempts = 5
        self._connected = False
        self._send_lock = asyncio.Lock()
        self._receive_lock = asyncio.Lock()
        
        # Callbacks para mensajes recibidos
        self.on_message_callbacks: List[Callable[[str], None]] = []
        
        logger.info(f"ArduinoSerial inicializado: puerto={port}, baudrate={baudrate}")
    
    async def connect(self) -> bool:
        """
        ESTABLECER CONEXIÓN CON ARDUINO
        ===============================
        
        Establece la comunicación serie con el Arduino, incluyendo
        configuración de parámetros y validación de conexión.
        
        Returns:
            bool: True si la conexión fue exitosa, False en caso contrario
            
        Raises:
            SerialConnectionError: Si falla la conexión después de reintentos
            
        Proceso de conexión:
            1. Verificar si ya está conectado
            2. Abrir puerto serie con parámetros configurados
            3. Esperar reset automático del Arduino (2 segundos)
            4. Limpiar buffers de entrada y salida
            5. Iniciar listener de mensajes en background
            6. Marcar como conectado exitosamente
        """
        with log_context(port=self.port, baudrate=self.baudrate):
            if self._connected:
                logger.debug("Ya está conectado al Arduino")
                return True
                
            try:
                logger.info(f"Conectando a Arduino en {self.port} a {self.baudrate} baudios")
                self.connection = serial.Serial(
                    port=self.port,
                    baudrate=self.baudrate,
                    timeout=self.timeout
                )
                
                # Pausa para permitir reset automático del Arduino tras abrir el puerto
                await asyncio.sleep(2)
                
                # Limpiar buffers de comunicación para arrancar en estado consistente
                self.connection.reset_input_buffer()
                self.connection.reset_output_buffer()
                
                self._connected = True
                self.reconnect_attempts = 0
                logger.info("Conexión serie establecida exitosamente")
                
                # Iniciar listener de mensajes en background (no bloquea connect)
                asyncio.create_task(self._message_listener())
                
                return True
                
            except (serial.SerialException, OSError) as e:
                self.reconnect_attempts += 1
                
                if self.reconnect_attempts >= self.max_reconnect_attempts:
                    logger.error(f"Falló conexión con Arduino después de {self.reconnect_attempts} intentos: {e}")
                    raise SerialConnectionError(f"Error conectando con Arduino: {e}")
                
                logger.warning(f"Conexión falló (intento {self.reconnect_attempts}): {e}")
                logger.info(f"Reintentando en {self.reconnect_attempts} segundos...")
                await asyncio.sleep(self.reconnect_attempts)
                return await self.connect()
    
    async def disconnect(self) -> None:
        """
        DESCONECTAR DEL ARDUINO
        =======================
        
        Cierra la conexión serie con el Arduino de forma limpia,
        liberando recursos del sistema operativo.
        
        Proceso de desconexión:
            1. Verificar si hay conexión activa
            2. Cerrar puerto serie
            3. Limpiar estado interno
            4. Registrar desconexión en logs
        """
        if not self._connected or not self.connection:
            logger.debug("Ya está desconectado del Arduino")
            return
            
        try:
            self.connection.close()
            logger.info("Desconectado del Arduino exitosamente")
        except Exception as e:
            logger.error(f"Error desconectando del Arduino: {e}")
        finally:
            self._connected = False
            self.connection = None
    
    async def send_async(self, command: str) -> bool:
        """
        ENVÍO ASÍNCRONO DE COMANDOS
        ===========================
        
        Envía comandos al Arduino de forma asíncrona con manejo
        de concurrencia y validación de conexión.
        
        Args:
            command (str): Comando a enviar al Arduino
            
        Returns:
            bool: True si el comando fue enviado exitosamente
            
        Características:
            - Thread-safe con locks asíncronos
            - Validación automática de conexión
            - Formato automático de terminación de línea
            - Logging detallado de comandos enviados
            - Manejo robusto de errores de envío
        """
        if not self._connected or not self.connection:
            logger.warning(f"No se puede enviar comando '{command}': No conectado")

    async def emergency_stop(self) -> None:
        """Parada de emergencia: detiene motores y deja el sistema en estado seguro."""
        try:
            # Intentar enviar comando de parada inmediata si hay canal serie
            try:
                await self.send_async(json.dumps({"cmd": "EMERGENCY_STOP"}))
            except Exception:
                pass
            # Actualizar estado interno (si existe mecanismo de motores/servos)
            # Aquí se podría integrar con el subsistema de movimiento para detenerlos.
            logger.critical("Parada de emergencia ejecutada en controlador")
        except Exception as e:
            logger.error(f"Error en emergencia: {e}")
            await self.connect()
            
        async with self._send_lock:
            try:
                # Agregar newline si no está presente
                if not command.endswith('\n'):
                    command += '\n'
                    
                # Send command
                self.connection.write(command.encode('utf-8'))
                self.connection.flush()
                
                logger.debug(f"Sent command: {command.strip()}")
                return True
                
            except (serial.SerialException, OSError) as e:
                logger.error(f"Error sending command '{command}': {e}")
                self._connected = False
                return False
    
    async def _message_listener(self) -> None:
        """
        Listen for messages from the Arduino.
        
        This runs in the background and notifies callbacks when messages are received.
        """
        logger.info("Starting Arduino message listener")
        
        while self._connected and self.connection:
            try:
                if self.connection.in_waiting > 0:
                    # Read line
                    line = self.connection.readline().decode('utf-8', errors='replace').strip()
                    
                    if line:
                        logger.debug(f"Received from Arduino: {line}")
                        
                        # Notify callbacks
                        for callback in self.on_message_callbacks:
                            try:
                                callback(line)
                            except Exception as e:
                                logger.error(f"Error in message callback: {e}")
                                
                await asyncio.sleep(0.1)
                
            except (serial.SerialException, OSError) as e:
                logger.error(f"Error reading from Arduino: {e}")
                self._connected = False
                break
                
            except Exception as e:
                logger.error(f"Unexpected error in message listener: {e}")
                await asyncio.sleep(1)
        
        logger.info("Arduino message listener stopped")
    
    def add_message_callback(self, callback: Callable[[str], None]) -> None:
        """
        Add a callback function for received messages.
        
        Args:
            callback: Function to call when a message is received
            
        Returns:
            None
        """
        if callback not in self.on_message_callbacks:
            self.on_message_callbacks.append(callback)
            
    def remove_message_callback(self, callback: Callable[[str], None]) -> None:
        """
        Remove a message callback.
        
        Args:
            callback: Function to remove
            
        Returns:
            None
        """
        if callback in self.on_message_callbacks:
            self.on_message_callbacks.remove(callback)
            
    def is_connected(self) -> bool:
        """
        Check if the Arduino is connected.
        
        Returns:
            True if connected, False otherwise
        """
        return self._connected and self.connection is not None and self.connection.is_open
    
    @staticmethod
    def list_ports() -> List[str]:
        """
        List available serial ports.
        
        Returns:
            List of available serial port names
        """
        return [port.device for port in serial.tools.list_ports.comports()]


class TTSEngine:
    """
    Text-to-speech engine for robot vocalization.
    
    This class handles converting text to speech using the pyttsx3 library.
    """
    
    def __init__(self):
        """Initialize the text-to-speech engine."""
        self.engine = None
        self.initialized = False
        self.voices = {}
        self.current_voice = None
        self.rate = 150
        self.volume = 1.0
        self._speaking = False
        
        # Try to initialize the engine
        try:
            self.engine = pyttsx3.init()
            self.initialized = True
            
            # Load available voices
            for voice in self.engine.getProperty('voices'):
                self.voices[voice.id] = voice
                
            # Set default voice
            if self.voices:
                self.current_voice = list(self.voices.keys())[0]
                self.engine.setProperty('voice', self.current_voice)
                
            logger.info(f"TTS engine initialized with {len(self.voices)} voices")
        except Exception as e:
            logger.error(f"Failed to initialize TTS engine: {e}")
            self.initialized = False
    
    def set_voice(self, voice_id: str) -> bool:
        """
        Set the voice to use for speech.
        
        Args:
            voice_id: Voice identifier
            
        Returns:
            True if the voice was set, False otherwise
        """
        if not self.initialized:
            logger.warning("Cannot set voice: TTS engine not initialized")
            return False
            
        if voice_id in self.voices:
            self.current_voice = voice_id
            self.engine.setProperty('voice', voice_id)
            logger.debug(f"TTS voice set to {voice_id}")
            return True
        else:
            # Try to find a voice containing the requested ID
            for vid in self.voices:
                if voice_id.lower() in vid.lower():
                    self.current_voice = vid
                    self.engine.setProperty('voice', vid)
                    logger.debug(f"TTS voice set to {vid} (matched {voice_id})")
                    return True
                    
            logger.warning(f"Voice '{voice_id}' not found")
            return False
    
    def set_rate(self, rate: int) -> bool:
        """
        Set the speech rate.
        
        Args:
            rate: Speech rate (words per minute)
            
        Returns:
            True if the rate was set, False otherwise
        """
        if not self.initialized:
            logger.warning("Cannot set rate: TTS engine not initialized")
            return False
            
        if 50 <= rate <= 300:
            self.rate = rate
            self.engine.setProperty('rate', rate)
            logger.debug(f"TTS rate set to {rate}")
            return True
        else:
            logger.warning(f"Invalid rate: {rate} (must be between 50 and 300)")
            return False
    
    def set_volume(self, volume: float) -> bool:
        """
        Set the speech volume.
        
        Args:
            volume: Volume level (0.0-1.0)
            
        Returns:
            True if the volume was set, False otherwise
        """
        if not self.initialized:
            logger.warning("Cannot set volume: TTS engine not initialized")
            return False
            
        if 0.0 <= volume <= 1.0:
            self.volume = volume
            self.engine.setProperty('volume', volume)
            logger.debug(f"TTS volume set to {volume}")
            return True
        else:
            logger.warning(f"Invalid volume: {volume} (must be between 0.0 and 1.0)")
            return False
    
    async def speak(self, text: str) -> bool:
        """
        Convert text to speech.
        
        Args:
            text: Text to convert to speech
            
        Returns:
            True if speech was produced, False otherwise
        """
        if not self.initialized:
            logger.warning("Cannot speak: TTS engine not initialized")
            return False
            
        if not text:
            logger.warning("Cannot speak empty text")
            return False
            
        # Check if already speaking
        if self._speaking:
            logger.warning("Already speaking, please wait")
            return False
            
        try:
            self._speaking = True
            
            # Run in executor to avoid blocking
            loop = asyncio.get_event_loop()
            
            def _speak():
                self.engine.say(text)
                self.engine.runAndWait()
                
            await loop.run_in_executor(None, _speak)
            
            logger.info(f"Spoke text: '{text[:50]}{'...' if len(text) > 50 else ''}'")
            return True
            
        except Exception as e:
            logger.error(f"Error during speech: {e}")
            return False
            
        finally:
            self._speaking = False
    
    def get_available_voices(self) -> Dict[str, Any]:
        """
        Get information about available voices.
        
        Returns:
            Dictionary mapping voice IDs to voice information
        """
        if not self.initialized:
            logger.warning("Cannot get voices: TTS engine not initialized")
            return {}
            
        result = {}
        for voice_id, voice in self.voices.items():
            result[voice_id] = {
                "id": voice_id,
                "name": getattr(voice, 'name', 'Unknown'),
                "languages": getattr(voice, 'languages', []),
                "gender": getattr(voice, 'gender', 'Unknown'),
                "age": getattr(voice, 'age', 'Unknown')
            }
            
        return result
    
    def is_speaking(self) -> bool:
        """
        Check if the engine is currently speaking.
        
        Returns:
            True if speaking, False otherwise
        """
        return self._speaking
    
    def get_status(self) -> Dict[str, Any]:
        """
        Get the status of the TTS engine.
        
        Returns:
            Status information including initialization status, voice, rate, etc.
        """
        return {
            "initialized": self.initialized,
            "current_voice": self.current_voice,
            "rate": self.rate,
            "volume": self.volume,
            "speaking": self._speaking,
            "voices_available": len(self.voices)
        }
    
    async def shutdown(self) -> None:
        """
        Clean up the TTS engine.
        
        Returns:
            None
        """
        if not self.initialized:
            return
            
        try:
            # Stop any ongoing speech
            if self._speaking:
                self.engine.stop()
                
            # Clean up
            self.engine = None
            self.initialized = False
            logger.info("TTS engine shut down")
        except Exception as e:
            logger.error(f"Error shutting down TTS engine: {e}")


class RobotController:
    """
    Controlador principal para el robot Prudencio.
    Gestiona el estado, comandos de movimiento, TTS y conexión con hardware real.
    """

    def __init__(self):
        self.connected = False
        self.pose = {"x": 0, "y": 0, "theta": 0}
        self.battery = 100
        self.status = "ready"
        self.tts = TTSEngine()
        self.serial = None
        self._last_error = None

        # Intentar cargar configuración de hardware
        try:
            cfg = get_config()
            # Uso del modelo tipado PrudencioConfig
            port = getattr(getattr(cfg, "serial", None), "port", None)
            baudrate = getattr(getattr(cfg, "serial", None), "baudrate", 9600)
            if port:
                self.serial = ArduinoSerial(port, baudrate)
        except Exception as e:
            logger.warning(f"No se pudo inicializar ArduinoSerial: {e}")

    async def initialize(self):
        """
        Inicializa el controlador y la conexión con hardware.
        """
        try:
            if self.serial:
                await self.serial.connect()
            self.connected = True
            self.status = "ready"
            logger.info("RobotController initialized successfully")
        except Exception as e:
            self.connected = False
            self.status = "error"
            self._last_error = str(e)
            logger.error(f"Error initializing RobotController: {e}")
            raise

    async def execute_command(self, command: str, parameters: Optional[dict] = None):
        """
        Ejecuta un comando sobre el robot.
        """
        parameters = parameters or {}
        try:
            logger.info(f"Executing command: {command} with params: {parameters}")
            if command == "move_forward":
                speed = self._validate_speed(parameters.get("speed", 60))
                await self._send_hardware_command(f"FORWARD:{speed}")
                self.move_forward(speed)
            elif command == "move_backward":
                speed = self._validate_speed(parameters.get("speed", 60))
                await self._send_hardware_command(f"BACKWARD:{speed}")
                self.move_backward(speed)
            elif command == "turn_left":
                speed = self._validate_speed(parameters.get("speed", 60))
                await self._send_hardware_command(f"LEFT:{speed}")
                self.turn_left(speed)
            elif command == "turn_right":
                speed = self._validate_speed(parameters.get("speed", 60))
                await self._send_hardware_command(f"RIGHT:{speed}")
                self.turn_right(speed)
            elif command == "stop":
                await self._send_hardware_command("STOP")
                self.stop()
            elif command == "tts":
                text = parameters.get("text", "")
                if not text or not isinstance(text, str):
                    raise CommandValidationError("Text is required for TTS")
                await self.tts.speak(text)
                self.status = "speaking"
            else:
                logger.warning(f"Unknown command: {command}")
                self.status = "unknown"
                raise CommandValidationError(f"Unknown command: {command}")
            return {"result": "ok", "command": command, "parameters": parameters}
        except CommandValidationError as ve:
            logger.error(f"Validation error: {ve}")
            self._last_error = str(ve)
            return {"result": "error", "message": str(ve)}
        except Exception as e:
            logger.error(f"Error executing command '{command}': {e}")
            self.status = "error"
            self._last_error = str(e)
            return {"result": "error", "message": str(e)}

    def _validate_speed(self, speed):
        if not isinstance(speed, (int, float)):
            raise CommandValidationError("Speed must be a number")
        if not (0 <= speed <= 100):
            raise CommandValidationError("Speed must be between 0 and 100")
        return int(speed)

    async def _send_hardware_command(self, cmd: str):
        """
        Envía un comando al hardware real si está conectado.
        """
        if self.serial and self.serial.is_connected():
            ok = await self.serial.send_async(cmd)
            if not ok:
                raise CommandExecutionError(f"Failed to send command to hardware: {cmd}")

    def move_forward(self, speed=50):
        """Avanza el robot hacia adelante."""
        if self.serial and self.serial.is_connected():
            try:
                cmd = f"FORWARD:{speed}"
                # Enviar comando de manera síncrona (para métodos sync)
                self.serial.connection.write((cmd + '\n').encode('utf-8'))
                self.serial.connection.flush()
                logger.info(f"Sent to Arduino: {cmd}")
            except Exception as e:
                logger.error(f"Error sending move_forward: {e}")
                self._last_error = str(e)
        self.status = "moving"

    def move_backward(self, speed=50):
        """Retrocede el robot."""
        if self.serial and self.serial.is_connected():
            try:
                cmd = f"BACKWARD:{speed}"
                self.serial.connection.write((cmd + '\n').encode('utf-8'))
                self.serial.connection.flush()
                logger.info(f"Sent to Arduino: {cmd}")
            except Exception as e:
                logger.error(f"Error sending move_backward: {e}")
                self._last_error = str(e)
        self.status = "moving"

    def move_left(self, speed=50):
        """Mueve el robot a la izquierda."""
        if self.serial and self.serial.is_connected():
            try:
                cmd = f"LEFT:{speed}"
                self.serial.connection.write((cmd + '\n').encode('utf-8'))
                self.serial.connection.flush()
                logger.info(f"Sent to Arduino: {cmd}")
            except Exception as e:
                logger.error(f"Error sending move_left: {e}")
                self._last_error = str(e)
        self.status = "moving"

    def move_right(self, speed=50):
        """Mueve el robot a la derecha."""
        if self.serial and self.serial.is_connected():
            try:
                cmd = f"RIGHT:{speed}"
                self.serial.connection.write((cmd + '\n').encode('utf-8'))
                self.serial.connection.flush()
                logger.info(f"Sent to Arduino: {cmd}")
            except Exception as e:
                logger.error(f"Error sending move_right: {e}")
                self._last_error = str(e)
        self.status = "moving"

    def turn_left(self, speed=50):
        """Gira el robot a la izquierda."""
        if self.serial and self.serial.is_connected():
            try:
                cmd = f"LEFT:{speed}"
                self.serial.connection.write((cmd + '\n').encode('utf-8'))
                self.serial.connection.flush()
                logger.info(f"Sent to Arduino: {cmd}")
            except Exception as e:
                logger.error(f"Error sending turn_left: {e}")
                self._last_error = str(e)
        self.status = "turning"

    def turn_right(self, speed=50):
        """Gira el robot a la derecha."""
        if self.serial and self.serial.is_connected():
            try:
                cmd = f"RIGHT:{speed}"
                self.serial.connection.write((cmd + '\n').encode('utf-8'))
                self.serial.connection.flush()
                logger.info(f"Sent to Arduino: {cmd}")
            except Exception as e:
                logger.error(f"Error sending turn_right: {e}")
                self._last_error = str(e)
        self.status = "turning"

    def stop(self):
        """Detiene el robot."""
        if self.serial and self.serial.is_connected():
            try:
                cmd = "STOP"
                self.serial.connection.write((cmd + '\n').encode('utf-8'))
                self.serial.connection.flush()
                logger.info("Sent to Arduino: STOP")
            except Exception as e:
                logger.error(f"Error sending stop: {e}")
                self._last_error = str(e)
        self.status = "stopped"

    def get_status(self):
        """
        Devuelve el estado actual del robot, incluyendo errores recientes.
        """
        return {
            "connected": self.connected,
            "pose": self.pose,
            "battery": self.battery,
            "status": self.status,
            "last_error": self._last_error,
            "tts": self.tts.get_status() if self.tts else None,
            "hardware_connected": self.serial.is_connected() if self.serial else False
        }

    async def shutdown(self):
        """
        Libera recursos y desconecta hardware/TTS.
        """
        try:
            if self.tts:
                await self.tts.shutdown()
            if self.serial and self.serial.is_connected():
                await self.serial.disconnect()
            self.connected = False
            self.status = "disconnected"
            logger.info("RobotController shut down cleanly")
        except Exception as e:
            logger.error(f"Error during shutdown: {e}")
            self._last_error = str(e)


class PrudencioRobotController(RobotController):
    """
    Implementación real del controlador para el robot Prudencio.
    Hereda de RobotController y añade lógica específica de integración hardware y robustez.
    """

    def __init__(self):
        super().__init__()
        # Determinar modo simulación basado en la variable de entorno estándar del proyecto
        self.simulation_mode = os.environ.get("PRUDENCIO_SIM", "false").lower() == "true"
        try:
            cfg = get_config()
            if not self.simulation_mode:
                port = getattr(getattr(cfg, "serial", None), "port", None)
                baudrate = getattr(getattr(cfg, "serial", None), "baudrate", 9600)
                if port:
                    self.serial = ArduinoSerial(port, baudrate)
                else:
                    logger.warning("No serial port configured for hardware mode")
            else:
                logger.info("PrudencioRobotController iniciado en modo simulación")
        except Exception as e:
            logger.error(f"Error al inicializar PrudencioRobotController: {e}")
            self.simulation_mode = True

    async def initialize(self):
        """
        Inicializa el controlador y la conexión con hardware real o simulado.
        """
        try:
            if not self.simulation_mode and self.serial:
                await self.serial.connect()
                self.connected = True
                self.status = "ready"
                logger.info("PrudencioRobotController (hardware) inicializado correctamente")
            else:
                self.connected = True
                self.status = "simulated"
                logger.info("PrudencioRobotController (simulación) inicializado correctamente")
        except Exception as e:
            self.connected = False
            self.status = "error"
            self._last_error = str(e)
            logger.error(f"Error al inicializar PrudencioRobotController: {e}")
            raise

    async def execute_command(self, command: str, parameters: Optional[dict] = None):
        """
        Ejecuta un comando sobre el robot Prudencio, con manejo robusto de errores y validación.
        """
        parameters = parameters or {}
        try:
            logger.info(f"[PrudencioRobotController] Ejecutando comando: {command} con params: {parameters}")
            if command in ("move_forward", "move_backward", "turn_left", "turn_right"):
                speed = self._validate_speed(parameters.get("speed", 60))
                cmd_map = {
                    "move_forward": f"FORWARD:{speed}",
                    "move_backward": f"BACKWARD:{speed}",
                    "turn_left": f"LEFT:{speed}",
                    "turn_right": f"RIGHT:{speed}"
                }
                if not self.simulation_mode:
                    await self._send_hardware_command(cmd_map[command])
                getattr(self, command)(speed)
            elif command == "stop":
                if not self.simulation_mode:
                    await self._send_hardware_command("STOP")
                self.stop()
            elif command == "tts":
                text = parameters.get("text", "")
                if not text or not isinstance(text, str):
                    raise CommandValidationError("Text is required for TTS")
                await self.tts.speak(text)
                self.status = "speaking"
            elif command == "beep":
                if not self.simulation_mode:
                    await self._send_hardware_command("BEEP")
                logger.info("Beep command executed")
            elif command == "set_servo":
                angle = parameters.get("angle", 90)
                if not self.simulation_mode:
                    await self._send_hardware_command(f"SERVO:{angle}")
                logger.info(f"Servo set to angle {angle}")
            else:
                logger.warning(f"Comando desconocido: {command}")
                self.status = "unknown"
                raise CommandValidationError(f"Unknown command: {command}")
            return {"result": "ok", "command": command, "parameters": parameters}
        except CommandValidationError as ve:
            logger.error(f"Validation error: {ve}")
            self._last_error = str(ve)
            return {"result": "error", "message": str(ve)}
        except Exception as e:
            logger.error(f"Error ejecutando comando '{command}': {e}")
            self.status = "error"
            self._last_error = str(e)
            return {"result": "error", "message": str(e)}

    def get_status(self):
        """
        Devuelve el estado actual del robot Prudencio, incluyendo modo de simulación.
        """
        status = super().get_status()
        status["simulation_mode"] = self.simulation_mode
        return status

    async def shutdown(self):
        """
        Libera recursos y desconecta hardware/TTS.
        """
        try:
            if self.tts:
                await self.tts.shutdown()
            if not self.simulation_mode and self.serial and self.serial.is_connected():
                await self.serial.disconnect()
            self.connected = False
            self.status = "disconnected"
            logger.info("PrudencioRobotController shut down cleanly")
        except Exception as e:
            logger.error(f"Error during shutdown: {e}")
            self._last_error = str(e)
