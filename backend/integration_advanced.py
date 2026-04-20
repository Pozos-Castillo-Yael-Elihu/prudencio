"""
PRUDENCIO ROBOT - INTEGRACIÓN AVANZADA DE CAPACIDADES
====================================================

Módulo que integra todas las capacidades avanzadas de MediaPipe y CARLA
en el sistema existente de Prudencio, proporcionando una interfaz unificada
para acceder a visión artificial avanzada, simulación realista y navegación
autónoma.

FUNCIONALIDADES INTEGRADAS:
---------------------------
- **Visión Avanzada**: MediaPipe con detección facial, gestos, pose
- **Simulación Realista**: CARLA UE5 con sensores virtuales completos
- **Navegación Inteligente**: Pathfinding, SLAM, seguimiento de personas
- **Control Gestual**: Control del robot mediante gestos naturales
- **Análisis Holístico**: Comprensión completa del entorno
- **Modo Híbrido**: Real + Simulado para desarrollo y testing

AUTOR: YoyobubuXD (Yael Elihu Pozos Castillo)
VERSIÓN: 3.0 - Agosto 2025
"""

import asyncio
import cv2
import numpy as np
import logging
import time
import json
from typing import Dict, List, Optional, Tuple, Any, Union
from dataclasses import dataclass, asdict
from enum import Enum
import threading
from concurrent.futures import ThreadPoolExecutor

# Importar módulos avanzados
try:
    from backend.vision_advanced import (
        AdvancedVisionProcessor, GestureCommand, HolisticAnalysisResult,
        FaceAnalysisResult, HandAnalysisResult, PoseAnalysisResult
    )
    VISION_ADVANCED_AVAILABLE = True
except ImportError:
    VISION_ADVANCED_AVAILABLE = False
    logging.warning("Módulo de visión avanzada no disponible")

try:
    from backend.simulation_carla import (
        CarlaRobotSimulator, SimulationMode, WeatherCondition, 
        SensorData, RobotState, SensorConfig
    )
    CARLA_AVAILABLE = True
except ImportError:
    CARLA_AVAILABLE = False
    logging.warning("Simulador CARLA no disponible")

try:
    from backend.navigation_advanced import (
        NavigationSystem, NavigationMode, NavigationGoal, 
        PathPlanningAlgorithm, Obstacle
    )
    NAVIGATION_ADVANCED_AVAILABLE = True
except ImportError:
    NAVIGATION_ADVANCED_AVAILABLE = False
    logging.warning("Sistema de navegación avanzada no disponible")

# Importar módulos existentes del proyecto
from backend.ia_module import PrudencioIA
from backend.robot_controller import PrudencioRobotController
from backend.video_stream import VideoStream

logger = logging.getLogger(__name__)

class IntegrationMode(Enum):
    """Modos de integración disponibles"""
    REAL_ONLY = "real_only"
    SIMULATION_ONLY = "simulation_only"
    HYBRID = "hybrid"
    DEVELOPMENT = "development"

class AdvancedCapability(Enum):
    """Capacidades avanzadas disponibles"""
    MEDIAPIPE_VISION = "mediapipe_vision"
    CARLA_SIMULATION = "carla_simulation"
    ADVANCED_NAVIGATION = "advanced_navigation"
    GESTURE_CONTROL = "gesture_control"
    PERSON_FOLLOWING = "person_following"
    OBSTACLE_AVOIDANCE = "obstacle_avoidance"
    SLAM_MAPPING = "slam_mapping"

@dataclass
class IntegrationConfig:
    """Configuración de integración"""
    mode: IntegrationMode = IntegrationMode.HYBRID
    enabled_capabilities: List[AdvancedCapability] = None
    
    # Configuración MediaPipe
    enable_face_detection: bool = True
    enable_hand_tracking: bool = True
    enable_pose_estimation: bool = True
    enable_gesture_recognition: bool = True
    
    # Configuración CARLA
    carla_host: str = "localhost"
    carla_port: int = 2000
    enable_lidar: bool = True
    enable_cameras: bool = True
    enable_radar: bool = True
    
    # Configuración Navegación
    enable_autonomous_navigation: bool = True
    enable_gesture_control: bool = True
    enable_person_following: bool = True
    path_planning_algorithm: PathPlanningAlgorithm = PathPlanningAlgorithm.A_STAR
    
    def __post_init__(self):
        if self.enabled_capabilities is None:
            self.enabled_capabilities = [
                AdvancedCapability.MEDIAPIPE_VISION,
                AdvancedCapability.CARLA_SIMULATION,
                AdvancedCapability.ADVANCED_NAVIGATION,
                AdvancedCapability.GESTURE_CONTROL
            ]

@dataclass
class SystemState:
    """Estado completo del sistema integrado"""
    # Estado del robot
    robot_position: Tuple[float, float, float] = (0, 0, 0)
    robot_orientation: Tuple[float, float, float] = (0, 0, 0)
    robot_velocity: Tuple[float, float, float] = (0, 0, 0)
    
    # Estado de visión
    faces_detected: int = 0
    hands_detected: int = 0
    current_gesture: GestureCommand = GestureCommand.UNKNOWN
    person_in_view: bool = False
    
    # Estado de navegación
    current_goal: Optional[Tuple[float, float, float]] = None
    navigation_mode: NavigationMode = NavigationMode.MANUAL
    obstacles_detected: int = 0
    
    # Estado general
    is_active: bool = False
    last_update: float = 0.0
    errors: List[str] = None
    
    def __post_init__(self):
        if self.errors is None:
            self.errors = []

class PrudencioAdvancedIntegration:
    """
    Clase principal que integra todas las capacidades avanzadas
    en el sistema existente de Prudencio
    """
    
    def __init__(self, config: Optional[IntegrationConfig] = None):
        """
        Inicializa la integración avanzada
        
        Args:
            config: Configuración de integración
        """
        self.config = config or IntegrationConfig()
        
        # Componentes principales
        self.robot_controller = None
        self.ia_module = None
        self.video_stream = None
        
        # Componentes avanzados
        self.vision_processor = None
        self.carla_simulator = None
        self.navigation_system = None
        
        # Estado del sistema
        self.system_state = SystemState()
        self.is_running = False
        
        # Callbacks y eventos
        self.event_callbacks = {}
        self.command_queue = asyncio.Queue()
        
        # Estadísticas
        self.stats = {
            'integration_start_time': 0.0,
            'frames_processed': 0,
            'commands_executed': 0,
            'gestures_recognized': 0,
            'goals_completed': 0,
            'errors_count': 0
        }
        
        # Thread pool para operaciones intensivas
        self.executor = ThreadPoolExecutor(max_workers=4)
        
        logger.info("PrudencioAdvancedIntegration inicializado")

    async def initialize(self) -> bool:
        """
        Inicializa todos los componentes del sistema integrado
        
        Returns:
            bool: True si la inicialización fue exitosa
        """
        try:
            logger.info("Iniciando integración avanzada de Prudencio...")
            
            # Inicializar componentes básicos
            await self._initialize_core_components()
            
            # Inicializar componentes avanzados según configuración
            if AdvancedCapability.MEDIAPIPE_VISION in self.config.enabled_capabilities:
                await self._initialize_advanced_vision()
            
            if AdvancedCapability.CARLA_SIMULATION in self.config.enabled_capabilities:
                await self._initialize_carla_simulation()
            
            if AdvancedCapability.ADVANCED_NAVIGATION in self.config.enabled_capabilities:
                await self._initialize_advanced_navigation()
            
            # Verificar compatibilidad entre componentes
            await self._verify_component_compatibility()
            
            # Configurar callbacks y eventos
            await self._setup_event_system()
            
            self.stats['integration_start_time'] = time.time()
            self.system_state.is_active = True
            
            logger.info("Integración avanzada inicializada correctamente")
            return True
            
        except Exception as e:
            logger.error(f"Error inicializando integración: {e}")
            self.system_state.errors.append(f"Initialization error: {e}")
            return False

    async def _initialize_core_components(self):
        """Inicializa componentes básicos del sistema"""
        try:
            # Inicializar controlador de robot
            self.robot_controller = PrudencioRobotController()
            
            # Inicializar módulo de IA básico
            self.ia_module = PrudencioIA()
            
            # Inicializar stream de video si estamos en modo real o híbrido
            if self.config.mode in [IntegrationMode.REAL_ONLY, IntegrationMode.HYBRID]:
                self.video_stream = VideoStream(camera_url=0)
                
            logger.info("Componentes básicos inicializados")
            
        except Exception as e:
            logger.error(f"Error inicializando componentes básicos: {e}")
            raise

    async def _initialize_advanced_vision(self):
        """Inicializa el procesador de visión avanzada"""
        try:
            if not VISION_ADVANCED_AVAILABLE:
                logger.warning("Visión avanzada no disponible")
                return
            
            self.vision_processor = AdvancedVisionProcessor(
                enable_face_detection=self.config.enable_face_detection,
                enable_hand_tracking=self.config.enable_hand_tracking,
                enable_pose_estimation=self.config.enable_pose_estimation
            )
            
            logger.info("Procesador de visión avanzada inicializado")
            
        except Exception as e:
            logger.error(f"Error inicializando visión avanzada: {e}")
            raise

    async def _initialize_carla_simulation(self):
        """Inicializa el simulador CARLA"""
        try:
            if not CARLA_AVAILABLE:
                logger.warning("Simulador CARLA no disponible")
                return
            
            sensor_config = SensorConfig(
                enable_lidar=self.config.enable_lidar,
                enable_rgb_camera=self.config.enable_cameras,
                enable_radar=self.config.enable_radar
            )
            
            self.carla_simulator = CarlaRobotSimulator(
                host=self.config.carla_host,
                port=self.config.carla_port,
                sensor_config=sensor_config
            )
            
            # Conectar a CARLA si estamos en modo simulación
            if self.config.mode in [IntegrationMode.SIMULATION_ONLY, IntegrationMode.HYBRID]:
                if await self.carla_simulator.connect():
                    if await self.carla_simulator.spawn_robot():
                        logger.info("Robot virtual generado en CARLA")
                else:
                    logger.warning("No se pudo conectar a CARLA")
            
            logger.info("Simulador CARLA inicializado")
            
        except Exception as e:
            logger.error(f"Error inicializando CARLA: {e}")
            raise

    async def _initialize_advanced_navigation(self):
        """Inicializa el sistema de navegación avanzada"""
        try:
            if not NAVIGATION_ADVANCED_AVAILABLE:
                logger.warning("Navegación avanzada no disponible")
                return
            
            self.navigation_system = NavigationSystem(
                vision_processor=self.vision_processor,
                carla_simulator=self.carla_simulator
            )
            
            # Configurar algoritmo de planificación
            self.navigation_system.path_algorithm = self.config.path_planning_algorithm
            
            logger.info("Sistema de navegación avanzada inicializado")
            
        except Exception as e:
            logger.error(f"Error inicializando navegación: {e}")
            raise

    async def _verify_component_compatibility(self):
        """Verifica compatibilidad entre componentes"""
        try:
            compatibility_issues = []
            
            # Verificar que tenemos al menos una fuente de video
            if not self.video_stream and not self.carla_simulator:
                compatibility_issues.append("No hay fuente de video disponible")
            
            # Verificar navegación con control gestual
            if (AdvancedCapability.GESTURE_CONTROL in self.config.enabled_capabilities and
                not self.vision_processor):
                compatibility_issues.append("Control gestual requiere procesador de visión")
            
            # Verificar seguimiento de personas
            if (AdvancedCapability.PERSON_FOLLOWING in self.config.enabled_capabilities and
                not self.vision_processor):
                compatibility_issues.append("Seguimiento de personas requiere procesador de visión")
            
            if compatibility_issues:
                for issue in compatibility_issues:
                    logger.warning(f"Problema de compatibilidad: {issue}")
                    self.system_state.errors.append(issue)
            
            logger.info("Verificación de compatibilidad completada")
            
        except Exception as e:
            logger.error(f"Error verificando compatibilidad: {e}")

    async def _setup_event_system(self):
        """Configura el sistema de eventos y callbacks"""
        try:
            # Configurar callbacks de navegación
            if self.navigation_system:
                self.navigation_system.collision_callback = self._on_collision_detected
                self.navigation_system.waypoint_reached_callback = self._on_waypoint_reached
                self.navigation_system.state_change_callback = self._on_navigation_state_change
            
            logger.info("Sistema de eventos configurado")
            
        except Exception as e:
            logger.error(f"Error configurando eventos: {e}")

    async def start_system(self):
        """Inicia el sistema integrado completo"""
        try:
            if not self.system_state.is_active:
                logger.error("Sistema no inicializado")
                return False
            
            self.is_running = True
            
            # Crear tareas para cada componente
            tasks = []
            
            # Tarea principal de procesamiento
            tasks.append(asyncio.create_task(self._main_processing_loop()))
            
            # Tarea de procesamiento de comandos
            tasks.append(asyncio.create_task(self._command_processing_loop()))
            
            # Tarea de sistema de navegación (si está disponible)
            if self.navigation_system:
                tasks.append(asyncio.create_task(self.navigation_system.start_navigation_system()))
            
            # Tarea de monitoreo del sistema
            tasks.append(asyncio.create_task(self._system_monitoring_loop()))
            
            logger.info("Sistema integrado iniciado")
            
            # Ejecutar todas las tareas
            await asyncio.gather(*tasks, return_exceptions=True)
            
        except Exception as e:
            logger.error(f"Error ejecutando sistema: {e}")
        finally:
            self.is_running = False

    async def _main_processing_loop(self):
        """Loop principal de procesamiento"""
        while self.is_running:
            try:
                # Obtener frame de video
                frame = await self._get_current_frame()
                
                if frame is not None:
                    # Procesar con visión avanzada
                    analysis_result = None
                    if self.vision_processor:
                        analysis_result = await self.vision_processor.process_frame_complete(frame)
                        await self._process_vision_results(analysis_result)
                    
                    # Procesar con IA básica (compatibilidad)
                    if self.ia_module:
                        basic_results = await self._process_basic_ia(frame)
                        await self._integrate_basic_results(basic_results)
                    
                    # Actualizar estado del sistema
                    await self._update_system_state(analysis_result)
                    
                    self.stats['frames_processed'] += 1
                
                await asyncio.sleep(0.05)  # 20 FPS
                
            except Exception as e:
                logger.error(f"Error en loop principal: {e}")
                self.stats['errors_count'] += 1
                await asyncio.sleep(1.0)

    async def _get_current_frame(self) -> Optional[np.ndarray]:
        """Obtiene el frame actual según el modo de operación"""
        try:
            if self.config.mode == IntegrationMode.SIMULATION_ONLY:
                # Solo CARLA
                if self.carla_simulator:
                    sensor_data = self.carla_simulator.get_sensor_data()
                    return sensor_data.rgb_image
            
            elif self.config.mode == IntegrationMode.REAL_ONLY:
                # Solo cámara real
                if self.video_stream:
                    return self.video_stream.get_frame()
            
            elif self.config.mode == IntegrationMode.HYBRID:
                # Priorizar CARLA si está disponible, sino cámara real
                if self.carla_simulator:
                    sensor_data = self.carla_simulator.get_sensor_data()
                    if sensor_data.rgb_image is not None:
                        return sensor_data.rgb_image
                
                if self.video_stream:
                    return self.video_stream.get_frame()
            
            return None
            
        except Exception as e:
            logger.error(f"Error obteniendo frame: {e}")
            return None

    async def _process_vision_results(self, analysis_result: HolisticAnalysisResult):
        """Procesa resultados del análisis de visión avanzada"""
        try:
            if not analysis_result:
                return
            
            # Actualizar estadísticas de detección
            if analysis_result.face.detected:
                self.system_state.faces_detected += 1
                self.system_state.person_in_view = True
            
            if analysis_result.left_hand.detected or analysis_result.right_hand.detected:
                self.system_state.hands_detected += 1
            
            # Procesar gestos detectados
            if analysis_result.primary_gesture != GestureCommand.UNKNOWN:
                self.system_state.current_gesture = analysis_result.primary_gesture
                await self._handle_gesture_command(analysis_result.primary_gesture)
                self.stats['gestures_recognized'] += 1
            
            # Emitir eventos de detección
            await self._emit_event('vision_processed', {
                'faces': analysis_result.face.detected,
                'hands': analysis_result.left_hand.detected or analysis_result.right_hand.detected,
                'gesture': analysis_result.primary_gesture.value,
                'scene_description': analysis_result.scene_description
            })
            
        except Exception as e:
            logger.error(f"Error procesando resultados de visión: {e}")

    async def _process_basic_ia(self, frame: np.ndarray) -> Dict[str, Any]:
        """Procesa frame con IA básica para compatibilidad"""
        try:
            if self.ia_module:
                # Usar el módulo de IA existente
                results = {}
                
                # Simular procesamiento básico
                # En implementación real, usaría los métodos del ia_module
                results['objects'] = []
                results['faces'] = []
                
                return results
            
            return {}
            
        except Exception as e:
            logger.error(f"Error en IA básica: {e}")
            return {}

    async def _integrate_basic_results(self, basic_results: Dict[str, Any]):
        """Integra resultados de IA básica con sistema avanzado"""
        try:
            # Combinar resultados básicos con avanzados
            # Esto permite mantener compatibilidad con código existente
            
            if 'faces' in basic_results:
                # Integrar detección facial básica
                pass
            
            if 'objects' in basic_results:
                # Integrar detección de objetos básica
                pass
            
        except Exception as e:
            logger.error(f"Error integrando resultados básicos: {e}")

    async def _handle_gesture_command(self, gesture: GestureCommand):
        """Maneja comandos gestuales detectados"""
        try:
            if AdvancedCapability.GESTURE_CONTROL not in self.config.enabled_capabilities:
                return
            
            # Mapear gestos a comandos del robot
            command_mapping = {
                GestureCommand.STOP: ('stop', {}),
                GestureCommand.FORWARD: ('move_forward', {'duration': 2.0}),
                GestureCommand.BACKWARD: ('move_backward', {'duration': 2.0}),
                GestureCommand.LEFT: ('turn_left', {'duration': 1.0}),
                GestureCommand.RIGHT: ('turn_right', {'duration': 1.0}),
                GestureCommand.FOLLOW_ME: ('enable_follow_mode', {}),
                GestureCommand.TAKE_PHOTO: ('take_photo', {}),
                GestureCommand.THUMBS_UP: ('acknowledge', {}),
            }
            
            if gesture in command_mapping:
                command, params = command_mapping[gesture]
                await self.command_queue.put(('gesture', command, params))
                
                logger.info(f"Comando gestual: {gesture.value} -> {command}")
            
        except Exception as e:
            logger.error(f"Error manejando comando gestual: {e}")

    async def _command_processing_loop(self):
        """Loop de procesamiento de comandos"""
        while self.is_running:
            try:
                # Obtener comando de la cola
                command_data = await asyncio.wait_for(
                    self.command_queue.get(), timeout=1.0
                )
                
                command_type, command, params = command_data
                
                # Ejecutar comando según el tipo
                if command_type == 'gesture':
                    await self._execute_gesture_command(command, params)
                elif command_type == 'navigation':
                    await self._execute_navigation_command(command, params)
                elif command_type == 'system':
                    await self._execute_system_command(command, params)
                
                self.stats['commands_executed'] += 1
                
            except asyncio.TimeoutError:
                continue
            except Exception as e:
                logger.error(f"Error procesando comando: {e}")

    async def _execute_gesture_command(self, command: str, params: Dict[str, Any]):
        """Ejecuta comando gestual en el robot"""
        try:
            if command == 'stop':
                await self._robot_stop()
            elif command == 'move_forward':
                await self._robot_move_forward(params.get('duration', 1.0))
            elif command == 'move_backward':
                await self._robot_move_backward(params.get('duration', 1.0))
            elif command == 'turn_left':
                await self._robot_turn_left(params.get('duration', 1.0))
            elif command == 'turn_right':
                await self._robot_turn_right(params.get('duration', 1.0))
            elif command == 'enable_follow_mode':
                await self._enable_follow_mode()
            elif command == 'take_photo':
                await self._take_photo()
            elif command == 'acknowledge':
                await self._robot_acknowledge()
            
        except Exception as e:
            logger.error(f"Error ejecutando comando gestual {command}: {e}")

    async def _robot_stop(self):
        """Detiene el robot"""
        try:
            # Detener en simulación
            if self.carla_simulator:
                await self.carla_simulator.stop()
            
            # Detener robot real
            if self.robot_controller:
                await self.robot_controller.stop()
            
            # Detener navegación
            if self.navigation_system:
                await self.navigation_system.emergency_stop()
            
            logger.info("Robot detenido")
            
        except Exception as e:
            logger.error(f"Error deteniendo robot: {e}")

    async def _robot_move_forward(self, duration: float):
        """Mueve robot hacia adelante"""
        try:
            if self.carla_simulator:
                await self.carla_simulator.move_forward(duration=duration)
            
            if self.robot_controller:
                await self.robot_controller.move_forward(duration=duration)
            
            logger.info(f"Robot moviendo hacia adelante por {duration}s")
            
        except Exception as e:
            logger.error(f"Error moviendo robot hacia adelante: {e}")

    async def _robot_move_backward(self, duration: float):
        """Mueve robot hacia atrás"""
        try:
            if self.carla_simulator:
                await self.carla_simulator.move_backward(duration=duration)
            
            if self.robot_controller:
                await self.robot_controller.move_backward(duration=duration)
            
            logger.info(f"Robot moviendo hacia atrás por {duration}s")
            
        except Exception as e:
            logger.error(f"Error moviendo robot hacia atrás: {e}")

    async def _robot_turn_left(self, duration: float):
        """Gira robot a la izquierda"""
        try:
            if self.carla_simulator:
                await self.carla_simulator.turn_left(duration=duration)
            
            if self.robot_controller:
                await self.robot_controller.turn_left(duration=duration)
            
            logger.info(f"Robot girando a la izquierda por {duration}s")
            
        except Exception as e:
            logger.error(f"Error girando robot a la izquierda: {e}")

    async def _robot_turn_right(self, duration: float):
        """Gira robot a la derecha"""
        try:
            if self.carla_simulator:
                await self.carla_simulator.turn_right(duration=duration)
            
            if self.robot_controller:
                await self.robot_controller.turn_right(duration=duration)
            
            logger.info(f"Robot girando a la derecha por {duration}s")
            
        except Exception as e:
            logger.error(f"Error girando robot a la derecha: {e}")

    async def _enable_follow_mode(self):
        """Activa modo de seguimiento de persona"""
        try:
            if self.navigation_system:
                await self.navigation_system.set_navigation_mode(NavigationMode.FOLLOW_PERSON)
                logger.info("Modo seguimiento de persona activado")
            
        except Exception as e:
            logger.error(f"Error activando modo seguimiento: {e}")

    async def _take_photo(self):
        """Toma una foto"""
        try:
            frame = await self._get_current_frame()
            if frame is not None:
                # Guardar foto con timestamp
                timestamp = int(time.time())
                filename = f"photo_{timestamp}.jpg"
                cv2.imwrite(filename, frame)
                logger.info(f"Foto guardada: {filename}")
            
        except Exception as e:
            logger.error(f"Error tomando foto: {e}")

    async def _robot_acknowledge(self):
        """Robot responde a confirmación"""
        try:
            # Aquí se podría añadir una respuesta sonora o visual
            logger.info("Robot: ¡Comando recibido!")
            
        except Exception as e:
            logger.error(f"Error en reconocimiento: {e}")

    async def _update_system_state(self, analysis_result: Optional[HolisticAnalysisResult]):
        """Actualiza el estado completo del sistema"""
        try:
            # Actualizar posición del robot
            if self.carla_simulator:
                robot_state = self.carla_simulator.get_robot_state()
                self.system_state.robot_position = robot_state.position
                self.system_state.robot_orientation = robot_state.rotation
                self.system_state.robot_velocity = robot_state.velocity
            
            # Actualizar estado de navegación
            if self.navigation_system:
                nav_stats = self.navigation_system.get_navigation_stats()
                self.system_state.current_goal = nav_stats.get('current_goal')
                self.system_state.navigation_mode = NavigationMode(nav_stats.get('current_mode', 'manual'))
                self.system_state.obstacles_detected = nav_stats.get('detected_obstacles', 0)
            
            # Actualizar timestamp
            self.system_state.last_update = time.time()
            
        except Exception as e:
            logger.error(f"Error actualizando estado del sistema: {e}")

    async def _system_monitoring_loop(self):
        """Loop de monitoreo del sistema"""
        while self.is_running:
            try:
                # Verificar salud de componentes
                component_health = await self._check_component_health()
                
                # Registrar estadísticas cada 30 segundos
                if int(time.time()) % 30 == 0:
                    await self._log_system_stats()
                
                # Verificar errores críticos
                if len(self.system_state.errors) > 10:
                    logger.warning("Muchos errores acumulados, considerando reinicio")
                
                await asyncio.sleep(5.0)  # Monitoreo cada 5 segundos
                
            except Exception as e:
                logger.error(f"Error en monitoreo: {e}")
                await asyncio.sleep(10.0)

    async def _check_component_health(self) -> Dict[str, bool]:
        """Verifica salud de todos los componentes"""
        health = {}
        
        try:
            # Verificar componentes básicos
            health['robot_controller'] = self.robot_controller is not None
            health['ia_module'] = self.ia_module is not None
            health['video_stream'] = self.video_stream is not None
            
            # Verificar componentes avanzados
            health['vision_processor'] = self.vision_processor is not None
            health['carla_simulator'] = (self.carla_simulator is not None and 
                                       self.carla_simulator.vehicle is not None)
            health['navigation_system'] = (self.navigation_system is not None and 
                                         self.navigation_system.is_navigating)
            
            return health
            
        except Exception as e:
            logger.error(f"Error verificando salud: {e}")
            return {}

    async def _log_system_stats(self):
        """Registra estadísticas del sistema"""
        try:
            runtime = time.time() - self.stats['integration_start_time']
            
            stats_msg = (
                f"Estadísticas del Sistema - Runtime: {runtime:.1f}s | "
                f"Frames: {self.stats['frames_processed']} | "
                f"Comandos: {self.stats['commands_executed']} | "
                f"Gestos: {self.stats['gestures_recognized']} | "
                f"Errores: {self.stats['errors_count']}"
            )
            
            logger.info(stats_msg)
            
        except Exception as e:
            logger.error(f"Error registrando estadísticas: {e}")

    # Callbacks de eventos
    async def _on_collision_detected(self, collision_data):
        """Callback para detección de colisión"""
        logger.warning("Colisión detectada!")
        await self._robot_stop()
        await self._emit_event('collision_detected', {'intensity': collision_data.normal_impulse})

    async def _on_waypoint_reached(self, waypoint):
        """Callback para waypoint alcanzado"""
        logger.info(f"Waypoint alcanzado: {waypoint}")
        self.stats['goals_completed'] += 1
        await self._emit_event('waypoint_reached', {'position': waypoint.transform.location})

    async def _on_navigation_state_change(self, old_state, new_state):
        """Callback para cambio de estado de navegación"""
        logger.info(f"Estado de navegación: {old_state} -> {new_state}")
        await self._emit_event('navigation_state_changed', {
            'old_state': old_state,
            'new_state': new_state
        })

    async def _emit_event(self, event_name: str, event_data: Dict[str, Any]):
        """Emite evento a callbacks registrados"""
        try:
            if event_name in self.event_callbacks:
                for callback in self.event_callbacks[event_name]:
                    await callback(event_data)
        except Exception as e:
            logger.error(f"Error emitiendo evento {event_name}: {e}")

    # API pública
    def register_event_callback(self, event_name: str, callback: Callable):
        """Registra callback para evento específico"""
        if event_name not in self.event_callbacks:
            self.event_callbacks[event_name] = []
        self.event_callbacks[event_name].append(callback)

    async def add_navigation_goal(self, position: Tuple[float, float, float], 
                                tolerance: float = 1.0):
        """Añade objetivo de navegación"""
        if self.navigation_system:
            goal = NavigationGoal(position=position, tolerance=tolerance)
            await self.navigation_system.add_navigation_goal(goal)

    async def execute_manual_command(self, command: str, params: Dict[str, Any] = None):
        """Ejecuta comando manual en el sistema"""
        params = params or {}
        await self.command_queue.put(('system', command, params))

    def get_system_state(self) -> SystemState:
        """Obtiene estado actual del sistema"""
        return self.system_state

    def get_system_stats(self) -> Dict[str, Any]:
        """Obtiene estadísticas del sistema"""
        return {
            **self.stats,
            'runtime': time.time() - self.stats['integration_start_time'],
            'fps': self.stats['frames_processed'] / max(1, time.time() - self.stats['integration_start_time']),
            'system_state': asdict(self.system_state)
        }

    async def stop_system(self):
        """Detiene el sistema integrado"""
        try:
            self.is_running = False
            
            # Detener robot
            await self._robot_stop()
            
            # Limpiar recursos
            if self.navigation_system:
                await self.navigation_system.stop_navigation_system()
            
            if self.carla_simulator:
                await self.carla_simulator.cleanup()
            
            if self.vision_processor:
                self.vision_processor.cleanup()
            
            if self.video_stream:
                self.video_stream.stop()
            
            # Cerrar thread pool
            self.executor.shutdown(wait=True)
            
            self.system_state.is_active = False
            
            logger.info("Sistema integrado detenido")
            
        except Exception as e:
            logger.error(f"Error deteniendo sistema: {e}")

# =============================================================================
# FUNCIONES DE UTILIDAD PARA MIGRACIÓN
# =============================================================================

def create_default_integration() -> PrudencioAdvancedIntegration:
    """Crea integración con configuración por defecto"""
    config = IntegrationConfig(
        mode=IntegrationMode.HYBRID,
        enabled_capabilities=[
            AdvancedCapability.MEDIAPIPE_VISION,
            AdvancedCapability.GESTURE_CONTROL,
            AdvancedCapability.PERSON_FOLLOWING
        ]
    )
    return PrudencioAdvancedIntegration(config)

def create_simulation_only_integration() -> PrudencioAdvancedIntegration:
    """Crea integración solo para simulación"""
    config = IntegrationConfig(
        mode=IntegrationMode.SIMULATION_ONLY,
        enabled_capabilities=[
            AdvancedCapability.CARLA_SIMULATION,
            AdvancedCapability.ADVANCED_NAVIGATION,
            AdvancedCapability.OBSTACLE_AVOIDANCE
        ]
    )
    return PrudencioAdvancedIntegration(config)

def create_development_integration() -> PrudencioAdvancedIntegration:
    """Crea integración para desarrollo con todas las capacidades"""
    config = IntegrationConfig(
        mode=IntegrationMode.DEVELOPMENT,
        enabled_capabilities=list(AdvancedCapability)
    )
    return PrudencioAdvancedIntegration(config)

async def migrate_existing_system(existing_main_module) -> PrudencioAdvancedIntegration:
    """
    Migra sistema existente a integración avanzada
    
    Args:
        existing_main_module: Módulo principal existente
        
    Returns:
        Instancia de integración avanzada
    """
    try:
        # Crear integración con capacidades compatibles
        integration = create_default_integration()
        
        # Inicializar integración
        if await integration.initialize():
            logger.info("Migración a sistema avanzado completada")
            return integration
        else:
            logger.error("Error en migración")
            return None
            
    except Exception as e:
        logger.error(f"Error migrando sistema: {e}")
        return None

# =============================================================================
# EJEMPLO DE USO COMPLETO
# =============================================================================

if __name__ == "__main__":
    async def main():
        """Ejemplo completo de uso del sistema integrado"""
        try:
            # Crear configuración personalizada
            config = IntegrationConfig(
                mode=IntegrationMode.HYBRID,
                enabled_capabilities=[
                    AdvancedCapability.MEDIAPIPE_VISION,
                    AdvancedCapability.CARLA_SIMULATION,
                    AdvancedCapability.ADVANCED_NAVIGATION,
                    AdvancedCapability.GESTURE_CONTROL,
                    AdvancedCapability.PERSON_FOLLOWING
                ],
                enable_gesture_recognition=True,
                enable_autonomous_navigation=True
            )
            
            # Crear e inicializar sistema
            integration = PrudencioAdvancedIntegration(config)
            
            # Registrar callbacks de eventos
            async def on_gesture_detected(event_data):
                print(f"Gesto detectado: {event_data['gesture']}")
            
            async def on_collision(event_data):
                print(f"¡COLISIÓN! Intensidad: {event_data['intensity']}")
            
            integration.register_event_callback('vision_processed', on_gesture_detected)
            integration.register_event_callback('collision_detected', on_collision)
            
            # Inicializar sistema
            if await integration.initialize():
                print("Sistema integrado inicializado correctamente")
                
                # Añadir algunos objetivos de navegación
                await integration.add_navigation_goal((10.0, 0.0, 0.0))
                await integration.add_navigation_goal((10.0, 10.0, 0.0))
                await integration.add_navigation_goal((0.0, 10.0, 0.0))
                
                # Ejecutar sistema por tiempo limitado
                system_task = asyncio.create_task(integration.start_system())
                
                # Monitorear por 60 segundos
                for i in range(60):
                    stats = integration.get_system_stats()
                    print(f"FPS: {stats['fps']:.1f}, Comandos: {stats['commands_executed']}")
                    await asyncio.sleep(1.0)
                
                # Detener sistema
                await integration.stop_system()
                system_task.cancel()
                
                print("Demostración completada")
                
            else:
                print("Error inicializando sistema")
                
        except Exception as e:
            print(f"Error en demostración: {e}")

    # Ejecutar ejemplo
    asyncio.run(main())
