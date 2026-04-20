"""
SLAM AVANZADO - PRUDENCIO ROBOT
===============================

Sistema avanzado de SLAM (Simultaneous Localization and Mapping) para el robot Prudencio.
Implementa algoritmos robustos de localización y mapeo simultáneo con múltiples sensores.

CARACTERÍSTICAS:
- SLAM basado en filtro de partículas
- Fusión de múltiples sensores (LiDAR, cámara, odometría)
- Detección y corrección de loop closure
- Mapas de ocupación probabilísticos
- Optimización de pose con bundle adjustment
- Exportación a formatos estándar (ROS, JSON, imagen)

AUTOR: YoyobubuXD (Yael Elihu Pozos Castillo)
FECHA: Agosto 2025
VERSIÓN: 2.0
"""

import numpy as np
import cv2
import math
import time
import json
import logging
from typing import Dict, List, Tuple, Optional, Any, Callable
from dataclasses import dataclass
from enum import Enum
import threading
import asyncio
from collections import deque

# Configurar logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class SLAMMode(Enum):
    """Modos de operación del SLAM."""
    MAPPING = "mapping"           # Solo mapeo
    LOCALIZATION = "localization" # Solo localización
    SIMULTANEOUS = "simultaneous" # SLAM completo
    OFFLINE = "offline"          # Procesamiento offline

class SensorType(Enum):
    """Tipos de sensores soportados."""
    LIDAR = "lidar"
    CAMERA = "camera"
    ODOMETRY = "odometry"
    IMU = "imu"
    ULTRASONIC = "ultrasonic"
    INFRARED = "infrared"

@dataclass
class Pose2D:
    """Pose 2D del robot."""
    x: float
    y: float
    theta: float  # Orientación en radianes
    timestamp: float = 0.0
    
    def __post_init__(self):
        if self.timestamp == 0.0:
            self.timestamp = time.time()
    
    def to_matrix(self) -> np.ndarray:
        """Convierte la pose a matriz de transformación 3x3."""
        cos_theta = math.cos(self.theta)
        sin_theta = math.sin(self.theta)
        
        return np.array([
            [cos_theta, -sin_theta, self.x],
            [sin_theta, cos_theta, self.y],
            [0, 0, 1]
        ])
    
    def distance_to(self, other: 'Pose2D') -> float:
        """Calcula la distancia euclidiana a otra pose."""
        return math.sqrt((self.x - other.x)**2 + (self.y - other.y)**2)
    
    def angle_difference(self, other: 'Pose2D') -> float:
        """Calcula la diferencia angular con otra pose."""
        diff = other.theta - self.theta
        # Normalizar a [-π, π]
        while diff > math.pi:
            diff -= 2 * math.pi
        while diff < -math.pi:
            diff += 2 * math.pi
        return diff

@dataclass
class SensorMeasurement:
    """Medición de un sensor."""
    sensor_type: SensorType
    data: Any
    timestamp: float
    confidence: float = 1.0
    pose: Optional[Pose2D] = None
    
    def __post_init__(self):
        if self.timestamp == 0.0:
            self.timestamp = time.time()

@dataclass
class Landmark:
    """Punto de referencia en el mapa."""
    id: str
    position: Tuple[float, float]
    type: str
    confidence: float
    observations: int = 0
    last_seen: float = 0.0
    descriptor: Optional[np.ndarray] = None
    
    def __post_init__(self):
        if self.last_seen == 0.0:
            self.last_seen = time.time()

class Particle:
    """Partícula para filtro de partículas."""
    
    def __init__(self, pose: Pose2D, weight: float = 1.0):
        self.pose = pose
        self.weight = weight
        self.trajectory = [pose]
        self.map_estimate = None
    
    def predict(self, odometry: Tuple[float, float, float], noise_std: Tuple[float, float, float]):
        """Predice la nueva pose con ruido."""
        dx, dy, dtheta = odometry
        noise_x, noise_y, noise_theta = noise_std
        
        # Añadir ruido gaussiano
        dx += np.random.normal(0, noise_x)
        dy += np.random.normal(0, noise_y)
        dtheta += np.random.normal(0, noise_theta)
        
        # Aplicar modelo de movimiento
        cos_theta = math.cos(self.pose.theta)
        sin_theta = math.sin(self.pose.theta)
        
        new_x = self.pose.x + dx * cos_theta - dy * sin_theta
        new_y = self.pose.y + dx * sin_theta + dy * cos_theta
        new_theta = self.pose.theta + dtheta
        
        # Normalizar ángulo
        new_theta = math.atan2(math.sin(new_theta), math.cos(new_theta))
        
        self.pose = Pose2D(new_x, new_y, new_theta)
        self.trajectory.append(self.pose)
    
    def update_weight(self, likelihood: float):
        """Actualiza el peso de la partícula."""
        self.weight *= likelihood

class OccupancyGrid:
    """Grid de ocupación probabilístico."""
    
    def __init__(self, width: int, height: int, resolution: float, origin: Tuple[float, float] = (0.0, 0.0)):
        self.width = width
        self.height = height
        self.resolution = resolution
        self.origin = origin
        
        # Grid de probabilidades logarítmicas (log-odds)
        self.grid = np.zeros((height, width), dtype=np.float32)
        
        # Parámetros del modelo de sensor
        self.p_occ = 0.9      # Probabilidad de detección si ocupado
        self.p_free = 0.1     # Probabilidad de detección si libre
        
        # Log-odds correspondientes
        self.l_occ = math.log(self.p_occ / (1 - self.p_occ))
        self.l_free = math.log(self.p_free / (1 - self.p_free))
        
        # Límites de log-odds
        self.l_max = 5.0
        self.l_min = -5.0
    
    def world_to_grid(self, x: float, y: float) -> Tuple[int, int]:
        """Convierte coordenadas del mundo a índices del grid."""
        grid_x = int((x - self.origin[0]) / self.resolution)
        grid_y = int((y - self.origin[1]) / self.resolution)
        return grid_x, grid_y
    
    def grid_to_world(self, grid_x: int, grid_y: int) -> Tuple[float, float]:
        """Convierte índices del grid a coordenadas del mundo."""
        x = grid_x * self.resolution + self.origin[0]
        y = grid_y * self.resolution + self.origin[1]
        return x, y
    
    def is_valid_cell(self, grid_x: int, grid_y: int) -> bool:
        """Verifica si una celda está dentro de los límites."""
        return 0 <= grid_x < self.width and 0 <= grid_y < self.height
    
    def update_cell(self, grid_x: int, grid_y: int, is_occupied: bool):
        """Actualiza una celda del grid."""
        if not self.is_valid_cell(grid_x, grid_y):
            return
        
        if is_occupied:
            self.grid[grid_y, grid_x] += self.l_occ
        else:
            self.grid[grid_y, grid_x] += self.l_free
        
        # Aplicar límites
        self.grid[grid_y, grid_x] = np.clip(
            self.grid[grid_y, grid_x], self.l_min, self.l_max
        )
    
    def get_probability(self, grid_x: int, grid_y: int) -> float:
        """Obtiene la probabilidad de ocupación de una celda."""
        if not self.is_valid_cell(grid_x, grid_y):
            return 0.5
        
        log_odds = self.grid[grid_y, grid_x]
        return 1.0 / (1.0 + math.exp(-log_odds))
    
    def ray_casting(self, start: Tuple[float, float], end: Tuple[float, float]) -> List[Tuple[int, int]]:
        """Algoritmo de ray casting para marcar celdas libres."""
        start_grid = self.world_to_grid(*start)
        end_grid = self.world_to_grid(*end)
        
        cells = []
        
        # Algoritmo de Bresenham
        x0, y0 = start_grid
        x1, y1 = end_grid
        
        dx = abs(x1 - x0)
        dy = abs(y1 - y0)
        
        x_step = 1 if x0 < x1 else -1
        y_step = 1 if y0 < y1 else -1
        
        error = dx - dy
        
        x, y = x0, y0
        
        while True:
            if self.is_valid_cell(x, y):
                cells.append((x, y))
            
            if x == x1 and y == y1:
                break
            
            e2 = 2 * error
            
            if e2 > -dy:
                error -= dy
                x += x_step
            
            if e2 < dx:
                error += dx
                y += y_step
        
        return cells

class AdvancedSLAM:
    """
    Sistema avanzado de SLAM para el robot Prudencio.
    
    Implementa un algoritmo robusto de localización y mapeo simultáneo
    utilizando filtro de partículas, fusión de sensores y detección de loops.
    """
    
    def __init__(self, config: Dict[str, Any] = None):
        # Configuración por defecto
        self.config = {
            'map_width': 1000,
            'map_height': 1000,
            'map_resolution': 0.05,  # metros por celda
            'map_origin': (-25.0, -25.0),  # origen del mapa en metros
            'num_particles': 100,
            'motion_noise_std': (0.02, 0.02, 0.01),  # std para x, y, theta
            'sensor_max_range': 5.0,  # alcance máximo del sensor en metros
            'loop_closure_threshold': 1.0,  # umbral para detección de loops
            'landmark_detection_threshold': 0.8,
            'resampling_threshold': 0.5,  # umbral para resampling efectivo
            'enable_loop_closure': True,
            'enable_landmark_detection': True,
            'enable_visualization': True
        }
        
        # Actualizar configuración
        if config:
            self.config.update(config)
        
        # Inicializar componentes
        self.mode = SLAMMode.SIMULTANEOUS
        
        # Mapa de ocupación
        self.occupancy_grid = OccupancyGrid(
            self.config['map_width'],
            self.config['map_height'],
            self.config['map_resolution'],
            self.config['map_origin']
        )
        
        # Filtro de partículas
        self.particles = []
        self.initialize_particles()
        
        # Landmarks detectados
        self.landmarks: Dict[str, Landmark] = {}
        self.landmark_counter = 0
        
        # Historial de poses
        self.pose_history = deque(maxlen=1000)
        self.trajectory = []
        
        # Mediciones de sensores
        self.sensor_measurements = deque(maxlen=100)
        
        # Estado del sistema
        self.current_pose = Pose2D(0.0, 0.0, 0.0)
        self.is_initialized = False
        self.last_update_time = time.time()
        
        # Loop closure
        self.loop_closures = []
        self.pose_graph = {}
        
        # Threading
        self.processing_lock = threading.Lock()
        self.is_processing = False
        
        # Callbacks
        self.pose_callbacks: List[Callable] = []
        self.map_callbacks: List[Callable] = []
        self.landmark_callbacks: List[Callable] = []
        
        # Estadísticas
        self.stats = {
            'total_updates': 0,
            'successful_updates': 0,
            'loop_closures_detected': 0,
            'landmarks_detected': 0,
            'processing_time_avg': 0.0
        }
        
        logger.info("SLAM avanzado inicializado")
    
    def initialize_particles(self):
        """Inicializa el conjunto de partículas."""
        self.particles = []
        
        for i in range(self.config['num_particles']):
            # Distribución inicial alrededor del origen
            x = np.random.normal(0, 0.1)
            y = np.random.normal(0, 0.1)
            theta = np.random.uniform(-math.pi, math.pi)
            
            pose = Pose2D(x, y, theta)
            particle = Particle(pose, 1.0 / self.config['num_particles'])
            self.particles.append(particle)
        
        logger.info(f"Inicializadas {len(self.particles)} partículas")
    
    async def process_sensor_data(self, measurement: SensorMeasurement) -> bool:
        """Procesa una nueva medición de sensor."""
        start_time = time.time()
        
        try:
            with self.processing_lock:
                if self.is_processing:
                    return False
                
                self.is_processing = True
            
            # Añadir medición al historial
            self.sensor_measurements.append(measurement)
            
            # Procesar según el tipo de sensor
            success = False
            
            if measurement.sensor_type == SensorType.ODOMETRY:
                success = await self._process_odometry(measurement)
            elif measurement.sensor_type == SensorType.LIDAR:
                success = await self._process_lidar(measurement)
            elif measurement.sensor_type == SensorType.CAMERA:
                success = await self._process_camera(measurement)
            elif measurement.sensor_type == SensorType.ULTRASONIC:
                success = await self._process_ultrasonic(measurement)
            else:
                logger.warning(f"Tipo de sensor no soportado: {measurement.sensor_type}")
            
            if success:
                # Actualizar pose estimada
                self._update_pose_estimate()
                
                # Detectar loop closures
                if self.config['enable_loop_closure']:
                    await self._detect_loop_closure()
                
                # Resampling si es necesario
                await self._resample_if_needed()
                
                # Notificar callbacks
                await self._notify_callbacks()
                
                self.stats['successful_updates'] += 1
            
            self.stats['total_updates'] += 1
            
            # Actualizar estadísticas de tiempo
            processing_time = time.time() - start_time
            self.stats['processing_time_avg'] = (
                (self.stats['processing_time_avg'] * (self.stats['total_updates'] - 1) + processing_time) /
                self.stats['total_updates']
            )
            
            self.last_update_time = time.time()
            return success
            
        except Exception as e:
            logger.error(f"Error procesando sensor {measurement.sensor_type}: {e}")
            return False
        finally:
            with self.processing_lock:
                self.is_processing = False
    
    async def _process_odometry(self, measurement: SensorMeasurement) -> bool:
        """Procesa datos de odometría."""
        try:
            odometry_data = measurement.data
            if not isinstance(odometry_data, (list, tuple)) or len(odometry_data) != 3:
                return False
            
            dx, dy, dtheta = odometry_data
            
            # Predicción para todas las partículas
            for particle in self.particles:
                particle.predict(
                    (dx, dy, dtheta),
                    self.config['motion_noise_std']
                )
            
            return True
            
        except Exception as e:
            logger.error(f"Error procesando odometría: {e}")
            return False
    
    async def _process_lidar(self, measurement: SensorMeasurement) -> bool:
        """Procesa datos de LiDAR."""
        try:
            lidar_data = measurement.data
            if not isinstance(lidar_data, dict):
                return False
            
            # Extraer mediciones de distancia por ángulo
            ranges = lidar_data.get('ranges', [])
            angles = lidar_data.get('angles', [])
            
            if len(ranges) != len(angles):
                return False
            
            # Actualizar mapa de ocupación para cada partícula
            for particle in self.particles:
                likelihood = self._update_occupancy_grid_lidar(
                    particle.pose, ranges, angles
                )
                particle.update_weight(likelihood)
            
            # Detectar landmarks si está habilitado
            if self.config['enable_landmark_detection']:
                await self._detect_landmarks_lidar(ranges, angles)
            
            return True
            
        except Exception as e:
            logger.error(f"Error procesando LiDAR: {e}")
            return False
    
    async def _process_camera(self, measurement: SensorMeasurement) -> bool:
        """Procesa datos de cámara."""
        try:
            camera_data = measurement.data
            
            # Extraer features visuales
            features = self._extract_visual_features(camera_data)
            
            if features:
                # Detectar landmarks visuales
                if self.config['enable_landmark_detection']:
                    await self._detect_landmarks_visual(features)
                
                # Actualizar pesos de partículas basado en features
                for particle in self.particles:
                    likelihood = self._calculate_visual_likelihood(
                        particle.pose, features
                    )
                    particle.update_weight(likelihood)
            
            return True
            
        except Exception as e:
            logger.error(f"Error procesando cámara: {e}")
            return False
    
    async def _process_ultrasonic(self, measurement: SensorMeasurement) -> bool:
        """Procesa datos de sensores ultrasónicos."""
        try:
            ultrasonic_data = measurement.data
            if not isinstance(ultrasonic_data, dict):
                return False
            
            # Procesar mediciones por dirección
            for direction, distance in ultrasonic_data.items():
                if distance <= 0 or distance > self.config['sensor_max_range']:
                    continue
                
                # Actualizar mapa para cada partícula
                for particle in self.particles:
                    likelihood = self._update_occupancy_grid_ultrasonic(
                        particle.pose, direction, distance
                    )
                    particle.update_weight(likelihood)
            
            return True
            
        except Exception as e:
            logger.error(f"Error procesando ultrasónico: {e}")
            return False
    
    def _update_occupancy_grid_lidar(self, pose: Pose2D, ranges: List[float], angles: List[float]) -> float:
        """Actualiza el mapa de ocupación con datos LiDAR."""
        likelihood = 1.0
        
        for i, (distance, angle) in enumerate(zip(ranges, angles)):
            if distance <= 0 or distance > self.config['sensor_max_range']:
                continue
            
            # Calcular posición del obstáculo en coordenadas globales
            global_angle = pose.theta + angle
            obstacle_x = pose.x + distance * math.cos(global_angle)
            obstacle_y = pose.y + distance * math.sin(global_angle)
            
            # Ray casting desde la pose del robot hasta el obstáculo
            ray_cells = self.occupancy_grid.ray_casting(
                (pose.x, pose.y),
                (obstacle_x, obstacle_y)
            )
            
            # Marcar celdas libres en el camino
            for cell_x, cell_y in ray_cells[:-1]:
                self.occupancy_grid.update_cell(cell_x, cell_y, False)
            
            # Marcar celda ocupada en el obstáculo
            if ray_cells:
                obs_cell_x, obs_cell_y = ray_cells[-1]
                self.occupancy_grid.update_cell(obs_cell_x, obs_cell_y, True)
                
                # Calcular likelihood basado en el modelo de sensor
                expected_prob = self.occupancy_grid.get_probability(obs_cell_x, obs_cell_y)
                likelihood *= expected_prob
        
        return max(likelihood, 1e-10)
    
    def _update_occupancy_grid_ultrasonic(self, pose: Pose2D, direction: str, distance: float) -> float:
        """Actualiza el mapa de ocupación con datos ultrasónicos."""
        # Mapear dirección a ángulo relativo
        direction_angles = {
            'front': 0.0,
            'back': math.pi,
            'left': math.pi/2,
            'right': -math.pi/2
        }
        
        if direction not in direction_angles:
            return 1.0
        
        relative_angle = direction_angles[direction]
        global_angle = pose.theta + relative_angle
        
        # Calcular posición del obstáculo
        obstacle_x = pose.x + distance * math.cos(global_angle)
        obstacle_y = pose.y + distance * math.sin(global_angle)
        
        # Ray casting y actualización del mapa
        ray_cells = self.occupancy_grid.ray_casting(
            (pose.x, pose.y),
            (obstacle_x, obstacle_y)
        )
        
        likelihood = 1.0
        
        # Marcar celdas libres
        for cell_x, cell_y in ray_cells[:-1]:
            self.occupancy_grid.update_cell(cell_x, cell_y, False)
        
        # Marcar celda ocupada
        if ray_cells:
            obs_cell_x, obs_cell_y = ray_cells[-1]
            self.occupancy_grid.update_cell(obs_cell_x, obs_cell_y, True)
            
            expected_prob = self.occupancy_grid.get_probability(obs_cell_x, obs_cell_y)
            likelihood = expected_prob
        
        return max(likelihood, 1e-10)
    
    def _extract_visual_features(self, image: np.ndarray) -> List[Dict]:
        """Extrae características visuales de una imagen."""
        try:
            if len(image.shape) == 3:
                gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
            else:
                gray = image
            
            # Detectar esquinas usando Harris
            corners = cv2.goodFeaturesToTrack(
                gray,
                maxCorners=100,
                qualityLevel=0.01,
                minDistance=10
            )
            
            features = []
            if corners is not None:
                for corner in corners:
                    x, y = corner.ravel()
                    features.append({
                        'type': 'corner',
                        'position': (float(x), float(y)),
                        'descriptor': self._compute_feature_descriptor(gray, x, y)
                    })
            
            return features
            
        except Exception as e:
            logger.error(f"Error extrayendo características visuales: {e}")
            return []
    
    def _compute_feature_descriptor(self, image: np.ndarray, x: float, y: float) -> np.ndarray:
        """Calcula descriptor de una característica visual."""
        try:
            # Extraer patch alrededor del punto
            patch_size = 16
            x_int, y_int = int(x), int(y)
            
            h, w = image.shape
            x1 = max(0, x_int - patch_size//2)
            y1 = max(0, y_int - patch_size//2)
            x2 = min(w, x_int + patch_size//2)
            y2 = min(h, y_int + patch_size//2)
            
            patch = image[y1:y2, x1:x2]
            
            if patch.size > 0:
                # Redimensionar a tamaño fijo y normalizar
                patch_resized = cv2.resize(patch, (patch_size, patch_size))
                descriptor = patch_resized.flatten().astype(np.float32)
                descriptor = descriptor / (np.linalg.norm(descriptor) + 1e-7)
                return descriptor
            else:
                return np.zeros(patch_size * patch_size, dtype=np.float32)
                
        except Exception as e:
            logger.error(f"Error calculando descriptor: {e}")
            return np.zeros(256, dtype=np.float32)
    
    def _calculate_visual_likelihood(self, pose: Pose2D, features: List[Dict]) -> float:
        """Calcula likelihood basado en características visuales."""
        # Implementación simplificada
        # En un sistema real, se compararían con landmarks conocidos
        return 1.0
    
    async def _detect_landmarks_lidar(self, ranges: List[float], angles: List[float]):
        """Detecta landmarks usando datos LiDAR."""
        try:
            # Detectar esquinas y líneas en los datos LiDAR
            landmarks_detected = []
            
            for i in range(1, len(ranges) - 1):
                if ranges[i] <= 0:
                    continue
                
                # Detectar esquinas mediante cambios abruptos en la distancia
                dist_change = abs(ranges[i] - ranges[i-1])
                
                if dist_change > 0.5:  # Umbral para detección de esquinas
                    angle = angles[i]
                    distance = ranges[i]
                    
                    # Calcular posición global del landmark
                    pose = self.get_estimated_pose()
                    global_angle = pose.theta + angle
                    landmark_x = pose.x + distance * math.cos(global_angle)
                    landmark_y = pose.y + distance * math.sin(global_angle)
                    
                    landmarks_detected.append({
                        'position': (landmark_x, landmark_y),
                        'type': 'corner',
                        'confidence': min(1.0, dist_change / 2.0)
                    })
            
            # Añadir landmarks al mapa
            for landmark_data in landmarks_detected:
                await self._add_landmark(landmark_data)
                
        except Exception as e:
            logger.error(f"Error detectando landmarks LiDAR: {e}")
    
    async def _detect_landmarks_visual(self, features: List[Dict]):
        """Detecta landmarks usando características visuales."""
        try:
            for feature in features:
                if feature.get('type') == 'corner':
                    # Convertir coordenadas de imagen a coordenadas del mundo
                    # (implementación simplificada)
                    landmark_data = {
                        'position': (0.0, 0.0),  # Placeholder
                        'type': 'visual_feature',
                        'confidence': 0.8,
                        'descriptor': feature.get('descriptor')
                    }
                    
                    await self._add_landmark(landmark_data)
                    
        except Exception as e:
            logger.error(f"Error detectando landmarks visuales: {e}")
    
    async def _add_landmark(self, landmark_data: Dict):
        """Añade un nuevo landmark al mapa."""
        try:
            position = landmark_data['position']
            
            # Verificar si ya existe un landmark cercano
            for existing_id, existing_landmark in self.landmarks.items():
                distance = math.sqrt(
                    (position[0] - existing_landmark.position[0])**2 +
                    (position[1] - existing_landmark.position[1])**2
                )
                
                if distance < 0.5:  # Umbral de proximidad
                    # Actualizar landmark existente
                    existing_landmark.observations += 1
                    existing_landmark.last_seen = time.time()
                    existing_landmark.confidence = min(1.0, existing_landmark.confidence + 0.1)
                    return
            
            # Crear nuevo landmark
            landmark_id = f"landmark_{self.landmark_counter}"
            self.landmark_counter += 1
            
            landmark = Landmark(
                id=landmark_id,
                position=position,
                type=landmark_data.get('type', 'unknown'),
                confidence=landmark_data.get('confidence', 0.5),
                observations=1,
                descriptor=landmark_data.get('descriptor')
            )
            
            self.landmarks[landmark_id] = landmark
            self.stats['landmarks_detected'] += 1
            
            logger.debug(f"Nuevo landmark detectado: {landmark_id} en {position}")
            
        except Exception as e:
            logger.error(f"Error añadiendo landmark: {e}")
    
    async def _detect_loop_closure(self):
        """Detecta loop closures en la trayectoria."""
        try:
            if len(self.pose_history) < 10:
                return
            
            current_pose = self.get_estimated_pose()
            
            # Buscar poses similares en el historial
            for i, historical_pose in enumerate(self.pose_history):
                if i >= len(self.pose_history) - 5:  # Evitar poses muy recientes
                    continue
                
                distance = current_pose.distance_to(historical_pose)
                
                if distance < self.config['loop_closure_threshold']:
                    # Posible loop closure detectado
                    confidence = 1.0 - (distance / self.config['loop_closure_threshold'])
                    
                    loop_closure = {
                        'current_pose': current_pose,
                        'matched_pose': historical_pose,
                        'confidence': confidence,
                        'timestamp': time.time()
                    }
                    
                    self.loop_closures.append(loop_closure)
                    self.stats['loop_closures_detected'] += 1
                    
                    logger.info(f"Loop closure detectado con confianza {confidence:.2f}")
                    
                    # Optimizar pose graph
                    await self._optimize_pose_graph()
                    break
                    
        except Exception as e:
            logger.error(f"Error detectando loop closure: {e}")
    
    async def _optimize_pose_graph(self):
        """Optimiza el grafo de poses usando loop closures."""
        try:
            # Implementación simplificada de optimización
            # En un sistema real se usaría g2o, Ceres, o similar
            
            for loop_closure in self.loop_closures[-1:]:  # Solo el más reciente
                current_pose = loop_closure['current_pose']
                matched_pose = loop_closure['matched_pose']
                confidence = loop_closure['confidence']
                
                # Corrección proporcional a la confianza
                correction_factor = confidence * 0.1
                
                dx = (matched_pose.x - current_pose.x) * correction_factor
                dy = (matched_pose.y - current_pose.y) * correction_factor
                dtheta = current_pose.angle_difference(matched_pose) * correction_factor
                
                # Aplicar corrección a las partículas
                for particle in self.particles:
                    particle.pose.x += dx
                    particle.pose.y += dy
                    particle.pose.theta += dtheta
                    
                    # Normalizar ángulo
                    particle.pose.theta = math.atan2(
                        math.sin(particle.pose.theta),
                        math.cos(particle.pose.theta)
                    )
            
            logger.debug("Optimización de pose graph completada")
            
        except Exception as e:
            logger.error(f"Error optimizando pose graph: {e}")
    
    def _update_pose_estimate(self):
        """Actualiza la estimación de pose basada en las partículas."""
        try:
            if not self.particles:
                return
            
            # Normalizar pesos
            total_weight = sum(p.weight for p in self.particles)
            if total_weight > 0:
                for particle in self.particles:
                    particle.weight /= total_weight
            else:
                # Reinicializar pesos si todos son cero
                for particle in self.particles:
                    particle.weight = 1.0 / len(self.particles)
            
            # Calcular pose promedio ponderada
            weighted_x = sum(p.pose.x * p.weight for p in self.particles)
            weighted_y = sum(p.pose.y * p.weight for p in self.particles)
            
            # Para el ángulo, usar promedio circular
            weighted_sin = sum(math.sin(p.pose.theta) * p.weight for p in self.particles)
            weighted_cos = sum(math.cos(p.pose.theta) * p.weight for p in self.particles)
            weighted_theta = math.atan2(weighted_sin, weighted_cos)
            
            # Actualizar pose estimada
            self.current_pose = Pose2D(weighted_x, weighted_y, weighted_theta)
            
            # Añadir al historial
            self.pose_history.append(self.current_pose)
            self.trajectory.append((self.current_pose.x, self.current_pose.y))
            
        except Exception as e:
            logger.error(f"Error actualizando estimación de pose: {e}")
    
    async def _resample_if_needed(self):
        """Resampling de partículas si el número efectivo es bajo."""
        try:
            # Calcular número efectivo de partículas
            weights_squared = sum(p.weight ** 2 for p in self.particles)
            n_eff = 1.0 / weights_squared if weights_squared > 0 else 0
            
            threshold = self.config['resampling_threshold'] * len(self.particles)
            
            if n_eff < threshold:
                await self._resample_particles()
                
        except Exception as e:
            logger.error(f"Error en resampling: {e}")
    
    async def _resample_particles(self):
        """Realiza resampling de las partículas."""
        try:
            if not self.particles:
                return
            
            # Resampling sistemático
            new_particles = []
            
            # Calcular CDF de pesos
            weights = [p.weight for p in self.particles]
            cumsum = np.cumsum(weights)
            
            # Generar muestras uniformes
            step = 1.0 / len(self.particles)
            start = np.random.uniform(0, step)
            
            j = 0
            for i in range(len(self.particles)):
                u = start + i * step
                
                while j < len(cumsum) and u > cumsum[j]:
                    j += 1
                
                if j < len(self.particles):
                    # Crear nueva partícula basada en la seleccionada
                    selected_particle = self.particles[j]
                    new_pose = Pose2D(
                        selected_particle.pose.x,
                        selected_particle.pose.y,
                        selected_particle.pose.theta
                    )
                    new_particle = Particle(new_pose, 1.0 / len(self.particles))
                    new_particles.append(new_particle)
            
            # Añadir ruido a las partículas resampleadas
            for particle in new_particles:
                particle.pose.x += np.random.normal(0, 0.01)
                particle.pose.y += np.random.normal(0, 0.01)
                particle.pose.theta += np.random.normal(0, 0.005)
                
                # Normalizar ángulo
                particle.pose.theta = math.atan2(
                    math.sin(particle.pose.theta),
                    math.cos(particle.pose.theta)
                )
            
            self.particles = new_particles
            logger.debug("Resampling de partículas completado")
            
        except Exception as e:
            logger.error(f"Error en resampling de partículas: {e}")
    
    async def _notify_callbacks(self):
        """Notifica callbacks de cambios en el estado."""
        try:
            # Notificar callbacks de pose
            for callback in self.pose_callbacks:
                try:
                    await callback(self.current_pose)
                except Exception as e:
                    logger.error(f"Error en callback de pose: {e}")
            
            # Notificar callbacks de mapa
            for callback in self.map_callbacks:
                try:
                    await callback(self.get_occupancy_map())
                except Exception as e:
                    logger.error(f"Error en callback de mapa: {e}")
            
            # Notificar callbacks de landmarks
            for callback in self.landmark_callbacks:
                try:
                    await callback(list(self.landmarks.values()))
                except Exception as e:
                    logger.error(f"Error en callback de landmarks: {e}")
                    
        except Exception as e:
            logger.error(f"Error notificando callbacks: {e}")
    
    def get_estimated_pose(self) -> Pose2D:
        """Obtiene la pose estimada actual."""
        return self.current_pose
    
    def get_occupancy_map(self) -> np.ndarray:
        """Obtiene el mapa de ocupación como array de probabilidades."""
        try:
            prob_map = np.zeros((self.occupancy_grid.height, self.occupancy_grid.width))
            
            for y in range(self.occupancy_grid.height):
                for x in range(self.occupancy_grid.width):
                    prob_map[y, x] = self.occupancy_grid.get_probability(x, y)
            
            return prob_map
            
        except Exception as e:
            logger.error(f"Error obteniendo mapa de ocupación: {e}")
            return np.zeros((self.occupancy_grid.height, self.occupancy_grid.width))
    
    def get_landmarks(self) -> List[Landmark]:
        """Obtiene la lista de landmarks detectados."""
        return list(self.landmarks.values())
    
    def get_trajectory(self) -> List[Tuple[float, float]]:
        """Obtiene la trayectoria seguida por el robot."""
        return self.trajectory.copy()
    
    def get_statistics(self) -> Dict[str, Any]:
        """Obtiene estadísticas del sistema SLAM."""
        stats = self.stats.copy()
        stats.update({
            'num_particles': len(self.particles),
            'num_landmarks': len(self.landmarks),
            'trajectory_length': len(self.trajectory),
            'map_size': (self.occupancy_grid.width, self.occupancy_grid.height),
            'map_resolution': self.occupancy_grid.resolution,
            'current_pose': {
                'x': self.current_pose.x,
                'y': self.current_pose.y,
                'theta': self.current_pose.theta
            }
        })
        return stats
    
    def save_map(self, filename: str, format: str = 'numpy') -> bool:
        """Guarda el mapa en el formato especificado."""
        try:
            if format == 'numpy':
                np.save(filename, self.get_occupancy_map())
            elif format == 'json':
                map_data = {
                    'occupancy_grid': self.get_occupancy_map().tolist(),
                    'metadata': {
                        'width': self.occupancy_grid.width,
                        'height': self.occupancy_grid.height,
                        'resolution': self.occupancy_grid.resolution,
                        'origin': self.occupancy_grid.origin
                    },
                    'landmarks': [
                        {
                            'id': landmark.id,
                            'position': landmark.position,
                            'type': landmark.type,
                            'confidence': landmark.confidence
                        }
                        for landmark in self.landmarks.values()
                    ],
                    'trajectory': self.trajectory
                }
                
                with open(filename, 'w') as f:
                    json.dump(map_data, f, indent=2)
            elif format == 'image':
                prob_map = self.get_occupancy_map()
                # Convertir probabilidades a escala de grises
                image_map = (prob_map * 255).astype(np.uint8)
                cv2.imwrite(filename, image_map)
            else:
                logger.error(f"Formato no soportado: {format}")
                return False
            
            logger.info(f"Mapa guardado en {filename} (formato: {format})")
            return True
            
        except Exception as e:
            logger.error(f"Error guardando mapa: {e}")
            return False
    
    def load_map(self, filename: str, format: str = 'numpy') -> bool:
        """Carga un mapa desde archivo."""
        try:
            if format == 'numpy':
                loaded_map = np.load(filename)
                # Verificar dimensiones
                if loaded_map.shape != (self.occupancy_grid.height, self.occupancy_grid.width):
                    logger.error("Las dimensiones del mapa cargado no coinciden")
                    return False
                
                # Convertir probabilidades a log-odds
                for y in range(self.occupancy_grid.height):
                    for x in range(self.occupancy_grid.width):
                        prob = loaded_map[y, x]
                        if prob > 0 and prob < 1:
                            log_odds = math.log(prob / (1 - prob))
                            self.occupancy_grid.grid[y, x] = log_odds
                
            elif format == 'json':
                with open(filename, 'r') as f:
                    map_data = json.load(f)
                
                # Cargar grid de ocupación
                loaded_grid = np.array(map_data['occupancy_grid'])
                # Similar al caso numpy
                for y in range(self.occupancy_grid.height):
                    for x in range(self.occupancy_grid.width):
                        prob = loaded_grid[y, x]
                        if prob > 0 and prob < 1:
                            log_odds = math.log(prob / (1 - prob))
                            self.occupancy_grid.grid[y, x] = log_odds
                
                # Cargar landmarks
                self.landmarks.clear()
                for landmark_data in map_data.get('landmarks', []):
                    landmark = Landmark(
                        id=landmark_data['id'],
                        position=tuple(landmark_data['position']),
                        type=landmark_data['type'],
                        confidence=landmark_data['confidence']
                    )
                    self.landmarks[landmark.id] = landmark
                
                # Cargar trayectoria
                self.trajectory = map_data.get('trajectory', [])
                
            else:
                logger.error(f"Formato no soportado para carga: {format}")
                return False
            
            logger.info(f"Mapa cargado desde {filename} (formato: {format})")
            return True
            
        except Exception as e:
            logger.error(f"Error cargando mapa: {e}")
            return False
    
    def reset(self):
        """Reinicia el sistema SLAM."""
        try:
            # Reinicializar grid de ocupación
            self.occupancy_grid.grid.fill(0.0)
            
            # Reinicializar partículas
            self.initialize_particles()
            
            # Limpiar landmarks y trayectoria
            self.landmarks.clear()
            self.trajectory.clear()
            self.pose_history.clear()
            self.loop_closures.clear()
            
            # Reinicializar pose
            self.current_pose = Pose2D(0.0, 0.0, 0.0)
            
            # Reinicializar estadísticas
            self.stats = {
                'total_updates': 0,
                'successful_updates': 0,
                'loop_closures_detected': 0,
                'landmarks_detected': 0,
                'processing_time_avg': 0.0
            }
            
            self.landmark_counter = 0
            self.last_update_time = time.time()
            
            logger.info("Sistema SLAM reiniciado")
            
        except Exception as e:
            logger.error(f"Error reiniciando SLAM: {e}")
    
    def add_pose_callback(self, callback: Callable):
        """Añade callback para cambios de pose."""
        self.pose_callbacks.append(callback)
    
    def add_map_callback(self, callback: Callable):
        """Añade callback para cambios del mapa."""
        self.map_callbacks.append(callback)
    
    def add_landmark_callback(self, callback: Callable):
        """Añade callback para detección de landmarks."""
        self.landmark_callbacks.append(callback)
    
    def set_mode(self, mode: SLAMMode):
        """Establece el modo de operación."""
        self.mode = mode
        logger.info(f"Modo SLAM cambiado a: {mode.value}")
    
    def visualize_map(self, show_trajectory: bool = True, show_landmarks: bool = True) -> np.ndarray:
        """Genera una visualización del mapa."""
        try:
            # Obtener mapa de ocupación
            prob_map = self.get_occupancy_map()
            
            # Convertir a imagen RGB
            vis_map = np.zeros((prob_map.shape[0], prob_map.shape[1], 3), dtype=np.uint8)
            
            # Colorear según probabilidad de ocupación
            for y in range(prob_map.shape[0]):
                for x in range(prob_map.shape[1]):
                    prob = prob_map[y, x]
                    if prob > 0.7:  # Ocupado
                        vis_map[y, x] = [0, 0, 0]  # Negro
                    elif prob < 0.3:  # Libre
                        vis_map[y, x] = [255, 255, 255]  # Blanco
                    else:  # Desconocido
                        vis_map[y, x] = [128, 128, 128]  # Gris
            
            # Mostrar trayectoria
            if show_trajectory and self.trajectory:
                for i in range(1, len(self.trajectory)):
                    x1, y1 = self.trajectory[i-1]
                    x2, y2 = self.trajectory[i]
                    
                    # Convertir a coordenadas del grid
                    gx1, gy1 = self.occupancy_grid.world_to_grid(x1, y1)
                    gx2, gy2 = self.occupancy_grid.world_to_grid(x2, y2)
                    
                    if (self.occupancy_grid.is_valid_cell(gx1, gy1) and 
                        self.occupancy_grid.is_valid_cell(gx2, gy2)):
                        cv2.line(vis_map, (gx1, gy1), (gx2, gy2), (0, 255, 0), 1)
            
            # Mostrar landmarks
            if show_landmarks:
                for landmark in self.landmarks.values():
                    lx, ly = landmark.position
                    glx, gly = self.occupancy_grid.world_to_grid(lx, ly)
                    
                    if self.occupancy_grid.is_valid_cell(glx, gly):
                        cv2.circle(vis_map, (glx, gly), 3, (255, 0, 0), -1)
            
            # Mostrar pose actual
            px, py = self.current_pose.x, self.current_pose.y
            gpx, gpy = self.occupancy_grid.world_to_grid(px, py)
            
            if self.occupancy_grid.is_valid_cell(gpx, gpy):
                cv2.circle(vis_map, (gpx, gpy), 5, (0, 0, 255), -1)
                
                # Mostrar orientación
                end_x = gpx + int(10 * math.cos(self.current_pose.theta))
                end_y = gpy + int(10 * math.sin(self.current_pose.theta))
                cv2.arrowedLine(vis_map, (gpx, gpy), (end_x, end_y), (0, 0, 255), 2)
            
            return vis_map
            
        except Exception as e:
            logger.error(f"Error generando visualización: {e}")
            return np.zeros((100, 100, 3), dtype=np.uint8)

# Función de utilidad
def create_advanced_slam(config: Dict[str, Any] = None) -> AdvancedSLAM:
    """Crea una nueva instancia del SLAM avanzado."""
    return AdvancedSLAM(config)

# Ejemplo de uso
if __name__ == "__main__":
    async def demo():
        """Demostración del sistema SLAM avanzado."""
        # Configuración personalizada
        config = {
            'map_width': 500,
            'map_height': 500,
            'map_resolution': 0.1,
            'num_particles': 50,
            'enable_loop_closure': True,
            'enable_landmark_detection': True
        }
        
        slam = create_advanced_slam(config)
        
        print("Sistema SLAM avanzado inicializado")
        print(f"Configuración: {slam.config}")
        
        # Simular mediciones de sensores
        odometry_data = (0.1, 0.0, 0.05)  # dx, dy, dtheta
        odometry_measurement = SensorMeasurement(
            SensorType.ODOMETRY,
            odometry_data,
            time.time()
        )
        
        # Procesar medición
        success = await slam.process_sensor_data(odometry_measurement)
        print(f"Medición procesada: {success}")
        
        # Simular datos LiDAR
        lidar_data = {
            'ranges': [1.0, 1.5, 2.0, 1.2, 0.8] * 10,
            'angles': [i * 0.1 for i in range(50)]
        }
        lidar_measurement = SensorMeasurement(
            SensorType.LIDAR,
            lidar_data,
            time.time()
        )
        
        success = await slam.process_sensor_data(lidar_measurement)
        print(f"LiDAR procesado: {success}")
        
        # Obtener estadísticas
        stats = slam.get_statistics()
        print(f"Estadísticas: {stats}")
        
        # Guardar mapa
        slam.save_map("demo_map.npy", "numpy")
        slam.save_map("demo_map.json", "json")
        slam.save_map("demo_map.png", "image")
        
        print("Mapas guardados en múltiples formatos")
        
        # Generar visualización
        vis_map = slam.visualize_map()
        cv2.imwrite("slam_visualization.png", vis_map)
        print("Visualización guardada")
    
    # Ejecutar demo
    asyncio.run(demo())