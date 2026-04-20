"""
PRUDENCIO ROBOT - SISTEMA DE NAVEGACIÓN AVANZADA
===============================================

Sistema de navegación inteligente que combina las capacidades de MediaPipe
para detección de gestos y CARLA para simulación física, creando un robot
capaz de navegar autónomamente y responder a comandos gestuales.

FUNCIONALIDADES INTEGRADAS:
---------------------------
- **Navegación Autónoma**: Pathfinding con A* y RRT*
- **Control Gestual**: Comandos de movimiento mediante gestos
- **Simulación Física**: Integración con CARLA para realismo
- **Obstacle Avoidance**: Evitación de obstáculos en tiempo real
- **SLAM Básico**: Mapeo y localización simultánea
- **Seguimiento de Persona**: Follow-me mode con detección facial
- **Planificación de Ruta**: Rutas optimizadas con múltiples criterios

AUTOR: YoyobubuXD (Yael Elihu Pozos Castillo)
VERSIÓN: 3.0 - Agosto 2025
"""

import asyncio
import numpy as np
import cv2
import math
import time
import logging
from typing import Dict, List, Optional, Tuple, Any, Callable
from dataclasses import dataclass
from enum import Enum
import heapq
from collections import deque
import json

# Importar módulos propios
from backend.vision_advanced import (
    AdvancedVisionProcessor, GestureCommand, HolisticAnalysisResult
)
from backend.simulation_carla import (
    CarlaRobotSimulator, SimulationMode, WeatherCondition, SensorData, RobotState
)

logger = logging.getLogger(__name__)

class NavigationMode(Enum):
    """Modos de navegación disponibles"""
    MANUAL = "manual"
    AUTONOMOUS = "autonomous"
    GESTURE_CONTROL = "gesture_control"
    FOLLOW_PERSON = "follow_person"
    PATROL = "patrol"
    EXPLORATION = "exploration"

class PathPlanningAlgorithm(Enum):
    """Algoritmos de planificación de ruta"""
    A_STAR = "a_star"
    RRT = "rrt"
    RRT_STAR = "rrt_star"
    DIJKSTRA = "dijkstra"
    POTENTIAL_FIELD = "potential_field"

@dataclass
class NavigationGoal:
    """Objetivo de navegación"""
    position: Tuple[float, float, float]
    orientation: Optional[Tuple[float, float, float]] = None
    tolerance: float = 1.0
    priority: int = 0
    timeout: Optional[float] = None
    callback: Optional[Callable] = None

@dataclass
class Obstacle:
    """Representación de un obstáculo"""
    position: Tuple[float, float, float]
    size: Tuple[float, float, float]
    velocity: Tuple[float, float, float] = (0, 0, 0)
    is_dynamic: bool = False
    confidence: float = 1.0

@dataclass
class MapCell:
    """Celda del mapa de ocupación"""
    x: int
    y: int
    occupancy_probability: float = 0.5
    visited: bool = False
    last_updated: float = 0.0

class NavigationSystem:
    """
    Sistema de navegación avanzada que integra MediaPipe y CARLA
    """
    
    def __init__(self,
                 vision_processor: Optional[AdvancedVisionProcessor] = None,
                 carla_simulator: Optional[CarlaRobotSimulator] = None,
                 map_resolution: float = 0.1,
                 map_size: Tuple[int, int] = (1000, 1000)):
        """
        Inicializa el sistema de navegación
        
        Args:
            vision_processor: Procesador de visión avanzada
            carla_simulator: Simulador CARLA
            map_resolution: Resolución del mapa en metros por celda
            map_size: Tamaño del mapa en celdas
        """
        self.vision_processor = vision_processor or AdvancedVisionProcessor()
        self.carla_simulator = carla_simulator
        self.map_resolution = map_resolution
        self.map_size = map_size
        
        # Estado de navegación
        self.current_mode = NavigationMode.MANUAL
        self.navigation_goals = deque()
        self.current_goal = None
        self.is_navigating = False
        
        # Mapa de ocupación (SLAM básico)
        self.occupancy_grid = np.full(map_size, 0.5, dtype=np.float32)
        self.robot_position = (0.0, 0.0, 0.0)
        self.robot_orientation = (0.0, 0.0, 0.0)
        
        # Detección de obstáculos
        self.detected_obstacles = []
        self.obstacle_threshold = 2.0  # metros
        
        # Control gestual
        self.gesture_enabled = True
        self.last_gesture_time = 0
        self.gesture_cooldown = 1.0  # segundos
        
        # Seguimiento de persona
        self.follow_target = None
        self.follow_distance = 2.0  # metros
        self.person_tracking_enabled = False
        
        # Configuración de algoritmos
        self.path_algorithm = PathPlanningAlgorithm.A_STAR
        self.max_speed = 2.0  # m/s
        self.max_acceleration = 1.0  # m/s²
        self.turning_radius = 0.5  # metros
        
        # Historial de navegación
        self.path_history = deque(maxlen=1000)
        self.navigation_stats = {
            'total_distance': 0.0,
            'goals_reached': 0,
            'obstacles_avoided': 0,
            'gesture_commands': 0
        }
        
        logger.info("NavigationSystem inicializado")

    async def start_navigation_system(self):
        """Inicia el sistema de navegación"""
        try:
            self.is_navigating = True
            
            # Crear tareas asíncronas para cada componente
            tasks = [
                asyncio.create_task(self._vision_processing_loop()),
                asyncio.create_task(self._navigation_control_loop()),
                asyncio.create_task(self._obstacle_detection_loop()),
                asyncio.create_task(self._goal_management_loop())
            ]
            
            logger.info("Sistema de navegación iniciado")
            
            # Ejecutar todas las tareas concurrentemente
            await asyncio.gather(*tasks)
            
        except Exception as e:
            logger.error(f"Error en sistema de navegación: {e}")
        finally:
            self.is_navigating = False

    async def _vision_processing_loop(self):
        """Loop principal de procesamiento de visión"""
        while self.is_navigating:
            try:
                if self.carla_simulator:
                    sensor_data = self.carla_simulator.get_sensor_data()
                    
                    if sensor_data.rgb_image is not None:
                        # Procesar frame con MediaPipe
                        analysis_result = await self.vision_processor.process_frame_complete(
                            sensor_data.rgb_image
                        )
                        
                        # Procesar comandos gestuales
                        if self.gesture_enabled:
                            await self._process_gesture_commands(analysis_result)
                        
                        # Actualizar seguimiento de persona
                        if self.person_tracking_enabled:
                            await self._update_person_tracking(analysis_result)
                        
                        # Actualizar detección de obstáculos visuales
                        await self._update_visual_obstacles(analysis_result, sensor_data)
                
                await asyncio.sleep(0.1)  # 10 Hz
                
            except Exception as e:
                logger.error(f"Error en loop de visión: {e}")
                await asyncio.sleep(1.0)

    async def _navigation_control_loop(self):
        """Loop principal de control de navegación"""
        while self.is_navigating:
            try:
                if self.current_goal and self.carla_simulator:
                    # Obtener estado actual del robot
                    robot_state = self.carla_simulator.get_robot_state()
                    self.robot_position = robot_state.position
                    self.robot_orientation = robot_state.rotation
                    
                    # Actualizar mapa de ocupación
                    await self._update_occupancy_map(robot_state)
                    
                    # Planificar y ejecutar movimiento
                    await self._execute_navigation_step()
                
                await asyncio.sleep(0.05)  # 20 Hz
                
            except Exception as e:
                logger.error(f"Error en loop de navegación: {e}")
                await asyncio.sleep(1.0)

    async def _obstacle_detection_loop(self):
        """Loop de detección de obstáculos"""
        while self.is_navigating:
            try:
                if self.carla_simulator:
                    sensor_data = self.carla_simulator.get_sensor_data()
                    
                    # Actualizar obstáculos desde LiDAR
                    if sensor_data.lidar_points is not None:
                        await self._process_lidar_obstacles(sensor_data.lidar_points)
                    
                    # Actualizar obstáculos desde Radar
                    if sensor_data.radar_detections:
                        await self._process_radar_obstacles(sensor_data.radar_detections)
                
                await asyncio.sleep(0.2)  # 5 Hz
                
            except Exception as e:
                logger.error(f"Error en detección de obstáculos: {e}")
                await asyncio.sleep(1.0)

    async def _goal_management_loop(self):
        """Loop de gestión de objetivos"""
        while self.is_navigating:
            try:
                # Verificar si se alcanzó el objetivo actual
                if self.current_goal:
                    distance_to_goal = self._calculate_distance(
                        self.robot_position, self.current_goal.position
                    )
                    
                    if distance_to_goal <= self.current_goal.tolerance:
                        await self._goal_reached()
                
                # Obtener siguiente objetivo si no hay uno activo
                if not self.current_goal and self.navigation_goals:
                    self.current_goal = self.navigation_goals.popleft()
                    logger.info(f"Nuevo objetivo: {self.current_goal.position}")
                
                await asyncio.sleep(0.5)  # 2 Hz
                
            except Exception as e:
                logger.error(f"Error en gestión de objetivos: {e}")
                await asyncio.sleep(1.0)

    async def _process_gesture_commands(self, analysis_result: HolisticAnalysisResult):
        """Procesa comandos gestuales detectados"""
        try:
            current_time = time.time()
            
            # Verificar cooldown de gestos
            if current_time - self.last_gesture_time < self.gesture_cooldown:
                return
            
            primary_gesture = analysis_result.primary_gesture
            
            if primary_gesture != GestureCommand.UNKNOWN:
                self.last_gesture_time = current_time
                self.navigation_stats['gesture_commands'] += 1
                
                logger.info(f"Gesto detectado: {primary_gesture.value}")
                
                # Mapear gestos a comandos de navegación
                if primary_gesture == GestureCommand.STOP:
                    await self.emergency_stop()
                
                elif primary_gesture == GestureCommand.FORWARD:
                    await self._add_relative_goal(2.0, 0.0)
                
                elif primary_gesture == GestureCommand.BACKWARD:
                    await self._add_relative_goal(-2.0, 0.0)
                
                elif primary_gesture == GestureCommand.LEFT:
                    await self._add_relative_goal(0.0, 2.0)
                
                elif primary_gesture == GestureCommand.RIGHT:
                    await self._add_relative_goal(0.0, -2.0)
                
                elif primary_gesture == GestureCommand.FOLLOW_ME:
                    await self._start_person_following(analysis_result)
                
                elif primary_gesture == GestureCommand.THUMBS_UP:
                    await self._confirm_current_goal()
                
                elif primary_gesture == GestureCommand.WAVE_HELLO:
                    await self._greet_person()
        
        except Exception as e:
            logger.error(f"Error procesando comando gestual: {e}")

    async def _start_person_following(self, analysis_result: HolisticAnalysisResult):
        """Inicia el modo de seguimiento de persona"""
        try:
            if analysis_result.face.detected:
                self.person_tracking_enabled = True
                self.current_mode = NavigationMode.FOLLOW_PERSON
                self.follow_target = analysis_result.face.bbox
                
                # Limpiar objetivos actuales
                self.navigation_goals.clear()
                self.current_goal = None
                
                logger.info("Modo seguimiento de persona activado")
        
        except Exception as e:
            logger.error(f"Error iniciando seguimiento: {e}")

    async def _update_person_tracking(self, analysis_result: HolisticAnalysisResult):
        """Actualiza el seguimiento de persona"""
        try:
            if not self.person_tracking_enabled:
                return
            
            if analysis_result.face.detected and analysis_result.face.bbox:
                # Calcular posición relativa de la persona
                bbox = analysis_result.face.bbox
                frame_center_x = 400  # Asumiendo frame de 800x600
                face_center_x = bbox[0] + bbox[2] / 2
                
                # Calcular offset lateral
                lateral_offset = (face_center_x - frame_center_x) / frame_center_x
                
                # Estimar distancia basada en tamaño de cara
                face_area = bbox[2] * bbox[3]
                estimated_distance = max(self.follow_distance, 1000 / math.sqrt(face_area))
                
                # Crear objetivo de seguimiento
                goal_x = self.robot_position[0] + estimated_distance * math.cos(self.robot_orientation[1])
                goal_y = self.robot_position[1] + estimated_distance * math.sin(self.robot_orientation[1])
                
                # Ajustar por offset lateral
                goal_y += lateral_offset * 2.0
                
                follow_goal = NavigationGoal(
                    position=(goal_x, goal_y, self.robot_position[2]),
                    tolerance=0.5,
                    priority=10
                )
                
                # Reemplazar objetivo actual si es de seguimiento
                if not self.current_goal or self.current_mode == NavigationMode.FOLLOW_PERSON:
                    self.current_goal = follow_goal
            
            else:
                # Persona perdida, detener seguimiento
                if self.person_tracking_enabled:
                    logger.info("Persona perdida, deteniendo seguimiento")
                    self.person_tracking_enabled = False
                    self.current_mode = NavigationMode.AUTONOMOUS
                    await self.carla_simulator.stop()
        
        except Exception as e:
            logger.error(f"Error en seguimiento de persona: {e}")

    async def _update_visual_obstacles(self, analysis_result: HolisticAnalysisResult, 
                                     sensor_data: SensorData):
        """Actualiza obstáculos detectados visualmente"""
        try:
            # Limpiar obstáculos antiguos
            self.detected_obstacles = [
                obs for obs in self.detected_obstacles 
                if time.time() - obs.last_updated < 5.0
            ]
            
            # Usar datos de profundidad para detectar obstáculos
            if sensor_data.depth_image is not None:
                obstacles = self._extract_obstacles_from_depth(sensor_data.depth_image)
                self.detected_obstacles.extend(obstacles)
        
        except Exception as e:
            logger.error(f"Error actualizando obstáculos visuales: {e}")

    def _extract_obstacles_from_depth(self, depth_image: np.ndarray) -> List[Obstacle]:
        """Extrae obstáculos de imagen de profundidad"""
        obstacles = []
        
        try:
            # Filtrar píxeles cercanos (potenciales obstáculos)
            close_pixels = np.where(depth_image < self.obstacle_threshold)
            
            if len(close_pixels[0]) > 100:  # Mínimo de píxeles para ser considerado obstáculo
                # Agrupar píxeles cercanos en clusters
                clusters = self._cluster_pixels(close_pixels, depth_image)
                
                for cluster in clusters:
                    # Calcular posición 3D del obstáculo
                    avg_y, avg_x = np.mean(cluster, axis=0)
                    avg_depth = np.mean([depth_image[int(y), int(x)] for y, x in cluster])
                    
                    # Convertir a coordenadas del robot
                    obstacle_x = avg_depth * math.cos(math.atan2(avg_x - 400, 400))
                    obstacle_y = avg_depth * math.sin(math.atan2(avg_x - 400, 400))
                    
                    obstacle = Obstacle(
                        position=(
                            self.robot_position[0] + obstacle_x,
                            self.robot_position[1] + obstacle_y,
                            self.robot_position[2]
                        ),
                        size=(0.5, 0.5, 1.0),  # Tamaño estimado
                        is_dynamic=False,
                        confidence=0.7
                    )
                    
                    obstacles.append(obstacle)
        
        except Exception as e:
            logger.error(f"Error extrayendo obstáculos: {e}")
        
        return obstacles

    def _cluster_pixels(self, pixels: Tuple[np.ndarray, np.ndarray], 
                       depth_image: np.ndarray) -> List[List[Tuple[int, int]]]:
        """Agrupa píxeles cercanos en clusters"""
        # Implementación simplificada de clustering
        # En una versión completa se usaría DBSCAN o similar
        clusters = []
        visited = set()
        
        for i in range(len(pixels[0])):
            y, x = pixels[0][i], pixels[1][i]
            
            if (y, x) in visited:
                continue
            
            # Iniciar nuevo cluster
            cluster = [(y, x)]
            queue = deque([(y, x)])
            visited.add((y, x))
            
            while queue and len(cluster) < 1000:  # Limitar tamaño de cluster
                cy, cx = queue.popleft()
                
                # Verificar vecinos
                for dy in [-1, 0, 1]:
                    for dx in [-1, 0, 1]:
                        ny, nx = cy + dy, cx + dx
                        
                        if (0 <= ny < depth_image.shape[0] and 
                            0 <= nx < depth_image.shape[1] and
                            (ny, nx) not in visited and
                            depth_image[ny, nx] < self.obstacle_threshold):
                            
                            visited.add((ny, nx))
                            cluster.append((ny, nx))
                            queue.append((ny, nx))
            
            if len(cluster) > 50:  # Mínimo tamaño de cluster
                clusters.append(cluster)
        
        return clusters

    async def _process_lidar_obstacles(self, lidar_points: np.ndarray):
        """Procesa obstáculos detectados por LiDAR"""
        try:
            # Filtrar puntos por distancia
            close_points = lidar_points[lidar_points[:, 0] < self.obstacle_threshold]
            
            if len(close_points) > 0:
                # Agrupar puntos en obstáculos
                # Implementación simplificada - en producción usar clustering 3D
                for point in close_points[::10]:  # Submuestrear para rendimiento
                    x, y, z, intensity = point
                    
                    # Convertir a coordenadas globales
                    global_x = self.robot_position[0] + x
                    global_y = self.robot_position[1] + y
                    global_z = self.robot_position[2] + z
                    
                    obstacle = Obstacle(
                        position=(global_x, global_y, global_z),
                        size=(0.2, 0.2, 0.2),
                        is_dynamic=False,
                        confidence=intensity
                    )
                    
                    self.detected_obstacles.append(obstacle)
        
        except Exception as e:
            logger.error(f"Error procesando LiDAR: {e}")

    async def _process_radar_obstacles(self, radar_detections: List[Dict]):
        """Procesa obstáculos detectados por Radar"""
        try:
            for detection in radar_detections:
                # Convertir coordenadas polares a cartesianas
                azimuth = detection['azimuth']
                depth = detection['depth']
                velocity = detection['velocity']
                
                x = depth * math.cos(azimuth)
                y = depth * math.sin(azimuth)
                
                # Convertir a coordenadas globales
                global_x = self.robot_position[0] + x
                global_y = self.robot_position[1] + y
                
                obstacle = Obstacle(
                    position=(global_x, global_y, self.robot_position[2]),
                    size=(1.0, 1.0, 1.5),  # Tamaño típico de vehículo
                    velocity=(velocity, 0, 0),
                    is_dynamic=abs(velocity) > 0.1,
                    confidence=0.9
                )
                
                self.detected_obstacles.append(obstacle)
        
        except Exception as e:
            logger.error(f"Error procesando Radar: {e}")

    async def _update_occupancy_map(self, robot_state: RobotState):
        """Actualiza el mapa de ocupación (SLAM básico)"""
        try:
            # Convertir posición del robot a coordenadas de mapa
            map_x = int(robot_state.position[0] / self.map_resolution + self.map_size[0] // 2)
            map_y = int(robot_state.position[1] / self.map_resolution + self.map_size[1] // 2)
            
            if (0 <= map_x < self.map_size[0] and 0 <= map_y < self.map_size[1]):
                # Marcar posición actual como libre
                self.occupancy_grid[map_y, map_x] = 0.0
                
                # Actualizar celdas alrededor basándose en sensores
                sensor_data = self.carla_simulator.get_sensor_data()
                
                if sensor_data.lidar_points is not None:
                    await self._update_map_from_lidar(sensor_data.lidar_points, map_x, map_y)
        
        except Exception as e:
            logger.error(f"Error actualizando mapa: {e}")

    async def _update_map_from_lidar(self, lidar_points: np.ndarray, 
                                   robot_map_x: int, robot_map_y: int):
        """Actualiza mapa usando datos de LiDAR"""
        try:
            for point in lidar_points[::5]:  # Submuestrear
                x, y, z, intensity = point
                
                # Convertir a coordenadas de mapa
                point_map_x = int(x / self.map_resolution + robot_map_x)
                point_map_y = int(y / self.map_resolution + robot_map_y)
                
                if (0 <= point_map_x < self.map_size[0] and 
                    0 <= point_map_y < self.map_size[1]):
                    
                    # Marcar como ocupado si hay suficiente intensidad
                    if intensity > 0.5:
                        self.occupancy_grid[point_map_y, point_map_x] = min(
                            1.0, self.occupancy_grid[point_map_y, point_map_x] + 0.1
                        )
                    else:
                        # Raytracing simple - marcar línea como libre
                        self._mark_line_free(robot_map_x, robot_map_y, point_map_x, point_map_y)
        
        except Exception as e:
            logger.error(f"Error actualizando mapa con LiDAR: {e}")

    def _mark_line_free(self, x0: int, y0: int, x1: int, y1: int):
        """Marca línea como libre usando algoritmo de Bresenham"""
        try:
            dx = abs(x1 - x0)
            dy = abs(y1 - y0)
            x, y = x0, y0
            n = 1 + dx + dy
            x_inc = 1 if x1 > x0 else -1
            y_inc = 1 if y1 > y0 else -1
            error = dx - dy
            
            dx *= 2
            dy *= 2
            
            for _ in range(n):
                if (0 <= x < self.map_size[0] and 0 <= y < self.map_size[1]):
                    self.occupancy_grid[y, x] = max(
                        0.0, self.occupancy_grid[y, x] - 0.05
                    )
                
                if error > 0:
                    x += x_inc
                    error -= dy
                else:
                    y += y_inc
                    error += dx
        
        except Exception as e:
            logger.error(f"Error marcando línea libre: {e}")

    async def _execute_navigation_step(self):
        """Ejecuta un paso de navegación hacia el objetivo"""
        try:
            if not self.current_goal or not self.carla_simulator:
                return
            
            # Planificar ruta al objetivo
            path = await self._plan_path_to_goal()
            
            if not path:
                logger.warning("No se pudo planificar ruta al objetivo")
                return
            
            # Obtener siguiente waypoint
            next_waypoint = path[0] if len(path) > 1 else self.current_goal.position
            
            # Calcular control necesario
            control_commands = self._calculate_control_commands(next_waypoint)
            
            # Verificar obstáculos en la ruta
            if await self._check_path_safety(next_waypoint):
                await self._execute_control_commands(control_commands)
            else:
                # Replantear ruta evitando obstáculos
                logger.info("Obstáculo detectado, replanificando ruta")
                await self._handle_obstacle_avoidance()
        
        except Exception as e:
            logger.error(f"Error en paso de navegación: {e}")

    async def _plan_path_to_goal(self) -> List[Tuple[float, float, float]]:
        """Planifica ruta al objetivo usando algoritmo seleccionado"""
        try:
            if self.path_algorithm == PathPlanningAlgorithm.A_STAR:
                return await self._plan_a_star()
            elif self.path_algorithm == PathPlanningAlgorithm.RRT:
                return await self._plan_rrt()
            elif self.path_algorithm == PathPlanningAlgorithm.POTENTIAL_FIELD:
                return await self._plan_potential_field()
            else:
                # Línea recta como fallback
                return [self.robot_position, self.current_goal.position]
        
        except Exception as e:
            logger.error(f"Error planificando ruta: {e}")
            return []

    async def _plan_a_star(self) -> List[Tuple[float, float, float]]:
        """Implementa planificación A*"""
        try:
            # Convertir posiciones a coordenadas de mapa
            start_map = self._world_to_map(self.robot_position)
            goal_map = self._world_to_map(self.current_goal.position)
            
            # Implementación A* simplificada
            open_set = []
            heapq.heappush(open_set, (0, start_map))
            came_from = {}
            g_score = {start_map: 0}
            f_score = {start_map: self._heuristic(start_map, goal_map)}
            
            while open_set:
                current = heapq.heappop(open_set)[1]
                
                if current == goal_map:
                    # Reconstruir ruta
                    path = []
                    while current in came_from:
                        path.append(self._map_to_world(current))
                        current = came_from[current]
                    path.reverse()
                    return path
                
                for neighbor in self._get_neighbors(current):
                    if not self._is_valid_cell(neighbor):
                        continue
                    
                    tentative_g_score = g_score[current] + self._distance(current, neighbor)
                    
                    if neighbor not in g_score or tentative_g_score < g_score[neighbor]:
                        came_from[neighbor] = current
                        g_score[neighbor] = tentative_g_score
                        f_score[neighbor] = g_score[neighbor] + self._heuristic(neighbor, goal_map)
                        
                        if neighbor not in [item[1] for item in open_set]:
                            heapq.heappush(open_set, (f_score[neighbor], neighbor))
            
            return []  # No se encontró ruta
        
        except Exception as e:
            logger.error(f"Error en A*: {e}")
            return []

    async def _plan_potential_field(self) -> List[Tuple[float, float, float]]:
        """Implementa planificación por campos potenciales"""
        try:
            path = [self.robot_position]
            current_pos = np.array(self.robot_position[:2])
            goal_pos = np.array(self.current_goal.position[:2])
            
            max_steps = 100
            step_size = 0.5
            
            for _ in range(max_steps):
                # Fuerza atractiva hacia el objetivo
                to_goal = goal_pos - current_pos
                goal_distance = np.linalg.norm(to_goal)
                
                if goal_distance < self.current_goal.tolerance:
                    break
                
                attractive_force = to_goal / goal_distance
                
                # Fuerzas repulsivas de obstáculos
                repulsive_force = np.array([0.0, 0.0])
                
                for obstacle in self.detected_obstacles:
                    obs_pos = np.array(obstacle.position[:2])
                    to_obstacle = current_pos - obs_pos
                    obstacle_distance = np.linalg.norm(to_obstacle)
                    
                    if obstacle_distance < self.obstacle_threshold:
                        repulsive_force += (to_obstacle / obstacle_distance) * \
                                         (1.0 / obstacle_distance - 1.0 / self.obstacle_threshold)
                
                # Combinar fuerzas
                total_force = attractive_force + repulsive_force * 2.0
                total_force = total_force / np.linalg.norm(total_force) * step_size
                
                # Actualizar posición
                current_pos += total_force
                path.append((current_pos[0], current_pos[1], self.robot_position[2]))
            
            return path
        
        except Exception as e:
            logger.error(f"Error en campos potenciales: {e}")
            return []

    def _world_to_map(self, position: Tuple[float, float, float]) -> Tuple[int, int]:
        """Convierte coordenadas del mundo a coordenadas de mapa"""
        map_x = int(position[0] / self.map_resolution + self.map_size[0] // 2)
        map_y = int(position[1] / self.map_resolution + self.map_size[1] // 2)
        return (map_x, map_y)

    def _map_to_world(self, map_coords: Tuple[int, int]) -> Tuple[float, float, float]:
        """Convierte coordenadas de mapa a coordenadas del mundo"""
        world_x = (map_coords[0] - self.map_size[0] // 2) * self.map_resolution
        world_y = (map_coords[1] - self.map_size[1] // 2) * self.map_resolution
        return (world_x, world_y, 0.0)

    def _is_valid_cell(self, map_coords: Tuple[int, int]) -> bool:
        """Verifica si una celda del mapa es válida y navegable"""
        x, y = map_coords
        
        if not (0 <= x < self.map_size[0] and 0 <= y < self.map_size[1]):
            return False
        
        # Verificar probabilidad de ocupación
        return self.occupancy_grid[y, x] < 0.7

    def _get_neighbors(self, map_coords: Tuple[int, int]) -> List[Tuple[int, int]]:
        """Obtiene vecinos válidos de una celda"""
        x, y = map_coords
        neighbors = []
        
        for dx in [-1, 0, 1]:
            for dy in [-1, 0, 1]:
                if dx == 0 and dy == 0:
                    continue
                
                neighbor = (x + dx, y + dy)
                if self._is_valid_cell(neighbor):
                    neighbors.append(neighbor)
        
        return neighbors

    def _heuristic(self, a: Tuple[int, int], b: Tuple[int, int]) -> float:
        """Función heurística para A* (distancia euclidiana)"""
        return math.sqrt((a[0] - b[0])**2 + (a[1] - b[1])**2)

    def _distance(self, a: Tuple[int, int], b: Tuple[int, int]) -> float:
        """Calcula distancia entre dos puntos del mapa"""
        return math.sqrt((a[0] - b[0])**2 + (a[1] - b[1])**2)

    def _calculate_control_commands(self, target_position: Tuple[float, float, float]) -> Dict[str, float]:
        """Calcula comandos de control para alcanzar posición objetivo"""
        try:
            # Calcular vector hacia objetivo
            dx = target_position[0] - self.robot_position[0]
            dy = target_position[1] - self.robot_position[1]
            
            # Distancia al objetivo
            distance = math.sqrt(dx**2 + dy**2)
            
            # Ángulo hacia el objetivo
            target_angle = math.atan2(dy, dx)
            current_angle = math.radians(self.robot_orientation[1])  # Yaw
            
            # Diferencia angular
            angle_diff = target_angle - current_angle
            
            # Normalizar ángulo
            while angle_diff > math.pi:
                angle_diff -= 2 * math.pi
            while angle_diff < -math.pi:
                angle_diff += 2 * math.pi
            
            # Calcular throttle y steering
            throttle = min(0.8, distance / 5.0)  # Reducir velocidad cerca del objetivo
            steer = np.clip(angle_diff * 2.0, -1.0, 1.0)
            
            return {
                'throttle': throttle,
                'steer': steer,
                'brake': 0.0,
                'distance_to_target': distance,
                'angle_to_target': angle_diff
            }
        
        except Exception as e:
            logger.error(f"Error calculando comandos: {e}")
            return {'throttle': 0.0, 'steer': 0.0, 'brake': 1.0}

    async def _check_path_safety(self, next_position: Tuple[float, float, float]) -> bool:
        """Verifica si la ruta es segura (sin obstáculos)"""
        try:
            # Verificar obstáculos en línea recta al siguiente waypoint
            current_pos = np.array(self.robot_position[:2])
            next_pos = np.array(next_position[:2])
            
            # Crear puntos intermedios
            num_points = 10
            for i in range(num_points):
                t = i / (num_points - 1)
                check_pos = current_pos + t * (next_pos - current_pos)
                
                # Verificar obstáculos cerca de este punto
                for obstacle in self.detected_obstacles:
                    obs_pos = np.array(obstacle.position[:2])
                    distance = np.linalg.norm(check_pos - obs_pos)
                    
                    if distance < 1.0:  # Margen de seguridad
                        return False
            
            return True
        
        except Exception as e:
            logger.error(f"Error verificando seguridad: {e}")
            return False

    async def _execute_control_commands(self, commands: Dict[str, float]):
        """Ejecuta comandos de control en el simulador"""
        try:
            if self.carla_simulator and self.carla_simulator.vehicle:
                import carla
                
                control = carla.VehicleControl()
                control.throttle = commands['throttle']
                control.steer = commands['steer']
                control.brake = commands['brake']
                control.hand_brake = False
                control.reverse = False
                
                self.carla_simulator.vehicle.apply_control(control)
                
                # Actualizar estadísticas
                if commands['distance_to_target'] > 0:
                    self.navigation_stats['total_distance'] += commands['distance_to_target'] * 0.05
        
        except Exception as e:
            logger.error(f"Error ejecutando comandos: {e}")

    async def _handle_obstacle_avoidance(self):
        """Maneja evitación de obstáculos"""
        try:
            self.navigation_stats['obstacles_avoided'] += 1
            
            # Estrategia simple: girar hasta encontrar camino libre
            for angle_offset in [30, -30, 60, -60, 90, -90]:
                test_angle = math.radians(self.robot_orientation[1] + angle_offset)
                test_x = self.robot_position[0] + 2.0 * math.cos(test_angle)
                test_y = self.robot_position[1] + 2.0 * math.sin(test_angle)
                
                if await self._check_path_safety((test_x, test_y, self.robot_position[2])):
                    # Crear objetivo temporal para evitar obstáculo
                    avoidance_goal = NavigationGoal(
                        position=(test_x, test_y, self.robot_position[2]),
                        tolerance=0.5,
                        priority=5
                    )
                    
                    # Insertar al inicio de la cola
                    self.navigation_goals.appendleft(self.current_goal)
                    self.current_goal = avoidance_goal
                    
                    logger.info(f"Evitando obstáculo con ángulo {angle_offset}°")
                    return
            
            # Si no se encuentra camino, detenerse
            await self.emergency_stop()
            logger.warning("No se encontró ruta de evitación, deteniendo robot")
        
        except Exception as e:
            logger.error(f"Error en evitación de obstáculos: {e}")

    async def _goal_reached(self):
        """Maneja cuando se alcanza un objetivo"""
        try:
            if self.current_goal and self.current_goal.callback:
                self.current_goal.callback()
            
            self.navigation_stats['goals_reached'] += 1
            logger.info(f"Objetivo alcanzado: {self.current_goal.position}")
            
            self.current_goal = None
            
            # Detenerse brevemente al alcanzar objetivo
            if self.carla_simulator:
                await self.carla_simulator.stop()
                await asyncio.sleep(0.5)
        
        except Exception as e:
            logger.error(f"Error manejando objetivo alcanzado: {e}")

    # Métodos públicos de la API
    async def add_navigation_goal(self, goal: NavigationGoal):
        """Añade un objetivo de navegación a la cola"""
        self.navigation_goals.append(goal)
        logger.info(f"Objetivo añadido: {goal.position}")

    async def emergency_stop(self):
        """Detiene inmediatamente el robot"""
        try:
            if self.carla_simulator:
                await self.carla_simulator.stop()
            
            # Limpiar objetivos
            self.navigation_goals.clear()
            self.current_goal = None
            self.current_mode = NavigationMode.MANUAL
            
            logger.warning("Parada de emergencia activada")
        
        except Exception as e:
            logger.error(f"Error en parada de emergencia: {e}")

    async def set_navigation_mode(self, mode: NavigationMode):
        """Cambia el modo de navegación"""
        self.current_mode = mode
        
        if mode == NavigationMode.GESTURE_CONTROL:
            self.gesture_enabled = True
        elif mode == NavigationMode.FOLLOW_PERSON:
            self.person_tracking_enabled = True
            
        logger.info(f"Modo de navegación cambiado a: {mode.value}")

    async def _add_relative_goal(self, forward_distance: float, lateral_distance: float):
        """Añade objetivo relativo a la posición actual"""
        try:
            current_angle = math.radians(self.robot_orientation[1])
            
            # Calcular posición objetivo
            goal_x = self.robot_position[0] + forward_distance * math.cos(current_angle) - lateral_distance * math.sin(current_angle)
            goal_y = self.robot_position[1] + forward_distance * math.sin(current_angle) + lateral_distance * math.cos(current_angle)
            
            goal = NavigationGoal(
                position=(goal_x, goal_y, self.robot_position[2]),
                tolerance=0.5,
                priority=1
            )
            
            await self.add_navigation_goal(goal)
        
        except Exception as e:
            logger.error(f"Error añadiendo objetivo relativo: {e}")

    async def _confirm_current_goal(self):
        """Confirma el objetivo actual (gesto de pulgar arriba)"""
        if self.current_goal:
            logger.info("Objetivo confirmado por gesto")
        else:
            logger.info("No hay objetivo activo para confirmar")

    async def _greet_person(self):
        """Responde a saludo (gesto de saludo)"""
        logger.info("Saludo detectado - respondiendo")
        # Aquí se podría añadir una respuesta de saludo del robot

    def _calculate_distance(self, pos1: Tuple[float, float, float], 
                          pos2: Tuple[float, float, float]) -> float:
        """Calcula distancia euclidiana entre dos posiciones"""
        return math.sqrt(
            (pos1[0] - pos2[0])**2 + 
            (pos1[1] - pos2[1])**2 + 
            (pos1[2] - pos2[2])**2
        )

    def get_navigation_stats(self) -> Dict[str, Any]:
        """Obtiene estadísticas de navegación"""
        return {
            **self.navigation_stats,
            'current_mode': self.current_mode.value,
            'active_goals': len(self.navigation_goals),
            'current_goal': self.current_goal.position if self.current_goal else None,
            'robot_position': self.robot_position,
            'detected_obstacles': len(self.detected_obstacles)
        }

    async def stop_navigation_system(self):
        """Detiene el sistema de navegación"""
        self.is_navigating = False
        await self.emergency_stop()
        logger.info("Sistema de navegación detenido")

# =============================================================================
# EJEMPLO DE USO INTEGRADO
# =============================================================================

if __name__ == "__main__":
    async def main():
        """Ejemplo completo de uso del sistema de navegación avanzada"""
        try:
            # Inicializar componentes
            vision_processor = AdvancedVisionProcessor()
            carla_simulator = CarlaRobotSimulator()
            navigation_system = NavigationSystem(vision_processor, carla_simulator)
            
            # Conectar a CARLA
            if await carla_simulator.connect():
                if await carla_simulator.spawn_robot():
                    
                    # Configurar entorno
                    await carla_simulator.set_weather(WeatherCondition.CLEAR)
                    await carla_simulator.spawn_traffic(num_vehicles=20, num_pedestrians=10)
                    
                    # Activar control gestual
                    await navigation_system.set_navigation_mode(NavigationMode.GESTURE_CONTROL)
                    
                    # Añadir algunos objetivos de ejemplo
                    goals = [
                        NavigationGoal(position=(50.0, 0.0, 0.0), tolerance=2.0),
                        NavigationGoal(position=(50.0, 50.0, 0.0), tolerance=2.0),
                        NavigationGoal(position=(0.0, 50.0, 0.0), tolerance=2.0),
                        NavigationGoal(position=(0.0, 0.0, 0.0), tolerance=2.0)
                    ]
                    
                    for goal in goals:
                        await navigation_system.add_navigation_goal(goal)
                    
                    # Iniciar sistema de navegación
                    logger.info("Iniciando sistema de navegación integrado...")
                    
                    # Ejecutar por tiempo limitado (para demo)
                    navigation_task = asyncio.create_task(navigation_system.start_navigation_system())
                    
                    # Monitoreo de estado
                    for i in range(300):  # 30 segundos de demo
                        stats = navigation_system.get_navigation_stats()
                        logger.info(f"Stats: {stats}")
                        
                        await asyncio.sleep(0.1)
                    
                    # Detener sistema
                    await navigation_system.stop_navigation_system()
                    navigation_task.cancel()
                    
                    # Limpiar recursos
                    await carla_simulator.cleanup()
                    vision_processor.cleanup()
                    
                    logger.info("Demo completada")
                    
        except Exception as e:
            logger.error(f"Error en demo: {e}")

    # Ejecutar demo
    asyncio.run(main())
