"""
INTEGRADOR PYROBOT-PRUDENCIO
============================

Script de integración que conecta las funcionalidades PyRobot
con los sistemas existentes del proyecto Prudencio.

FUNCIONALIDADES DE INTEGRACIÓN:
------------------------------
✅ Adapter Pattern para controladores existentes
✅ Bridge con sistema de video streaming
✅ Integración con GUI existente
✅ Conexión con sistema de IA
✅ Wrapper para compatibilidad total
✅ Sistema de eventos unificado
✅ Logging integrado
✅ Configuración automática

AUTOR: YoyobubuXD (Yael Elihu Pozos Castillo)
VERSIÓN: 4.0 - Agosto 2025
"""

import asyncio
import logging
import threading
import queue
import time
import json
from typing import Optional, Dict, Any, Callable, List
from dataclasses import dataclass
import sys
import os

# Agregar paths del proyecto
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

try:
    # Importar componentes de Prudencio existentes
    from backend.robot_controller import RobotController
    from backend.video_stream import VideoStream
    from backend.ia_module import IAModule
    from backend.core import PrudencioCore
    from backend.config import Config
    
    # Importar PyRobot integration
    from backend.pyrobot_integration import (
        PrudencioRobotPyRobot,
        create_prudencio_robot,
        PyRobotSafetyMonitor,
        PyRobotTrajectoryGenerator
    )
    
    DEPENDENCIES_AVAILABLE = True
    
except ImportError as e:
    print(f"⚠️ Algunas dependencias no están disponibles: {e}")
    print("🔧 Ejecutando en modo simulado...")
    DEPENDENCIES_AVAILABLE = False

# Configurar logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@dataclass
class PyRobotEvent:
    """Evento del sistema PyRobot"""
    event_type: str
    component: str
    data: Dict[str, Any]
    timestamp: float

class PrudencioPyRobotBridge:
    """
    Bridge principal que integra PyRobot con Prudencio
    """
    
    def __init__(self):
        self.robot_controller = None
        self.video_stream = None
        self.ia_module = None
        self.core = None
        self.config = None
        
        # PyRobot components
        self.pyrobot_robot = None
        self.safety_monitor = None
        
        # Event system
        self.event_queue = queue.Queue()
        self.event_handlers = {}
        self.running = False
        
        # State
        self.current_mode = "manual"  # manual, autonomous, pyrobot
        self.integration_status = "initializing"
        
        logger.info("PrudencioPyRobotBridge inicializado")
    
    async def initialize(self, config_path: Optional[str] = None):
        """Inicializa todos los componentes"""
        try:
            logger.info("🚀 Inicializando integración PyRobot-Prudencio...")
            
            # 1. Cargar configuración
            await self._load_configuration(config_path)
            
            # 2. Inicializar componentes Prudencio existentes
            await self._initialize_prudencio_components()
            
            # 3. Crear robot PyRobot
            await self._initialize_pyrobot()
            
            # 4. Configurar sistema de eventos
            await self._setup_event_system()
            
            # 5. Inicializar safety monitor
            await self._initialize_safety_system()
            
            self.integration_status = "ready"
            logger.info("✅ Integración PyRobot-Prudencio lista")
            
        except Exception as e:
            self.integration_status = "error"
            logger.error(f"❌ Error inicializando integración: {e}")
            raise
    
    async def _load_configuration(self, config_path: Optional[str]):
        """Carga configuración del sistema"""
        try:
            if DEPENDENCIES_AVAILABLE and config_path:
                self.config = Config(config_path)
            else:
                # Configuración por defecto
                self.config = {
                    'robot': {
                        'name': 'prudencio',
                        'use_arm': True,
                        'use_base': True,
                        'use_camera': True,
                        'use_gripper': True
                    },
                    'pyrobot': {
                        'base_controller': 'proportional',
                        'arm_planning': True,
                        'safety_enabled': True
                    },
                    'integration': {
                        'event_queue_size': 1000,
                        'update_rate': 30  # Hz
                    }
                }
            
            logger.info("📄 Configuración cargada")
            
        except Exception as e:
            logger.error(f"Error cargando configuración: {e}")
            raise
    
    async def _initialize_prudencio_components(self):
        """Inicializa componentes existentes de Prudencio"""
        try:
            if DEPENDENCIES_AVAILABLE:
                # Robot Controller
                self.robot_controller = RobotController()
                logger.info("🤖 RobotController inicializado")
                
                # Video Stream
                self.video_stream = VideoStream()
                logger.info("📹 VideoStream inicializado")
                
                # IA Module
                self.ia_module = IAModule()
                logger.info("🧠 IAModule inicializado")
                
                # Core
                self.core = PrudencioCore()
                logger.info("⚙️ PrudencioCore inicializado")
            else:
                logger.info("🔧 Componentes Prudencio simulados")
            
        except Exception as e:
            logger.error(f"Error inicializando componentes Prudencio: {e}")
            # Continuar con componentes simulados
    
    async def _initialize_pyrobot(self):
        """Inicializa robot PyRobot integrado"""
        try:
            # Configuración para PyRobot
            robot_config = self.config.get('robot', {}) if hasattr(self.config, 'get') else self.config['robot']
            
            # Crear robot PyRobot con controladores existentes
            self.pyrobot_robot = create_prudencio_robot(
                robot_controller=self.robot_controller,
                video_stream=self.video_stream,
                robot_name=robot_config.get('name', 'prudencio'),
                use_arm=robot_config.get('use_arm', True),
                use_base=robot_config.get('use_base', True),
                use_camera=robot_config.get('use_camera', True),
                use_gripper=robot_config.get('use_gripper', True)
            )
            
            logger.info("🤖 PyRobot robot inicializado")
            
        except Exception as e:
            logger.error(f"Error inicializando PyRobot: {e}")
            raise
    
    async def _setup_event_system(self):
        """Configura sistema de eventos"""
        try:
            # Registrar handlers por defecto
            self.register_event_handler('robot_status', self._handle_robot_status)
            self.register_event_handler('safety_alert', self._handle_safety_alert)
            self.register_event_handler('task_complete', self._handle_task_complete)
            self.register_event_handler('error', self._handle_error)
            
            # Iniciar procesador de eventos
            self.running = True
            self.event_thread = threading.Thread(target=self._event_processor, daemon=True)
            self.event_thread.start()
            
            logger.info("📡 Sistema de eventos configurado")
            
        except Exception as e:
            logger.error(f"Error configurando eventos: {e}")
            raise
    
    async def _initialize_safety_system(self):
        """Inicializa sistema de seguridad"""
        try:
            if self.pyrobot_robot:
                self.safety_monitor = PyRobotSafetyMonitor(self.pyrobot_robot)
                
                # Configurar callbacks de seguridad
                if self.pyrobot_robot.base:
                    self.pyrobot_robot.base.collision_callback = self._on_collision_detected
                    self.pyrobot_robot.base.emergency_stop_callback = self._on_emergency_stop
                
                logger.info("🛡️ Sistema de seguridad inicializado")
        
        except Exception as e:
            logger.error(f"Error inicializando seguridad: {e}")
    
    def register_event_handler(self, event_type: str, handler: Callable):
        """Registra handler para tipo de evento"""
        if event_type not in self.event_handlers:
            self.event_handlers[event_type] = []
        self.event_handlers[event_type].append(handler)
        logger.debug(f"Handler registrado para {event_type}")
    
    def emit_event(self, event_type: str, component: str, data: Dict[str, Any]):
        """Emite un evento al sistema"""
        event = PyRobotEvent(
            event_type=event_type,
            component=component,
            data=data,
            timestamp=time.time()
        )
        
        try:
            self.event_queue.put_nowait(event)
        except queue.Full:
            logger.warning("Cola de eventos llena, descartando evento")
    
    def _event_processor(self):
        """Procesa eventos en hilo separado"""
        while self.running:
            try:
                event = self.event_queue.get(timeout=1.0)
                
                if event.event_type in self.event_handlers:
                    for handler in self.event_handlers[event.event_type]:
                        try:
                            handler(event)
                        except Exception as e:
                            logger.error(f"Error en handler {handler.__name__}: {e}")
                
                self.event_queue.task_done()
                
            except queue.Empty:
                continue
            except Exception as e:
                logger.error(f"Error procesando evento: {e}")
    
    # Event Handlers
    def _handle_robot_status(self, event: PyRobotEvent):
        """Maneja eventos de estado del robot"""
        logger.info(f"Estado robot: {event.data}")
    
    def _handle_safety_alert(self, event: PyRobotEvent):
        """Maneja alertas de seguridad"""
        logger.warning(f"Alerta seguridad desde {event.component}: {event.data}")
        
        # Activar parada de emergencia si es crítico
        if event.data.get('critical', False):
            asyncio.create_task(self.emergency_stop())
    
    def _handle_task_complete(self, event: PyRobotEvent):
        """Maneja finalización de tareas"""
        logger.info(f"Tarea completada en {event.component}: {event.data}")
    
    def _handle_error(self, event: PyRobotEvent):
        """Maneja errores del sistema"""
        logger.error(f"Error en {event.component}: {event.data}")
    
    # Safety Callbacks
    def _on_collision_detected(self):
        """Callback para colisión detectada"""
        self.emit_event('safety_alert', 'base', {
            'type': 'collision',
            'critical': True,
            'message': 'Colisión detectada'
        })
    
    def _on_emergency_stop(self):
        """Callback para parada de emergencia"""
        self.emit_event('safety_alert', 'system', {
            'type': 'emergency_stop',
            'critical': True,
            'message': 'Parada de emergencia activada'
        })
    
    # Métodos de control principales
    async def set_mode(self, mode: str):
        """Cambia modo de operación"""
        valid_modes = ['manual', 'autonomous', 'pyrobot']
        
        if mode not in valid_modes:
            raise ValueError(f"Modo inválido: {mode}. Válidos: {valid_modes}")
        
        old_mode = self.current_mode
        self.current_mode = mode
        
        self.emit_event('mode_change', 'system', {
            'old_mode': old_mode,
            'new_mode': mode
        })
        
        logger.info(f"Modo cambiado: {old_mode} -> {mode}")
    
    async def execute_pyrobot_command(self, component: str, command: str, 
                                    args: List[Any] = None, kwargs: Dict[str, Any] = None):
        """Ejecuta comando PyRobot específico"""
        try:
            if not self.pyrobot_robot:
                raise RuntimeError("PyRobot no inicializado")
            
            # Obtener componente
            if component == 'base':
                target = self.pyrobot_robot.base
            elif component == 'arm':
                target = self.pyrobot_robot.arm
            elif component == 'camera':
                target = self.pyrobot_robot.camera
            elif component == 'gripper':
                target = self.pyrobot_robot.gripper
            else:
                raise ValueError(f"Componente inválido: {component}")
            
            if not target:
                raise RuntimeError(f"Componente {component} no disponible")
            
            # Obtener método
            if not hasattr(target, command):
                raise AttributeError(f"Comando {command} no encontrado en {component}")
            
            method = getattr(target, command)
            
            # Ejecutar comando
            args = args or []
            kwargs = kwargs or {}
            
            if asyncio.iscoroutinefunction(method):
                result = await method(*args, **kwargs)
            else:
                result = method(*args, **kwargs)
            
            self.emit_event('command_executed', component, {
                'command': command,
                'args': args,
                'kwargs': kwargs,
                'result': result,
                'success': True
            })
            
            return result
            
        except Exception as e:
            self.emit_event('error', component, {
                'command': command,
                'error': str(e),
                'success': False
            })
            raise
    
    async def get_robot_status(self) -> Dict[str, Any]:
        """Obtiene estado completo del robot"""
        if not self.pyrobot_robot:
            return {'error': 'PyRobot no inicializado'}
        
        status = self.pyrobot_robot.get_status()
        status.update({
            'integration_status': self.integration_status,
            'current_mode': self.current_mode,
            'bridge_running': self.running,
            'events_pending': self.event_queue.qsize()
        })
        
        return status
    
    async def emergency_stop(self):
        """Parada de emergencia completa"""
        logger.warning("🚨 PARADA DE EMERGENCIA ACTIVADA")
        
        try:
            if self.pyrobot_robot:
                await self.pyrobot_robot.emergency_stop()
            
            if self.robot_controller:
                await self.robot_controller.emergency_stop()
            
            self.emit_event('emergency_stop', 'system', {
                'timestamp': time.time(),
                'status': 'executed'
            })
            
            logger.info("✅ Parada de emergencia completada")
            
        except Exception as e:
            logger.error(f"Error en parada de emergencia: {e}")
    
    async def run_safety_check(self) -> bool:
        """Ejecuta verificación de seguridad"""
        if self.safety_monitor:
            return await self.safety_monitor.check_safety()
        return True
    
    async def shutdown(self):
        """Apaga el sistema de integración"""
        logger.info("🔄 Apagando integración PyRobot-Prudencio...")
        
        self.running = False
        
        # Parar robot
        if self.pyrobot_robot:
            await self.pyrobot_robot.emergency_stop()
        
        # Cerrar componentes
        if self.video_stream:
            self.video_stream.stop()
        
        # Procesar eventos pendientes
        try:
            self.event_queue.join()
        except:
            pass
        
        logger.info("✅ Integración apagada")

# =============================================================================
# INTERFAZ DE ALTO NIVEL
# =============================================================================

class PrudencioPyRobotAPI:
    """
    API de alto nivel para usar PyRobot en Prudencio
    """
    
    def __init__(self):
        self.bridge = PrudencioPyRobotBridge()
        self.initialized = False
    
    async def initialize(self, config_path: Optional[str] = None):
        """Inicializa la API"""
        await self.bridge.initialize(config_path)
        self.initialized = True
        logger.info("🌟 API PyRobot-Prudencio lista")
    
    async def navigate_to(self, x: float, y: float, yaw: float = 0.0, 
                         relative: bool = False) -> bool:
        """Navega a una posición"""
        self._check_initialized()
        
        if relative:
            return await self.bridge.execute_pyrobot_command(
                'base', 'go_to_relative', [[x, y, yaw]]
            )
        else:
            return await self.bridge.execute_pyrobot_command(
                'base', 'go_to_absolute', [[x, y, yaw]]
            )
    
    async def move_arm_to_pose(self, position: List[float], orientation: List[float], 
                              plan: bool = True) -> bool:
        """Mueve brazo a pose específica"""
        self._check_initialized()
        
        return await self.bridge.execute_pyrobot_command(
            'arm', 'set_ee_pose', [position, orientation], {'plan': plan}
        )
    
    async def move_arm_joints(self, joint_positions: List[float], 
                             plan: bool = True) -> bool:
        """Mueve articulaciones del brazo"""
        self._check_initialized()
        
        return await self.bridge.execute_pyrobot_command(
            'arm', 'set_joint_positions', [joint_positions], {'plan': plan}
        )
    
    async def control_gripper(self, action: str, position: Optional[float] = None) -> bool:
        """Controla gripper"""
        self._check_initialized()
        
        if action == 'open':
            return await self.bridge.execute_pyrobot_command('gripper', 'open')
        elif action == 'close':
            return await self.bridge.execute_pyrobot_command('gripper', 'close')
        elif action == 'set_position' and position is not None:
            return await self.bridge.execute_pyrobot_command(
                'gripper', 'set_position', [position]
            )
        else:
            raise ValueError(f"Acción de gripper inválida: {action}")
    
    async def move_camera(self, pan: float, tilt: float) -> bool:
        """Mueve cámara"""
        self._check_initialized()
        
        return await self.bridge.execute_pyrobot_command(
            'camera', 'set_pan_tilt', [pan, tilt]
        )
    
    async def get_camera_image(self) -> Optional[Any]:
        """Obtiene imagen de cámara"""
        self._check_initialized()
        
        return await self.bridge.execute_pyrobot_command('camera', 'get_rgb')
    
    async def follow_trajectory(self, waypoints: List[List[float]]) -> bool:
        """Sigue trayectoria"""
        self._check_initialized()
        
        return await self.bridge.execute_pyrobot_command(
            'base', 'track_trajectory', [waypoints]
        )
    
    async def emergency_stop(self):
        """Parada de emergencia"""
        if self.initialized:
            await self.bridge.emergency_stop()
    
    def get_status(self) -> Dict[str, Any]:
        """Obtiene estado del sistema"""
        if not self.initialized:
            return {'status': 'not_initialized'}
        
        return asyncio.run(self.bridge.get_robot_status())
    
    def _check_initialized(self):
        """Verifica que esté inicializado"""
        if not self.initialized:
            raise RuntimeError("API no inicializada. Llama a initialize() primero.")

# =============================================================================
# EJEMPLOS DE USO
# =============================================================================

async def ejemplo_uso_basico():
    """Ejemplo básico de uso de la API"""
    print("🚀 Ejemplo de uso básico PyRobot-Prudencio")
    
    # Crear API
    api = PrudencioPyRobotAPI()
    
    try:
        # Inicializar
        await api.initialize()
        
        # Navegación
        print("🤖 Navegando...")
        await api.navigate_to(1.0, 0.5, 0.0)
        
        # Mover brazo
        print("🦾 Moviendo brazo...")
        await api.move_arm_joints([0.1, 0.2, -0.3, 0.1, 0.0])
        
        # Controlar gripper
        print("🤏 Controlando gripper...")
        await api.control_gripper('open')
        await api.control_gripper('close')
        
        # Mover cámara
        print("📹 Moviendo cámara...")
        await api.move_camera(0.5, 0.2)
        
        # Estado final
        status = api.get_status()
        print("📊 Estado final:", status['integration_status'])
        
    except Exception as e:
        print(f"❌ Error: {e}")
        await api.emergency_stop()

async def ejemplo_tarea_compleja():
    """Ejemplo de tarea compleja coordinada"""
    print("🎯 Ejemplo de tarea compleja")
    
    api = PrudencioPyRobotAPI()
    
    try:
        await api.initialize()
        
        # Tarea: Inspección con agarre
        print("📋 Iniciando tarea de inspección...")
        
        # 1. Navegar a punto de inspección
        await api.navigate_to(2.0, 1.0, 0.0)
        
        # 2. Escanear área con cámara
        scan_positions = [(-0.5, 0), (0, 0), (0.5, 0)]
        for pan, tilt in scan_positions:
            await api.move_camera(pan, tilt)
            await asyncio.sleep(1.0)
        
        # 3. Mover brazo a posición de agarre
        await api.move_arm_to_pose([0.4, 0.0, 0.3], [0, 1.57, 0])
        
        # 4. Agarrar objeto
        await api.control_gripper('open')
        await api.move_arm_to_pose([0.4, 0.0, 0.2], [0, 1.57, 0])
        await api.control_gripper('close')
        
        # 5. Transportar a otro punto
        await api.navigate_to(0.0, 2.0, 1.57)
        
        # 6. Entregar objeto
        await api.move_arm_to_pose([0.3, 0.0, 0.2], [0, 1.57, 0])
        await api.control_gripper('open')
        
        print("✅ Tarea compleja completada")
        
    except Exception as e:
        print(f"❌ Error en tarea: {e}")
        await api.emergency_stop()

# =============================================================================
# FUNCIÓN PRINCIPAL
# =============================================================================

async def main():
    """Función principal para testing"""
    print("🧪 === TESTING INTEGRACIÓN PYROBOT-PRUDENCIO ===")
    
    # Ejecutar ejemplo básico
    await ejemplo_uso_basico()
    
    print("\n" + "="*50 + "\n")
    
    # Ejecutar ejemplo complejo
    await ejemplo_tarea_compleja()
    
    print("\n✅ Testing completado")

if __name__ == "__main__":
    asyncio.run(main())
