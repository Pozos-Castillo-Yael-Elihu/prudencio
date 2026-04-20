"""
PRUDENCIO ROBOT - SIMULACIÓN AVANZADA CON CARLA UE5
===================================================

Integración completa del simulador CARLA UE5 para simulación realista
del robot Prudencio en entornos urbanos complejos con física avanzada,
sensores virtuales, y navegación autónoma.

FUNCIONALIDADES CARLA INTEGRADAS:
---------------------------------
- **Simulación Física**: Motor de física UE5 para movimiento realista
- **Sensores Virtuales**: LiDAR, Cámaras, Radar, GPS, IMU
- **Navegación Autónoma**: Algoritmos de pathfinding y obstacle avoidance
- **Entornos Urbanos**: Simulación de calles, tráfico, peatones
- **Agentes Inteligentes**: NPCs con comportamiento autónomo
- **Condiciones Climáticas**: Lluvia, niebla, diferentes horas del día
- **Mapas Dinámicos**: Múltiples ciudades y escenarios

INSPIRADO EN: CARLA Autonomous Driving Simulator
AUTOR: YoyobubuXD (Yael Elihu Pozos Castillo)
VERSIÓN: 3.0 - Agosto 2025
"""

import asyncio
try:
    import carla  # Requiere paquete/carla instalado (opcional)
except Exception as _carla_err:
    carla = None
import numpy as np
import cv2
import random
import time
import math
import logging
from typing import Dict, List, Optional, Tuple, Any, Callable
from dataclasses import dataclass
from enum import Enum
import json
import threading
from collections import deque
import weakref

logger = logging.getLogger(__name__)

class SimulationMode(Enum):
    """Modos de simulación disponibles"""
    AUTONOMOUS = "autonomous"
    MANUAL = "manual"
    FOLLOW_WAYPOINTS = "follow_waypoints"
    REMOTE_CONTROL = "remote_control"
    TESTING = "testing"

class WeatherCondition(Enum):
    """Condiciones climáticas disponibles"""
    CLEAR = "clear"
    CLOUDY = "cloudy"
    WET = "wet"
    HARD_RAIN = "hard_rain"
    SOFT_RAIN = "soft_rain"
    FOG = "fog"
    SUNSET = "sunset"
    NIGHT = "night"

@dataclass
class SensorConfig:
    """Configuración de sensores del robot virtual"""
    enable_rgb_camera: bool = True
    enable_depth_camera: bool = True
    enable_semantic_camera: bool = True
    enable_lidar: bool = True
    enable_radar: bool = True
    enable_gps: bool = True
    enable_imu: bool = True
    enable_collision: bool = True
    
    # Configuraciones específicas
    camera_resolution: Tuple[int, int] = (800, 600)
    camera_fov: float = 90.0
    lidar_range: float = 100.0
    lidar_points_per_second: int = 56000
    radar_horizontal_fov: float = 30.0
    radar_vertical_fov: float = 30.0

@dataclass
class RobotState:
    """Estado completo del robot en la simulación"""
    position: Tuple[float, float, float]
    rotation: Tuple[float, float, float]
    velocity: Tuple[float, float, float]
    acceleration: Tuple[float, float, float]
    is_moving: bool
    current_gear: int
    steering_angle: float
    health: float
    collision_detected: bool
    
@dataclass
class SensorData:
    """Datos de todos los sensores"""
    rgb_image: Optional[np.ndarray] = None
    depth_image: Optional[np.ndarray] = None
    semantic_image: Optional[np.ndarray] = None
    lidar_points: Optional[np.ndarray] = None
    radar_detections: Optional[List[Dict]] = None
    gps_location: Optional[Tuple[float, float, float]] = None
    imu_data: Optional[Dict] = None
    collision_intensity: float = 0.0
    timestamp: float = 0.0

class CarlaRobotSimulator:
    """
    Simulador avanzado del robot Prudencio usando CARLA UE5
    Proporciona simulación física realista y sensores virtuales
    """
    
    def __init__(self, 
                 host: str = 'localhost',
                 port: int = 2000,
                 timeout: float = 10.0,
                 sensor_config: Optional[SensorConfig] = None):
        """
        Inicializa el simulador CARLA
        
        Args:
            host: Dirección del servidor CARLA
            port: Puerto del servidor CARLA
            timeout: Timeout para conexiones
            sensor_config: Configuración de sensores
        """
        self.host = host
        self.port = port
        self.timeout = timeout
        self.sensor_config = sensor_config or SensorConfig()
        
        # Estado de conexión
        self.client = None
        self.world = None
        self.blueprint_library = None
        self.spawn_points = []
        
        # Robot virtual
        self.vehicle = None
        self.vehicle_blueprint = None
        
        # Sensores
        self.sensors = {}
        self.sensor_data = SensorData()
        self.sensor_callbacks = {}
        
        # Navegación
        self.waypoints = deque()
        self.current_target = None
        self.path_planner = None
        
        # Estado
        self.simulation_mode = SimulationMode.MANUAL
        self.is_running = False
        self.tick_thread = None
        
        # Configuración de simulación
        self.physics_enabled = True
        self.synchronous_mode = True
        self.fixed_delta_seconds = 1.0 / 60.0  # 60 FPS
        
        # Callbacks para eventos
        self.collision_callback = None
        self.waypoint_reached_callback = None
        self.state_change_callback = None
        
        logger.info("CarlaRobotSimulator inicializado")

    async def connect(self) -> bool:
        """
        Conecta al servidor CARLA
        
        Returns:
            bool: True si la conexión fue exitosa
        """
        try:
            if carla is None:
                logger.error(f"Módulo 'carla' no disponible: {_carla_err if '_carla_err' in globals() else 'no instalado'}")
                return False
            logger.info(f"Conectando a CARLA en {self.host}:{self.port}")
            
            # Crear cliente
            self.client = carla.Client(self.host, self.port)
            self.client.set_timeout(self.timeout)
            
            # Obtener mundo
            self.world = self.client.get_world()
            self.blueprint_library = self.world.get_blueprint_library()
            self.spawn_points = self.world.get_map().get_spawn_points()
            
            # Configurar modo síncrono
            if self.synchronous_mode:
                settings = self.world.get_settings()
                settings.synchronous_mode = True
                settings.fixed_delta_seconds = self.fixed_delta_seconds
                self.world.apply_settings(settings)
            
            logger.info("Conexión a CARLA establecida correctamente")
            return True
            
        except Exception as e:
            logger.error(f"Error conectando a CARLA: {e}")
            return False

    async def spawn_robot(self, 
                         spawn_point_index: Optional[int] = None,
                         vehicle_model: str = "vehicle.tesla.model3") -> bool:
        """
        Genera el robot virtual en el mundo
        
        Args:
            spawn_point_index: Índice del punto de spawn (aleatorio si None)
            vehicle_model: Modelo de vehículo a usar
            
        Returns:
            bool: True si el spawn fue exitoso
        """
        try:
            if not self.world:
                raise Exception("Debe conectar a CARLA primero")
            
            # Seleccionar blueprint del vehículo
            self.vehicle_blueprint = self.blueprint_library.find(vehicle_model)
            
            # Personalizar apariencia (simular robot)
            if self.vehicle_blueprint.has_attribute('color'):
                color = random.choice(['255,0,0', '0,255,0', '0,0,255'])  # Colores distintivos
                self.vehicle_blueprint.set_attribute('color', color)
            
            # Seleccionar punto de spawn
            if spawn_point_index is None:
                spawn_point = random.choice(self.spawn_points)
            else:
                spawn_point = self.spawn_points[spawn_point_index % len(self.spawn_points)]
            
            # Generar vehículo
            self.vehicle = self.world.spawn_actor(self.vehicle_blueprint, spawn_point)
            
            if self.vehicle is None:
                raise Exception("No se pudo generar el vehículo")
            
            # Configurar física del vehículo para simular robot
            physics_control = self.vehicle.get_physics_control()
            
            # Ajustar para comportamiento de robot
            physics_control.mass = 50.0  # Más ligero que un carro normal
            physics_control.max_rpm = 5000.0
            physics_control.moi = 1.0  # Momento de inercia bajo para giros rápidos
            physics_control.damping_rate_full_throttle = 0.15
            physics_control.damping_rate_zero_throttle_clutch_engaged = 2.0
            physics_control.damping_rate_zero_throttle_clutch_disengaged = 0.35
            physics_control.use_gear_autobox = True
            physics_control.gear_switch_time = 0.5
            physics_control.clutch_strength = 10.0
            physics_control.final_ratio = 4.0
            physics_control.forward_gears = [
                carla.GearPhysicsControl(ratio=2.86, down_ratio=0.5, up_ratio=0.65),
                carla.GearPhysicsControl(ratio=1.62, down_ratio=0.5, up_ratio=0.65),
                carla.GearPhysicsControl(ratio=1.17, down_ratio=0.5, up_ratio=0.65),
                carla.GearPhysicsControl(ratio=1.0, down_ratio=0.5, up_ratio=0.65),
            ]
            
            # Aplicar configuración de física
            self.vehicle.apply_physics_control(physics_control)
            
            logger.info(f"Robot virtual generado en posición {spawn_point.location}")
            
            # Configurar sensores
            await self._setup_sensors()
            
            return True
            
        except Exception as e:
            logger.error(f"Error generando robot: {e}")
            return False

    async def _setup_sensors(self):
        """Configura todos los sensores del robot virtual"""
        try:
            # Cámara RGB principal
            if self.sensor_config.enable_rgb_camera:
                await self._create_rgb_camera()
            
            # Cámara de profundidad
            if self.sensor_config.enable_depth_camera:
                await self._create_depth_camera()
            
            # Cámara semántica
            if self.sensor_config.enable_semantic_camera:
                await self._create_semantic_camera()
            
            # LiDAR
            if self.sensor_config.enable_lidar:
                await self._create_lidar()
            
            # Radar
            if self.sensor_config.enable_radar:
                await self._create_radar()
            
            # GPS
            if self.sensor_config.enable_gps:
                await self._create_gps()
            
            # IMU
            if self.sensor_config.enable_imu:
                await self._create_imu()
            
            # Detector de colisiones
            if self.sensor_config.enable_collision:
                await self._create_collision_detector()
            
            logger.info(f"Configurados {len(self.sensors)} sensores")
            
        except Exception as e:
            logger.error(f"Error configurando sensores: {e}")
            raise

    async def _create_rgb_camera(self):
        """Crea cámara RGB principal"""
        try:
            camera_bp = self.blueprint_library.find('sensor.camera.rgb')
            
            # Configurar resolución y FOV
            width, height = self.sensor_config.camera_resolution
            camera_bp.set_attribute('image_size_x', str(width))
            camera_bp.set_attribute('image_size_y', str(height))
            camera_bp.set_attribute('fov', str(self.sensor_config.camera_fov))
            
            # Posición en el robot (frente)
            camera_transform = carla.Transform(
                carla.Location(x=1.5, z=2.4),  # Adelante y arriba
                carla.Rotation(pitch=0)  # Mirando al frente
            )
            
            # Generar sensor
            camera = self.world.spawn_actor(
                camera_bp, camera_transform, attach_to=self.vehicle
            )
            
            # Configurar callback
            camera.listen(lambda data: self._on_rgb_image(data))
            
            self.sensors['rgb_camera'] = camera
            logger.info("Cámara RGB configurada")
            
        except Exception as e:
            logger.error(f"Error creando cámara RGB: {e}")

    async def _create_depth_camera(self):
        """Crea cámara de profundidad"""
        try:
            depth_bp = self.blueprint_library.find('sensor.camera.depth')
            
            # Misma configuración que RGB
            width, height = self.sensor_config.camera_resolution
            depth_bp.set_attribute('image_size_x', str(width))
            depth_bp.set_attribute('image_size_y', str(height))
            depth_bp.set_attribute('fov', str(self.sensor_config.camera_fov))
            
            # Misma posición que RGB
            depth_transform = carla.Transform(
                carla.Location(x=1.5, z=2.4),
                carla.Rotation(pitch=0)
            )
            
            depth_camera = self.world.spawn_actor(
                depth_bp, depth_transform, attach_to=self.vehicle
            )
            
            depth_camera.listen(lambda data: self._on_depth_image(data))
            
            self.sensors['depth_camera'] = depth_camera
            logger.info("Cámara de profundidad configurada")
            
        except Exception as e:
            logger.error(f"Error creando cámara de profundidad: {e}")

    async def _create_semantic_camera(self):
        """Crea cámara de segmentación semántica"""
        try:
            semantic_bp = self.blueprint_library.find('sensor.camera.semantic_segmentation')
            
            # Configuración
            width, height = self.sensor_config.camera_resolution
            semantic_bp.set_attribute('image_size_x', str(width))
            semantic_bp.set_attribute('image_size_y', str(height))
            semantic_bp.set_attribute('fov', str(self.sensor_config.camera_fov))
            
            semantic_transform = carla.Transform(
                carla.Location(x=1.5, z=2.4),
                carla.Rotation(pitch=0)
            )
            
            semantic_camera = self.world.spawn_actor(
                semantic_bp, semantic_transform, attach_to=self.vehicle
            )
            
            semantic_camera.listen(lambda data: self._on_semantic_image(data))
            
            self.sensors['semantic_camera'] = semantic_camera
            logger.info("Cámara semántica configurada")
            
        except Exception as e:
            logger.error(f"Error creando cámara semántica: {e}")

    async def _create_lidar(self):
        """Crea sensor LiDAR"""
        try:
            lidar_bp = self.blueprint_library.find('sensor.lidar.ray_cast')
            
            # Configuración LiDAR
            lidar_bp.set_attribute('channels', '32')
            lidar_bp.set_attribute('points_per_second', str(self.sensor_config.lidar_points_per_second))
            lidar_bp.set_attribute('rotation_frequency', '10')
            lidar_bp.set_attribute('range', str(self.sensor_config.lidar_range))
            lidar_bp.set_attribute('upper_fov', '10')
            lidar_bp.set_attribute('lower_fov', '-30')
            
            # Posición en el techo del robot
            lidar_transform = carla.Transform(
                carla.Location(x=0, z=2.8),
                carla.Rotation(pitch=0)
            )
            
            lidar = self.world.spawn_actor(
                lidar_bp, lidar_transform, attach_to=self.vehicle
            )
            
            lidar.listen(lambda data: self._on_lidar_data(data))
            
            self.sensors['lidar'] = lidar
            logger.info("LiDAR configurado")
            
        except Exception as e:
            logger.error(f"Error creando LiDAR: {e}")

    async def _create_radar(self):
        """Crea sensor Radar"""
        try:
            radar_bp = self.blueprint_library.find('sensor.other.radar')
            
            # Configuración Radar
            radar_bp.set_attribute('horizontal_fov', str(self.sensor_config.radar_horizontal_fov))
            radar_bp.set_attribute('vertical_fov', str(self.sensor_config.radar_vertical_fov))
            radar_bp.set_attribute('points_per_second', '1500')
            radar_bp.set_attribute('range', '100')
            
            # Posición frontal
            radar_transform = carla.Transform(
                carla.Location(x=2.0, z=1.0),
                carla.Rotation(pitch=5)
            )
            
            radar = self.world.spawn_actor(
                radar_bp, radar_transform, attach_to=self.vehicle
            )
            
            radar.listen(lambda data: self._on_radar_data(data))
            
            self.sensors['radar'] = radar
            logger.info("Radar configurado")
            
        except Exception as e:
            logger.error(f"Error creando Radar: {e}")

    async def _create_gps(self):
        """Crea sensor GPS"""
        try:
            gps_bp = self.blueprint_library.find('sensor.other.gnss')
            
            gps_transform = carla.Transform(
                carla.Location(x=0, z=2.5)
            )
            
            gps = self.world.spawn_actor(
                gps_bp, gps_transform, attach_to=self.vehicle
            )
            
            gps.listen(lambda data: self._on_gps_data(data))
            
            self.sensors['gps'] = gps
            logger.info("GPS configurado")
            
        except Exception as e:
            logger.error(f"Error creando GPS: {e}")

    async def _create_imu(self):
        """Crea sensor IMU"""
        try:
            imu_bp = self.blueprint_library.find('sensor.other.imu')
            
            imu_transform = carla.Transform(
                carla.Location(x=0, z=0)
            )
            
            imu = self.world.spawn_actor(
                imu_bp, imu_transform, attach_to=self.vehicle
            )
            
            imu.listen(lambda data: self._on_imu_data(data))
            
            self.sensors['imu'] = imu
            logger.info("IMU configurado")
            
        except Exception as e:
            logger.error(f"Error creando IMU: {e}")

    async def _create_collision_detector(self):
        """Crea detector de colisiones"""
        try:
            collision_bp = self.blueprint_library.find('sensor.other.collision')
            
            collision_transform = carla.Transform()
            
            collision_sensor = self.world.spawn_actor(
                collision_bp, collision_transform, attach_to=self.vehicle
            )
            
            collision_sensor.listen(lambda data: self._on_collision(data))
            
            self.sensors['collision'] = collision_sensor
            logger.info("Detector de colisiones configurado")
            
        except Exception as e:
            logger.error(f"Error creando detector de colisiones: {e}")

    # Callbacks de sensores
    def _on_rgb_image(self, image):
        """Procesa imagen RGB"""
        try:
            # Convertir imagen CARLA a numpy array
            array = np.frombuffer(image.raw_data, dtype=np.dtype("uint8"))
            array = np.reshape(array, (image.height, image.width, 4))  # BGRA
            array = array[:, :, :3]  # BGR
            array = array[:, :, ::-1]  # RGB
            
            self.sensor_data.rgb_image = array
            self.sensor_data.timestamp = time.time()
            
        except Exception as e:
            logger.error(f"Error procesando imagen RGB: {e}")

    def _on_depth_image(self, image):
        """Procesa imagen de profundidad"""
        try:
            # Convertir a array de profundidad
            array = np.frombuffer(image.raw_data, dtype=np.dtype("uint8"))
            array = np.reshape(array, (image.height, image.width, 4))  # BGRA
            array = array.astype(np.float32)
            
            # Convertir BGRA a profundidad en metros
            # Fórmula: (R + G * 256 + B * 256 * 256) / (256 * 256 * 256 - 1) * 1000
            depth = (array[:, :, 0] + array[:, :, 1] * 256 + array[:, :, 2] * 256 * 256) / (256 * 256 * 256 - 1) * 1000
            
            self.sensor_data.depth_image = depth
            
        except Exception as e:
            logger.error(f"Error procesando imagen de profundidad: {e}")

    def _on_semantic_image(self, image):
        """Procesa imagen de segmentación semántica"""
        try:
            array = np.frombuffer(image.raw_data, dtype=np.dtype("uint8"))
            array = np.reshape(array, (image.height, image.width, 4))  # BGRA
            
            # El canal rojo contiene la clase semántica
            semantic_array = array[:, :, 2]  # R channel
            
            self.sensor_data.semantic_image = semantic_array
            
        except Exception as e:
            logger.error(f"Error procesando imagen semántica: {e}")

    def _on_lidar_data(self, lidar_data):
        """Procesa datos del LiDAR"""
        try:
            # Convertir a numpy array
            points = np.frombuffer(lidar_data.raw_data, dtype=np.dtype('f4'))
            points = np.reshape(points, (int(points.shape[0] / 4), 4))  # [x, y, z, intensity]
            
            self.sensor_data.lidar_points = points
            
        except Exception as e:
            logger.error(f"Error procesando datos LiDAR: {e}")

    def _on_radar_data(self, radar_data):
        """Procesa datos del Radar"""
        try:
            detections = []
            for detection in radar_data:
                detections.append({
                    'velocity': detection.velocity,
                    'azimuth': detection.azimuth,
                    'altitude': detection.altitude,
                    'depth': detection.depth
                })
            
            self.sensor_data.radar_detections = detections
            
        except Exception as e:
            logger.error(f"Error procesando datos Radar: {e}")

    def _on_gps_data(self, gps_data):
        """Procesa datos del GPS"""
        try:
            location = (gps_data.latitude, gps_data.longitude, gps_data.altitude)
            self.sensor_data.gps_location = location
            
        except Exception as e:
            logger.error(f"Error procesando datos GPS: {e}")

    def _on_imu_data(self, imu_data):
        """Procesa datos del IMU"""
        try:
            imu_dict = {
                'accelerometer': [imu_data.accelerometer.x, imu_data.accelerometer.y, imu_data.accelerometer.z],
                'gyroscope': [imu_data.gyroscope.x, imu_data.gyroscope.y, imu_data.gyroscope.z],
                'compass': imu_data.compass
            }
            
            self.sensor_data.imu_data = imu_dict
            
        except Exception as e:
            logger.error(f"Error procesando datos IMU: {e}")

    def _on_collision(self, collision_data):
        """Procesa eventos de colisión"""
        try:
            intensity = math.sqrt(
                collision_data.normal_impulse.x**2 +
                collision_data.normal_impulse.y**2 +
                collision_data.normal_impulse.z**2
            )
            
            self.sensor_data.collision_intensity = intensity
            self.sensor_data.collision_detected = True
            
            if self.collision_callback:
                self.collision_callback(collision_data)
            
            logger.warning(f"Colisión detectada con intensidad: {intensity}")
            
        except Exception as e:
            logger.error(f"Error procesando colisión: {e}")

    # Métodos de control del robot
    async def move_forward(self, throttle: float = 0.5, duration: float = 1.0):
        """Mueve el robot hacia adelante"""
        if not self.vehicle:
            return False
        
        try:
            control = carla.VehicleControl()
            control.throttle = min(max(throttle, 0.0), 1.0)
            control.steer = 0.0
            control.brake = 0.0
            control.hand_brake = False
            control.reverse = False
            
            self.vehicle.apply_control(control)
            await asyncio.sleep(duration)
            
            return True
            
        except Exception as e:
            logger.error(f"Error moviendo hacia adelante: {e}")
            return False

    async def move_backward(self, throttle: float = 0.5, duration: float = 1.0):
        """Mueve el robot hacia atrás"""
        if not self.vehicle:
            return False
        
        try:
            control = carla.VehicleControl()
            control.throttle = min(max(throttle, 0.0), 1.0)
            control.steer = 0.0
            control.brake = 0.0
            control.hand_brake = False
            control.reverse = True
            
            self.vehicle.apply_control(control)
            await asyncio.sleep(duration)
            
            return True
            
        except Exception as e:
            logger.error(f"Error moviendo hacia atrás: {e}")
            return False

    async def turn_left(self, steer: float = -0.5, throttle: float = 0.3, duration: float = 1.0):
        """Gira el robot a la izquierda"""
        if not self.vehicle:
            return False
        
        try:
            control = carla.VehicleControl()
            control.throttle = min(max(throttle, 0.0), 1.0)
            control.steer = min(max(steer, -1.0), 0.0)
            control.brake = 0.0
            control.hand_brake = False
            control.reverse = False
            
            self.vehicle.apply_control(control)
            await asyncio.sleep(duration)
            
            return True
            
        except Exception as e:
            logger.error(f"Error girando a la izquierda: {e}")
            return False

    async def turn_right(self, steer: float = 0.5, throttle: float = 0.3, duration: float = 1.0):
        """Gira el robot a la derecha"""
        if not self.vehicle:
            return False
        
        try:
            control = carla.VehicleControl()
            control.throttle = min(max(throttle, 0.0), 1.0)
            control.steer = min(max(steer, 0.0), 1.0)
            control.brake = 0.0
            control.hand_brake = False
            control.reverse = False
            
            self.vehicle.apply_control(control)
            await asyncio.sleep(duration)
            
            return True
            
        except Exception as e:
            logger.error(f"Error girando a la derecha: {e}")
            return False

    async def stop(self):
        """Detiene el robot completamente"""
        if not self.vehicle:
            return False
        
        try:
            control = carla.VehicleControl()
            control.throttle = 0.0
            control.steer = 0.0
            control.brake = 1.0
            control.hand_brake = True
            control.reverse = False
            
            self.vehicle.apply_control(control)
            
            return True
            
        except Exception as e:
            logger.error(f"Error deteniendo robot: {e}")
            return False

    # Navegación autónoma
    async def set_destination(self, target_location: carla.Location):
        """Establece un destino para navegación autónoma"""
        try:
            if not self.vehicle:
                return False
            
            # Obtener mapa del mundo
            world_map = self.world.get_map()
            
            # Encontrar waypoint más cercano al destino
            target_waypoint = world_map.get_waypoint(target_location)
            
            # Generar ruta usando A* básico
            current_location = self.vehicle.get_location()
            current_waypoint = world_map.get_waypoint(current_location)
            
            # Generar secuencia de waypoints
            self.waypoints = self._generate_path(current_waypoint, target_waypoint)
            self.current_target = target_location
            
            logger.info(f"Ruta generada con {len(self.waypoints)} waypoints")
            return True
            
        except Exception as e:
            logger.error(f"Error estableciendo destino: {e}")
            return False

    def _generate_path(self, start_waypoint: carla.Waypoint, 
                      end_waypoint: carla.Waypoint) -> deque:
        """Genera ruta básica entre dos waypoints"""
        path = deque()
        
        try:
            current = start_waypoint
            max_iterations = 1000  # Prevenir bucles infinitos
            
            for _ in range(max_iterations):
                path.append(current)
                
                # Si estamos cerca del destino, terminar
                distance = current.transform.location.distance(end_waypoint.transform.location)
                if distance < 5.0:  # 5 metros de tolerancia
                    path.append(end_waypoint)
                    break
                
                # Obtener siguiente waypoint
                next_waypoints = current.next(2.0)  # 2 metros adelante
                if not next_waypoints:
                    break
                
                # Seleccionar el waypoint que nos acerque más al destino
                best_waypoint = min(
                    next_waypoints,
                    key=lambda wp: wp.transform.location.distance(end_waypoint.transform.location)
                )
                
                current = best_waypoint
            
            return path
            
        except Exception as e:
            logger.error(f"Error generando ruta: {e}")
            return deque()

    async def follow_waypoints(self):
        """Sigue los waypoints establecidos"""
        if not self.waypoints or not self.vehicle:
            return
        
        try:
            while self.waypoints and self.simulation_mode == SimulationMode.FOLLOW_WAYPOINTS:
                target_waypoint = self.waypoints[0]
                current_location = self.vehicle.get_location()
                
                # Calcular dirección hacia el waypoint
                target_location = target_waypoint.transform.location
                direction = target_location - current_location
                distance = direction.length()
                
                # Si llegamos al waypoint, pasar al siguiente
                if distance < 3.0:  # 3 metros de tolerancia
                    self.waypoints.popleft()
                    if self.waypoint_reached_callback:
                        self.waypoint_reached_callback(target_waypoint)
                    continue
                
                # Calcular control para dirigirse al waypoint
                vehicle_transform = self.vehicle.get_transform()
                
                # Ángulo hacia el objetivo
                forward_vector = vehicle_transform.get_forward_vector()
                target_vector = direction / distance
                
                # Producto cruzado para determinar dirección de giro
                cross_product = forward_vector.x * target_vector.y - forward_vector.y * target_vector.x
                
                # Producto punto para determinar si estamos yendo hacia adelante
                dot_product = forward_vector.x * target_vector.x + forward_vector.y * target_vector.y
                
                # Calcular steering
                steer = np.clip(cross_product * 2.0, -1.0, 1.0)
                
                # Calcular throttle basado en distancia y alineación
                throttle = 0.6 if dot_product > 0.5 else 0.3
                
                # Aplicar control
                control = carla.VehicleControl()
                control.throttle = throttle
                control.steer = steer
                control.brake = 0.0
                control.hand_brake = False
                control.reverse = False
                
                self.vehicle.apply_control(control)
                
                await asyncio.sleep(0.1)  # 10 Hz de actualización
            
            # Detenerse al llegar al destino
            await self.stop()
            logger.info("Destino alcanzado")
            
        except Exception as e:
            logger.error(f"Error siguiendo waypoints: {e}")

    # Gestión del entorno
    async def set_weather(self, weather_condition: WeatherCondition):
        """Cambia las condiciones climáticas"""
        try:
            weather_presets = {
                WeatherCondition.CLEAR: carla.WeatherParameters.ClearNoon,
                WeatherCondition.CLOUDY: carla.WeatherParameters.CloudyNoon,
                WeatherCondition.WET: carla.WeatherParameters.WetNoon,
                WeatherCondition.HARD_RAIN: carla.WeatherParameters.HardRainNoon,
                WeatherCondition.SOFT_RAIN: carla.WeatherParameters.SoftRainNoon,
                WeatherCondition.FOG: carla.WeatherParameters(
                    cloudiness=100.0, precipitation=0.0, fog_density=80.0
                ),
                WeatherCondition.SUNSET: carla.WeatherParameters.ClearSunset,
                WeatherCondition.NIGHT: carla.WeatherParameters(
                    cloudiness=0.0, precipitation=0.0, sun_altitude_angle=-90.0
                )
            }
            
            weather = weather_presets.get(weather_condition, carla.WeatherParameters.ClearNoon)
            self.world.set_weather(weather)
            
            logger.info(f"Clima cambiado a: {weather_condition.value}")
            
        except Exception as e:
            logger.error(f"Error cambiando clima: {e}")

    async def spawn_traffic(self, num_vehicles: int = 50, num_pedestrians: int = 20):
        """Genera tráfico aleatorio en el mundo"""
        try:
            # Generar vehículos
            vehicle_blueprints = self.blueprint_library.filter('vehicle.*')
            vehicle_blueprints = [bp for bp in vehicle_blueprints if int(bp.get_attribute('number_of_wheels')) == 4]
            
            for i in range(num_vehicles):
                try:
                    blueprint = random.choice(vehicle_blueprints)
                    spawn_point = random.choice(self.spawn_points)
                    
                    vehicle = self.world.spawn_actor(blueprint, spawn_point)
                    if vehicle:
                        vehicle.set_autopilot(True)
                        
                except Exception:
                    continue  # Intentar con otro punto si falla
            
            # Generar peatones
            pedestrian_blueprints = self.blueprint_library.filter('walker.pedestrian.*')
            
            for i in range(num_pedestrians):
                try:
                    blueprint = random.choice(pedestrian_blueprints)
                    spawn_point = random.choice(self.spawn_points)
                    
                    # Ajustar posición para peatones
                    spawn_point.location.z += 1.0
                    
                    pedestrian = self.world.spawn_actor(blueprint, spawn_point)
                    
                except Exception:
                    continue
            
            logger.info(f"Tráfico generado: {num_vehicles} vehículos, {num_pedestrians} peatones")
            
        except Exception as e:
            logger.error(f"Error generando tráfico: {e}")

    # Estado y telemetría
    def get_robot_state(self) -> RobotState:
        """Obtiene el estado actual del robot"""
        if not self.vehicle:
            return RobotState(
                position=(0, 0, 0), rotation=(0, 0, 0), velocity=(0, 0, 0),
                acceleration=(0, 0, 0), is_moving=False, current_gear=0,
                steering_angle=0, health=100.0, collision_detected=False
            )
        
        try:
            transform = self.vehicle.get_transform()
            velocity = self.vehicle.get_velocity()
            acceleration = self.vehicle.get_acceleration()
            control = self.vehicle.get_control()
            
            return RobotState(
                position=(transform.location.x, transform.location.y, transform.location.z),
                rotation=(transform.rotation.pitch, transform.rotation.yaw, transform.rotation.roll),
                velocity=(velocity.x, velocity.y, velocity.z),
                acceleration=(acceleration.x, acceleration.y, acceleration.z),
                is_moving=velocity.length() > 0.1,
                current_gear=control.gear,
                steering_angle=control.steer,
                health=100.0 - (self.sensor_data.collision_intensity * 10),
                collision_detected=self.sensor_data.collision_intensity > 0
            )
            
        except Exception as e:
            logger.error(f"Error obteniendo estado del robot: {e}")
            return RobotState(
                position=(0, 0, 0), rotation=(0, 0, 0), velocity=(0, 0, 0),
                acceleration=(0, 0, 0), is_moving=False, current_gear=0,
                steering_angle=0, health=100.0, collision_detected=False
            )

    def get_sensor_data(self) -> SensorData:
        """Obtiene los datos actuales de todos los sensores"""
        return self.sensor_data

    # Limpieza y desconexión
    async def cleanup(self):
        """Limpia todos los recursos"""
        try:
            # Destruir sensores
            for sensor in self.sensors.values():
                if sensor and sensor.is_alive:
                    sensor.destroy()
            
            # Destruir vehículo
            if self.vehicle and self.vehicle.is_alive:
                self.vehicle.destroy()
            
            # Restaurar configuración del mundo
            if self.world and self.synchronous_mode:
                settings = self.world.get_settings()
                settings.synchronous_mode = False
                self.world.apply_settings(settings)
            
            self.sensors.clear()
            self.vehicle = None
            self.world = None
            self.client = None
            
            logger.info("Recursos de CARLA limpiados")
            
        except Exception as e:
            logger.error(f"Error limpiando recursos: {e}")

# =============================================================================
# FUNCIONES DE UTILIDAD
# =============================================================================

async def create_autonomous_mission(simulator: CarlaRobotSimulator,
                                  destination: Tuple[float, float, float],
                                  weather: WeatherCondition = WeatherCondition.CLEAR):
    """
    Crea una misión autónoma completa
    
    Args:
        simulator: Instancia del simulador
        destination: Coordenadas de destino (x, y, z)
        weather: Condiciones climáticas
    """
    try:
        # Configurar clima
        await simulator.set_weather(weather)
        
        # Generar tráfico
        await simulator.spawn_traffic(num_vehicles=30, num_pedestrians=15)
        
        # Establecer destino
        target_location = carla.Location(x=destination[0], y=destination[1], z=destination[2])
        await simulator.set_destination(target_location)
        
        # Cambiar a modo autónomo
        simulator.simulation_mode = SimulationMode.FOLLOW_WAYPOINTS
        
        # Iniciar navegación
        await simulator.follow_waypoints()
        
        logger.info("Misión autónoma completada")
        
    except Exception as e:
        logger.error(f"Error en misión autónoma: {e}")

def visualize_sensor_data(sensor_data: SensorData, window_name: str = "CARLA Sensors"):
    """
    Visualiza los datos de sensores en tiempo real
    
    Args:
        sensor_data: Datos de sensores
        window_name: Nombre de la ventana
    """
    try:
        if sensor_data.rgb_image is not None:
            # Crear visualización combinada
            rgb_img = sensor_data.rgb_image
            
            # Redimensionar para visualización
            display_img = cv2.resize(rgb_img, (800, 600))
            
            # Agregar información de telemetría
            if sensor_data.gps_location:
                lat, lon, alt = sensor_data.gps_location
                cv2.putText(display_img, f"GPS: {lat:.6f}, {lon:.6f}", 
                           (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
            
            if sensor_data.imu_data:
                compass = sensor_data.imu_data.get('compass', 0)
                cv2.putText(display_img, f"Compass: {compass:.1f}°", 
                           (10, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
            
            if sensor_data.collision_intensity > 0:
                cv2.putText(display_img, f"COLLISION: {sensor_data.collision_intensity:.1f}", 
                           (10, 90), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)
            
            # Mostrar LiDAR como overlay si está disponible
            if sensor_data.lidar_points is not None:
                lidar_overlay = create_lidar_overlay(sensor_data.lidar_points, display_img.shape)
                display_img = cv2.addWeighted(display_img, 0.8, lidar_overlay, 0.2, 0)
            
            cv2.imshow(window_name, display_img)
            
    except Exception as e:
        logger.error(f"Error visualizando datos de sensores: {e}")

def create_lidar_overlay(lidar_points: np.ndarray, image_shape: Tuple[int, int, int]) -> np.ndarray:
    """
    Crea overlay de visualización del LiDAR
    
    Args:
        lidar_points: Puntos del LiDAR
        image_shape: Dimensiones de la imagen base
        
    Returns:
        Imagen overlay del LiDAR
    """
    try:
        overlay = np.zeros(image_shape, dtype=np.uint8)
        
        if lidar_points is not None and len(lidar_points) > 0:
            # Proyectar puntos 3D a 2D para visualización
            points_2d = []
            
            for point in lidar_points:
                x, y, z, intensity = point
                
                # Proyección simple (vista superior)
                screen_x = int((x + 50) * image_shape[1] / 100)  # Normalizar rango [-50, 50] a ancho
                screen_y = int((y + 50) * image_shape[0] / 100)  # Normalizar rango [-50, 50] a alto
                
                if 0 <= screen_x < image_shape[1] and 0 <= screen_y < image_shape[0]:
                    # Color basado en intensidad
                    color_intensity = int(intensity * 255)
                    color = (0, color_intensity, 255 - color_intensity)
                    cv2.circle(overlay, (screen_x, screen_y), 1, color, -1)
        
        return overlay
        
    except Exception as e:
        logger.error(f"Error creando overlay LiDAR: {e}")
        return np.zeros(image_shape, dtype=np.uint8)

# =============================================================================
# EJEMPLO DE USO
# =============================================================================

if __name__ == "__main__":
    async def main():
        """Ejemplo de uso del simulador CARLA"""
        try:
            # Crear simulador
            simulator = CarlaRobotSimulator()
            
            # Conectar a CARLA
            if await simulator.connect():
                logger.info("Conexión exitosa")
                
                # Generar robot
                if await simulator.spawn_robot():
                    logger.info("Robot generado correctamente")
                    
                    # Configurar clima nocturno
                    await simulator.set_weather(WeatherCondition.NIGHT)
                    
                    # Generar tráfico
                    await simulator.spawn_traffic(num_vehicles=20, num_pedestrians=10)
                    
                    # Misión de ejemplo: navegar a una posición específica
                    await create_autonomous_mission(
                        simulator, 
                        destination=(100.0, 100.0, 0.0),
                        weather=WeatherCondition.CLEAR
                    )
                    
                    # Ejecutar simulación por 60 segundos
                    for i in range(600):  # 60 segundos a 10 Hz
                        state = simulator.get_robot_state()
                        sensor_data = simulator.get_sensor_data()
                        
                        # Visualizar datos si hay imagen disponible
                        if sensor_data.rgb_image is not None:
                            visualize_sensor_data(sensor_data)
                            
                            # Salir si se presiona 'q'
                            if cv2.waitKey(1) & 0xFF == ord('q'):
                                break
                        
                        await asyncio.sleep(0.1)
                    
                    # Limpiar recursos
                    await simulator.cleanup()
                    cv2.destroyAllWindows()
                    
                else:
                    logger.error("No se pudo generar el robot")
            else:
                logger.error("No se pudo conectar a CARLA")
                
        except Exception as e:
            logger.error(f"Error en simulación: {e}")

    # Ejecutar ejemplo
    asyncio.run(main())
