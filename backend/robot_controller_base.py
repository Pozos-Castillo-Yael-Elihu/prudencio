"""
PRUDENCIO ROBOT - CONTROLADOR BASE ABSTRACTO
=============================================

Este módulo implementa la clase base abstracta que define la interfaz común 
y el comportamiento fundamental para todos los controladores de robot en el 
sistema Prudencio. Proporciona una arquitectura sólida, escalable y mantenible
para diferentes tipos de robots (físicos, simulados, remotos).

PROPÓSITO Y ARQUITECTURA:
-------------------------
El patrón de diseño implementado es Template Method con Abstract Factory,
permitiendo:

1. **Interfaz Unificada**: Todos los controladores exponen la misma API
2. **Implementación Específica**: Cada tipo de robot implementa su lógica particular
3. **Extensibilidad**: Fácil adición de nuevos tipos de robot
4. **Mantenibilidad**: Código común centralizado en la clase base

JERARQUÍA DE CLASES:
--------------------
```
RobotControllerBase (Abstract)
├── RobotController (Hardware físico)
├── RobotControllerSim (Simulación)
└── [Futuros controladores]
```

ESTADOS DEL ROBOT:
------------------
- DISCONNECTED: Sin conexión con hardware/simulación
- CONNECTING: Estableciendo conexión inicial
- CONNECTED: Conexión establecida, no inicializado
- INITIALIZING: Ejecutando rutinas de inicialización
- READY: Listo para recibir comandos
- MOVING: Ejecutando comando de movimiento
- ERROR: Estado de error, requiere intervención
- EMERGENCY_STOP: Parada de emergencia activada
- MAINTENANCE: Modo de mantenimiento
- SHUTDOWN: Proceso de apagado en curso
- SHUTTING_DOWN: Finalizando procesos activos
- STOPPED: Detenido, pero listo para comandos

TIPOS DE COMANDOS:
------------------
- MOVEMENT: Comandos de desplazamiento (forward, backward, turn)
- SERVO: Control de servomotores y actuadores
- SENSOR: Lectura de sensores y telemetría
- CONFIGURATION: Cambios de configuración del robot
- EMERGENCY: Comandos de emergencia y seguridad
- SYSTEM: Comandos del sistema (restart, shutdown)
- CUSTOM: Comandos personalizados específicos del robot

FUNCIONALIDADES IMPLEMENTADAS:
-------------------------------
✅ Gestión completa del ciclo de vida del robot
✅ Sistema de eventos asíncrono con callbacks
✅ Cola de comandos con prioridades
✅ Health checking automático
✅ Context manager para gestión de recursos
✅ Logging estructurado y debugging
✅ Manejo robusto de errores y reconexión
✅ Métricas y monitoreo de estado

PATRONES DE DISEÑO UTILIZADOS:
-------------------------------
- Abstract Factory: Para crear diferentes tipos de controladores
- Template Method: Para definir el flujo común de operaciones
- Observer: Para el sistema de eventos y callbacks
- State Machine: Para gestión de estados del robot
- Command: Para encapsular comandos con parámetros
- Singleton: Para configuración global (implícito)

CONEXIONES CON OTROS MÓDULOS:
-----------------------------
- backend/robot_controller.py: Implementación para hardware real
- backend/robot_controller_sim.py: Implementación para simulación
- backend/main.py: Integración con FastAPI server
- backend/api/routes.py: Endpoints de control del robot
- backend/handlers/ws_handler.py: Comunicación WebSocket tiempo real
- backend/services/: Servicios auxiliares (TTS, IA, etc.)

EJEMPLO DE USO:
---------------
```python
# Inicialización del controlador
robot = RobotController("prudencio_main")
await robot.initialize()

# Envío de comando
command = RobotCommand(
    command_type=CommandType.MOVEMENT,
    action="move_forward",
    parameters={"speed": 50, "duration": 2}
)
result = await robot.send_command(command)

# Limpieza de recursos
await robot.shutdown()
```

MÉTRICAS Y MONITOREO:
---------------------
- Tiempo de respuesta de comandos
- Tasa de éxito/fallo de operaciones
- Estado de conexión y health checks
- Utilización de recursos del sistema
- Eventos de error y recuperación

AUTORES: YoyobubuXD (Yael Elihu Pozos Castillo)
VERSIÓN: 3.0
FECHA: Agosto 2025
LICENCIA: MIT
"""

# =============================================================================
# IMPORTACIONES DEL SISTEMA
# =============================================================================
from abc import ABC, abstractmethod     # Clases abstractas para definir interfaces
from typing import Dict, Any, Optional, List, Union  # Type hints para tipado fuerte
from enum import Enum                   # Enumeraciones para estados y tipos de comando
import logging                          # Sistema de logging estructurado
from datetime import datetime           # Manipulación de timestamps y fechas
import asyncio                         # Programación asíncrona y concurrencia

# =============================================================================
# CONFIGURACIÓN DEL SISTEMA DE LOGGING
# =============================================================================
logger = logging.getLogger(__name__)

# =============================================================================
# ENUMERACIONES DE ESTADOS Y TIPOS
# =============================================================================

class RobotState(Enum):
    """
    ESTADOS POSIBLES DEL ROBOT EN SU CICLO DE VIDA
    ===============================================
    
    Define todos los estados válidos que puede tener un robot durante
    su operación normal, manejo de errores y procesos de mantenimiento.
    
    Transiciones de estado típicas:
    DISCONNECTED → CONNECTING → CONNECTED → INITIALIZING → READY
    READY ⇄ MOVING (durante operación normal)
    Cualquier estado → EMERGENCY_STOP (en caso de emergencia)
    Cualquier estado → ERROR (en caso de fallo)
    """
    DISCONNECTED = "disconnected"          # Sin conexión física/lógica
    CONNECTING = "connecting"              # Estableciendo comunicación inicial
    CONNECTED = "connected"                # Comunicación establecida
    INITIALIZING = "initializing"          # Ejecutando secuencia de inicialización
    READY = "ready"                       # Operativo, esperando comandos
    MOVING = "moving"                     # Ejecutando comando de movimiento
    ERROR = "error"                       # Estado de error, requiere atención
    EMERGENCY_STOP = "emergency_stop"     # Parada de emergencia activada
    MAINTENANCE = "maintenance"           # Modo de mantenimiento programado
    SHUTDOWN = "shutdown"                 # Proceso de apagado controlado
    SHUTTING_DOWN = "shutting_down"       # Finalizando procesos activos
    STOPPED = "stopped"                   # Detenido pero operativo

class CommandType(Enum):
    """
    TIPOS DE COMANDOS QUE PUEDE PROCESAR EL ROBOT
    ==============================================
    
    Categoriza los comandos por funcionalidad para facilitar
    el routing, priorización y validación específica.
    """
    MOVEMENT = "movement"                 # Comandos de desplazamiento espacial
    SERVO = "servo"                      # Control de servomotores y actuadores
    SENSOR = "sensor"                    # Lectura de sensores y telemetría
    CONFIGURATION = "configuration"      # Modificación de parámetros del sistema
    EMERGENCY = "emergency"              # Comandos de emergencia y seguridad
    SYSTEM = "system"                    # Comandos del sistema operativo del robot
    CUSTOM = "custom"                    # Comandos personalizados específicos

class RobotCommand:
    """
    ESTRUCTURA DE COMANDO UNIFICADA PARA EL ROBOT
    =============================================
    
    Encapsula toda la información necesaria para ejecutar un comando
    en el robot, incluyendo metadatos para priorización, timeout,
    reintentos y trazabilidad.
    
    ATRIBUTOS:
    ----------
    - command_type: Categoría del comando (CommandType)
    - action: Acción específica a ejecutar (string)
    - parameters: Parámetros del comando (dict)
    - priority: Prioridad de ejecución (1-10, donde 1 es máxima)
    - timeout: Tiempo máximo de ejecución en segundos
    - retry_count: Número de reintentos permitidos
    - timestamp: Momento de creación del comando
    - id: Identificador único del comando
    
    EJEMPLO:
    --------
    ```python
    cmd = RobotCommand(
        CommandType.MOVEMENT,
        "move_forward",
        {"speed": 75, "distance": 100},
        priority=3,
        timeout=5.0
    )
    ```
    """
    def __init__(
        self, 
        command_type: CommandType, 
        action: str, 
        parameters: Optional[Dict[str, Any]] = None,
        priority: int = 5,
        timeout: float = 10.0,
        retry_count: int = 0
    ):
        self.command_type = command_type
        self.action = action
        self.parameters = parameters or {}
        self.priority = priority  # 1-10, donde 1 es máxima prioridad
        self.timeout = timeout
        self.retry_count = retry_count
        self.timestamp = datetime.now()
        self.id = f"{command_type.value}_{action}_{self.timestamp.timestamp()}"

    def to_dict(self) -> Dict[str, Any]:
        """Convierte el comando a diccionario"""
        return {
            'id': self.id,
            'type': self.command_type.value,
            'action': self.action,
            'parameters': self.parameters,
            'priority': self.priority,
            'timeout': self.timeout,
            'retry_count': self.retry_count,
            'timestamp': self.timestamp.isoformat()
        }

class RobotStatus:
    """Estado completo del robot"""
    def __init__(self):
        self.state: RobotState = RobotState.DISCONNECTED
        self.position: Dict[str, float] = {'x': 0.0, 'y': 0.0, 'z': 0.0}
        self.orientation: Dict[str, float] = {'roll': 0.0, 'pitch': 0.0, 'yaw': 0.0}
        self.battery_level: float = 0.0
        self.sensors: Dict[str, Any] = {}
        self.errors: List[str] = []
        self.warnings: List[str] = []
        self.last_update: datetime = datetime.now()
        self.connection_quality: float = 0.0
        self.temperature: float = 0.0
        self.uptime: float = 0.0

    def to_dict(self) -> Dict[str, Any]:
        """Convierte el estado a diccionario"""
        return {
            'state': self.state.value,
            'position': self.position,
            'orientation': self.orientation,
            'battery_level': self.battery_level,
            'sensors': self.sensors,
            'errors': self.errors,
            'warnings': self.warnings,
            'last_update': self.last_update.isoformat(),
            'connection_quality': self.connection_quality,
            'temperature': self.temperature,
            'uptime': self.uptime
        }

    def add_error(self, error: str):
        """Añade un error al estado"""
        self.errors.append(f"{datetime.now().isoformat()}: {error}")
        logger.error(f"Robot error: {error}")

    def add_warning(self, warning: str):
        """Añade una advertencia al estado"""
        self.warnings.append(f"{datetime.now().isoformat()}: {warning}")
        logger.warning(f"Robot warning: {warning}")

    def clear_errors(self):
        """Limpia todos los errores"""
        self.errors.clear()

    def clear_warnings(self):
        """Limpia todas las advertencias"""
        self.warnings.clear()

class RobotCapabilities:
    """Capacidades del robot"""
    def __init__(self):
        self.has_camera: bool = False
        self.has_microphone: bool = False
        self.has_speakers: bool = False
        self.has_lidar: bool = False
        self.has_ultrasonic: bool = False
        self.has_imu: bool = False
        self.has_gps: bool = False
        self.max_speed: float = 0.0
        self.max_rotation_speed: float = 0.0
        self.servo_count: int = 0
        self.sensor_types: List[str] = []
        self.supported_commands: List[str] = []

    def to_dict(self) -> Dict[str, Any]:
        """Convierte las capacidades a diccionario"""
        return {
            'has_camera': self.has_camera,
            'has_microphone': self.has_microphone,
            'has_speakers': self.has_speakers,
            'has_lidar': self.has_lidar,
            'has_ultrasonic': self.has_ultrasonic,
            'has_imu': self.has_imu,
            'has_gps': self.has_gps,
            'max_speed': self.max_speed,
            'max_rotation_speed': self.max_rotation_speed,
            'servo_count': self.servo_count,
            'sensor_types': self.sensor_types,
            'supported_commands': self.supported_commands
        }

class RobotControllerBase(ABC):
    """
    Clase base abstracta para todos los controladores de robot.
    
    Define la interfaz común que deben implementar todos los controladores,
    ya sean para robots físicos, simulados, o remotos.
    """
    
    def __init__(self, robot_id: str = "prudencio_robot"):
        """
        Inicializa el controlador base.
        
        Args:
            robot_id: Identificador único del robot
        """
        self.robot_id = robot_id
        self.status = RobotStatus()
        self.capabilities = RobotCapabilities()
        self.command_queue: List[RobotCommand] = []  # Cola centralizada para ejecutar comandos con prioridad
        self.last_command: Optional[RobotCommand] = None  # Traza del último comando ejecutado
        self.event_callbacks: Dict[str, List[callable]] = {}  # Suscriptores a eventos (observer)
        self._is_initialized = False  # Flag de ciclo de vida para evitar inicializaciones dobles
        self._lock = asyncio.Lock()  # Lock asíncrono para serializar operaciones críticas
        
        logger.info(f"Robot controller base initialized for robot: {robot_id}")

    @abstractmethod
    async def initialize(self) -> bool:
        """
        Inicializa el controlador del robot.
        
        Returns:
            bool: True si la inicialización fue exitosa, False en caso contrario
        """
        async with self._lock:
            if self._is_initialized:
                logger.warning(f"Robot {self.robot_id} already initialized")
                return True
                
            try:
                # Inicializar capacidades básicas
                await self._initialize_capabilities()
                
                # Establecer estado inicial
                self.status.state = RobotState.INITIALIZING
                self.status.last_update = datetime.now()
                
                # Verificar conexión
                if not await self.connect():
                    self.status.add_error("Failed to establish connection during initialization")
                    return False
                
                # Configurar callbacks de eventos
                await self._setup_event_callbacks()
                
                # Marcar como inicializado
                self._is_initialized = True
                self.status.state = RobotState.READY
                
                logger.info(f"Robot {self.robot_id} initialized successfully")
                await self._emit_event("robot_initialized", {"robot_id": self.robot_id})
                
                return True
                
            except Exception as e:
                logger.error(f"Failed to initialize robot {self.robot_id}: {e}")
                self.status.add_error(f"Initialization failed: {str(e)}")
                self.status.state = RobotState.ERROR
                return False

    @abstractmethod
    async def shutdown(self) -> bool:
        """
        Apaga y limpia el controlador del robot.
        
        Returns:
            bool: True si el apagado fue exitoso, False en caso contrario
        """
        async with self._lock:
            if not self._is_initialized:
                logger.warning(f"Robot {self.robot_id} not initialized, cannot shutdown")
                return True
                
            try:
                # Cambiar estado a apagándose
                self.status.state = RobotState.SHUTTING_DOWN
                await self._emit_event("robot_shutting_down", {"robot_id": self.robot_id})
                
                # Parada de emergencia por seguridad
                await self.emergency_stop()
                
                # Limpiar cola de comandos
                self.command_queue.clear()
                
                # Desconectar
                await self.disconnect()
                
                # Limpiar callbacks
                self.event_callbacks.clear()
                
                # Marcar como no inicializado
                self._is_initialized = False
                self.status.state = RobotState.DISCONNECTED
                
                logger.info(f"Robot {self.robot_id} shutdown successfully")
                await self._emit_event("robot_shutdown", {"robot_id": self.robot_id})
                
                return True
                
            except Exception as e:
                logger.error(f"Failed to shutdown robot {self.robot_id}: {e}")
                self.status.add_error(f"Shutdown failed: {str(e)}")
                return False

    @abstractmethod
    async def send_command(self, command: RobotCommand) -> Dict[str, Any]:
        """
        Envía un comando al robot.
        
        Args:
            command: Comando a enviar
            
        Returns:
            Dict[str, Any]: Resultado de la ejecución del comando
        """
        if not self._is_initialized:
            raise RuntimeError(f"Robot {self.robot_id} not initialized")
            
        async with self._lock:
            try:
                # Validar comando
                if not await self._validate_command(command):
                    return {
                        "success": False,
                        "error": "Invalid command",
                        "command_id": command.id
                    }
                
                # Añadir a cola si es necesario
                if command.priority < 3:  # Alta prioridad, ejecutar inmediatamente
                    result = await self._execute_command_immediate(command)
                else:
                    # Añadir a cola para procesamiento
                    await self._queue_command(command)
                    result = {
                        "success": True,
                        "queued": True,
                        "command_id": command.id,
                        "queue_position": len(self.command_queue)
                    }
                
                # Actualizar último comando
                self.last_command = command
                self.status.last_update = datetime.now()
                
                # Emitir evento
                await self._emit_event("command_sent", {
                    "command_id": command.id,
                    "command_type": command.command_type.value,
                    "result": result
                })
                
                return result
                
            except Exception as e:
                logger.error(f"Failed to send command {command.id}: {e}")
                self.status.add_error(f"Command execution failed: {str(e)}")
                return {
                    "success": False,
                    "error": str(e),
                    "command_id": command.id
                }

    @abstractmethod
    async def get_status(self) -> RobotStatus:
        """
        Obtiene el estado actual del robot.
        
        Returns:
            RobotStatus: Estado actual del robot
        """
        async with self._lock:
            try:
                # Actualizar timestamp
                self.status.last_update = datetime.now()
                
                # Obtener información específica del robot (implementado por subclases)
                await self._update_robot_specific_status()
                
                # Verificar estado de conexión
                if self._is_initialized and not await self._check_connection():
                    self.status.add_warning("Connection quality degraded")
                    
                # Limpiar errores antiguos (más de 1 hora)
                await self._cleanup_old_errors()
                
                # Emitir evento de actualización de estado
                await self._emit_event("status_updated", {
                    "robot_id": self.robot_id,
                    "state": self.status.state.value,
                    "timestamp": self.status.last_update.isoformat()
                })
                
                return self.status
                
            except Exception as e:
                logger.error(f"Failed to get status for robot {self.robot_id}: {e}")
                self.status.add_error(f"Status update failed: {str(e)}")
                return self.status

    @abstractmethod
    async def emergency_stop(self) -> bool:
        """
        Ejecuta una parada de emergencia del robot.
        
        Returns:
            bool: True si la parada fue exitosa, False en caso contrario
        """
        try:
            # Cambiar estado inmediatamente
            old_state = self.status.state
            self.status.state = RobotState.EMERGENCY_STOP
            
            logger.critical(f"EMERGENCY STOP activated for robot {self.robot_id}")
            
            # Limpiar cola de comandos inmediatamente
            self.command_queue.clear()
            
            # Ejecutar parada específica del robot (implementado por subclases)
            emergency_result = await self._execute_emergency_stop()
            
            # Emitir evento crítico
            await self._emit_event("emergency_stop", {
                "robot_id": self.robot_id,
                "previous_state": old_state.value,
                "timestamp": datetime.now().isoformat(),
                "success": emergency_result
            })
            
            if emergency_result:
                logger.info(f"Emergency stop completed successfully for robot {self.robot_id}")
                self.status.state = RobotState.STOPPED
            else:
                logger.error(f"Emergency stop failed for robot {self.robot_id}")
                self.status.add_error("Emergency stop execution failed")
                self.status.state = RobotState.ERROR
                
            return emergency_result
            
        except Exception as e:
            logger.critical(f"Emergency stop exception for robot {self.robot_id}: {e}")
            self.status.add_error(f"Emergency stop exception: {str(e)}")
            self.status.state = RobotState.ERROR
            return False

    # Métodos con implementación por defecto (pueden ser sobrescritos)
    
    async def connect(self) -> bool:
        """
        Conecta con el robot.
        
        Returns:
            bool: True si la conexión fue exitosa
        """
        try:
            self.status.state = RobotState.CONNECTING
            logger.info(f"Connecting to robot {self.robot_id}")
            
            # Implementación específica en subclases
            connection_result = await self._establish_connection()
            
            if connection_result:
                self.status.state = RobotState.CONNECTED
                self.status.connection_quality = 1.0
                logger.info(f"Successfully connected to robot {self.robot_id}")
                await self._emit_event("robot_connected", {"robot_id": self.robot_id})
            else:
                self.status.state = RobotState.DISCONNECTED
                self.status.add_error("Failed to establish connection")
                
            return connection_result
            
        except Exception as e:
            logger.error(f"Connection failed for robot {self.robot_id}: {e}")
            self.status.state = RobotState.ERROR
            self.status.add_error(f"Connection exception: {str(e)}")
            return False

    async def disconnect(self) -> bool:
        """
        Desconecta del robot.
        
        Returns:
            bool: True si la desconexión fue exitosa
        """
        try:
            if self.status.state == RobotState.DISCONNECTED:
                return True
                
            logger.info(f"Disconnecting from robot {self.robot_id}")
            
            # Implementación específica en subclases  
            disconnection_result = await self._close_connection()
            
            self.status.state = RobotState.DISCONNECTED
            self.status.connection_quality = 0.0
            
            await self._emit_event("robot_disconnected", {"robot_id": self.robot_id})
            logger.info(f"Successfully disconnected from robot {self.robot_id}")
            
            return disconnection_result
            
        except Exception as e:
            logger.error(f"Disconnection failed for robot {self.robot_id}: {e}")
            self.status.add_error(f"Disconnection exception: {str(e)}")
            return False

    # Métodos auxiliares para implementación base
    
    async def _initialize_capabilities(self):
        """Inicializa las capacidades básicas del robot."""
        # Implementación por defecto - puede ser sobrescrita
        self.capabilities.supported_commands = [
            "move_forward", "move_backward", "turn_left", "turn_right", "stop"
        ]
        logger.debug(f"Basic capabilities initialized for robot {self.robot_id}")

    async def _setup_event_callbacks(self):
        """Configura los callbacks de eventos básicos."""
        # Implementación por defecto - puede ser sobrescrita
        logger.debug(f"Event callbacks configured for robot {self.robot_id}")

    async def _validate_command(self, command: RobotCommand) -> bool:
        """Valida que un comando sea ejecutable."""
        if command.action not in self.capabilities.supported_commands:
            logger.warning(f"Unsupported command: {command.action}")
            return False
            
        if command.timeout <= 0:
            logger.warning(f"Invalid timeout: {command.timeout}")
            return False
            
        return True

    async def _queue_command(self, command: RobotCommand):
        """Añade un comando a la cola de procesamiento."""
        # Ordenar por prioridad (menor número = mayor prioridad)
        self.command_queue.append(command)
        self.command_queue.sort(key=lambda x: x.priority)
        
        logger.debug(f"Command {command.id} queued with priority {command.priority}")

    async def _execute_command_immediate(self, command: RobotCommand) -> Dict[str, Any]:
        """Ejecuta un comando inmediatamente."""
        # Implementación básica - debe ser sobrescrita por subclases
        logger.info(f"Executing immediate command: {command.action}")
        return {
            "success": True,
            "immediate": True,
            "command_id": command.id,
            "message": f"Command {command.action} executed immediately"
        }

    async def _emit_event(self, event_name: str, data: Dict[str, Any]):
        """Emite un evento a todos los callbacks registrados."""
        if event_name in self.event_callbacks:
            for callback in self.event_callbacks[event_name]:
                try:
                    if asyncio.iscoroutinefunction(callback):
                        await callback(data)
                    else:
                        callback(data)
                except Exception as e:
                    logger.error(f"Event callback error for {event_name}: {e}")

    async def _update_robot_specific_status(self):
        """Actualiza información específica del robot."""
        # Implementación por defecto - debe ser sobrescrita por subclases
        pass

    async def _check_connection(self) -> bool:
        """Verifica el estado de la conexión."""
        # Implementación por defecto - debe ser sobrescrita por subclases
        return self.status.state not in [RobotState.DISCONNECTED, RobotState.ERROR]

    async def _cleanup_old_errors(self):
        """Limpia errores y advertencias antiguas."""
        # Mantener solo errores de la última hora
        current_time = datetime.now()
        
        # Simplificada - en implementación real se parsearia el timestamp
        if len(self.status.errors) > 50:
            self.status.errors = self.status.errors[-25:]  # Mantener los últimos 25
            
        if len(self.status.warnings) > 50:
            self.status.warnings = self.status.warnings[-25:]  # Mantener los últimos 25

    async def _establish_connection(self) -> bool:
        """Establece conexión específica del robot."""
        # Implementación por defecto - debe ser sobrescrita por subclases
        logger.debug(f"Using default connection for robot {self.robot_id}")
        return True

    async def _close_connection(self) -> bool:
        """Cierra la conexión específica del robot."""
        # Implementación por defecto - debe ser sobrescrita por subclases
        logger.debug(f"Using default disconnection for robot {self.robot_id}")
        return True

    async def _execute_emergency_stop(self) -> bool:
        """Ejecuta la parada de emergencia específica del robot."""
        # Implementación por defecto - debe ser sobrescrita por subclases
        logger.warning(f"Using default emergency stop for robot {self.robot_id}")
        return True

    # Métodos de gestión de eventos
    
    def add_event_callback(self, event_name: str, callback: callable):
        """Añade un callback para un evento específico."""
        if event_name not in self.event_callbacks:
            self.event_callbacks[event_name] = []
        self.event_callbacks[event_name].append(callback)
        logger.debug(f"Added callback for event {event_name}")

    def remove_event_callback(self, event_name: str, callback: callable):
        """Elimina un callback para un evento específico."""
        if event_name in self.event_callbacks:
            try:
                self.event_callbacks[event_name].remove(callback)
                logger.debug(f"Removed callback for event {event_name}")
            except ValueError:
                logger.warning(f"Callback not found for event {event_name}")

    # Métodos de utilidad
    
    def get_capabilities(self) -> RobotCapabilities:
        """Obtiene las capacidades del robot."""
        return self.capabilities

    def get_command_queue_status(self) -> Dict[str, Any]:
        """Obtiene el estado de la cola de comandos."""
        return {
            "queue_length": len(self.command_queue),
            "last_command": self.last_command.to_dict() if self.last_command else None,
            "pending_commands": [cmd.to_dict() for cmd in self.command_queue[:5]]  # Primeros 5
        }

    def is_initialized(self) -> bool:
        """Verifica si el robot está inicializado."""
        return self._is_initialized

    async def start(self) -> bool:
        """
        Inicia el controlador del robot.
        
        Este método es llamado por el sistema principal para iniciar
        el controlador. Por defecto, llama a initialize().
        
        Returns:
            bool: True si el inicio fue exitoso
        """
        try:
            if not self._is_initialized:
                return await self.initialize()
            return True
        except Exception as e:
            logger.error(f"Failed to start robot controller {self.robot_id}: {e}")
            return False

    def __str__(self) -> str:
        """Representación string del controlador."""
        return f"RobotController(id={self.robot_id}, state={self.status.state.value})"

    def __repr__(self) -> str:
        """Representación detallada del controlador."""
        return (f"RobotController(id='{self.robot_id}', "
                f"state={self.status.state.value}, "
                f"initialized={self._is_initialized}, "
                f"queue_length={len(self.command_queue)})")

    def add_command_to_queue(self, command: RobotCommand) -> bool:
        """
        Añade un comando a la cola de comandos.
        
        Args:
            command: Comando a añadir
            
        Returns:
            bool: True si el comando fue añadido exitosamente
        """
        try:
            # Insertar comando ordenado por prioridad
            inserted = False
            for i, existing_command in enumerate(self.command_queue):
                if command.priority < existing_command.priority:
                    self.command_queue.insert(i, command)
                    inserted = True
                    break
            
            if not inserted:
                self.command_queue.append(command)
            
            logger.debug(f"Command {command.id} added to queue with priority {command.priority}")
            return True
        except Exception as e:
            logger.error(f"Failed to add command to queue: {e}")
            return False

    def get_next_command(self) -> Optional[RobotCommand]:
        """
        Obtiene el siguiente comando de la cola.
        
        Returns:
            Optional[RobotCommand]: Siguiente comando o None si la cola está vacía
        """
        if self.command_queue:
            return self.command_queue.pop(0)
        return None

    def clear_command_queue(self):
        """Limpia la cola de comandos."""
        self.command_queue.clear()
        logger.info("Command queue cleared")

    def register_event_callback(self, event: str, callback: callable):
        """
        Registra un callback para un evento específico.
        
        Args:
            event: Nombre del evento
            callback: Función callback a registrar
        """
        if event not in self.event_callbacks:
            self.event_callbacks[event] = []
        self.event_callbacks[event].append(callback)
        logger.debug(f"Callback registered for event: {event}")

    def trigger_event(self, event: str, data: Any = None):
        """
        Dispara un evento y ejecuta todos los callbacks asociados.
        
        Args:
            event: Nombre del evento
            data: Datos a pasar a los callbacks
        """
        if event in self.event_callbacks:
            for callback in self.event_callbacks[event]:
                try:
                    callback(data)
                except Exception as e:
                    logger.error(f"Error executing callback for event {event}: {e}")

    def get_capabilities(self) -> RobotCapabilities:
        """
        Obtiene las capacidades del robot.
        
        Returns:
            RobotCapabilities: Capacidades del robot
        """
        return self.capabilities

    def is_ready(self) -> bool:
        """
        Verifica si el robot está listo para recibir comandos.
        
        Returns:
            bool: True si el robot está listo
        """
        return (
            self._is_initialized and 
            self.status.state in [RobotState.READY, RobotState.CONNECTED]
        )

    def health_check(self) -> Dict[str, Any]:
        """
        Realiza una verificación de salud básica.
        
        Returns:
            Dict[str, Any]: Resultado de la verificación
        """
        return {
            'robot_id': self.robot_id,
            'is_initialized': self._is_initialized,
            'state': self.status.state.value,
            'error_count': len(self.status.errors),
            'warning_count': len(self.status.warnings),
            'queue_size': len(self.command_queue),
            'last_update': self.status.last_update.isoformat(),
            'uptime': self.status.uptime
        }

    async def __aenter__(self):
        """Soporte para context manager asíncrono"""
        await self.initialize()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Limpieza para context manager asíncrono"""
        await self.shutdown()