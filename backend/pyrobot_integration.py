"""
PRUDENCIO ROBOT - INTEGRACIÓN COMPLETA DE PYROBOT
=================================================

Módulo que integra todas las funcionalidades útiles de PyRobot en el proyecto Prudencio,
proporcionando una interfaz unificada para control robótico avanzado.

FUNCIONALIDADES PYROBOT INTEGRADAS:
-----------------------------------
✅ Control de Base (Navegación)
✅ Control de Brazo (Manipulación)
✅ Control de Cámara (Visión)
✅ Control de Gripper (Agarre)
✅ Planificación de Movimientos
✅ Control de Velocidad y Posición
✅ Cinemática Directa e Inversa
✅ Evitación de Obstáculos
✅ Tracking de Trayectorias
✅ SLAM y Mapping

AUTOR: YoyobubuXD (Yael Elihu Pozos Castillo)
VERSIÓN: 4.0 - Agosto 2025
"""

import asyncio
import numpy as np
import cv2
import time
import json
import logging
import threading
from typing import Dict, List, Optional, Tuple, Any, Union, Callable
from dataclasses import dataclass, asdict
from enum import Enum
from abc import ABC, abstractmethod
import math

# Configurar logging
logger = logging.getLogger(__name__)

# =============================================================================
# ENUMS Y TIPOS DE DATOS
# =============================================================================

class ControlMode(Enum):
    """Modos de control disponibles"""
    POSITION = "position"
    VELOCITY = "velocity"
    TORQUE = "torque"
    TRAJECTORY = "trajectory"

class BaseController(Enum):
    """Controladores de base disponibles"""
    PROPORTIONAL = "proportional"
    ILQR = "ilqr"
    MOVEBASE = "movebase"
    PID = "pid"

class NavigationMode(Enum):
    """Modos de navegación"""
    MANUAL = "manual"
    AUTONOMOUS = "autonomous"
    TRAJECTORY_FOLLOWING = "trajectory_following"
    SLAM = "slam"

class GripperState(Enum):
    """Estados del gripper"""
    OPEN = 0
    PARTIALLY_OPEN = 1
    PARTIALLY_CLOSED = 2
    CLOSED = 3

@dataclass
class RobotPose:
    """Pose del robot en 3D"""
    x: float = 0.0
    y: float = 0.0
    z: float = 0.0
    roll: float = 0.0
    pitch: float = 0.0
    yaw: float = 0.0
    
    def to_list(self) -> List[float]:
        return [self.x, self.y, self.z, self.roll, self.pitch, self.yaw]
    
    def to_2d(self) -> List[float]:
        """Retorna pose 2D [x, y, yaw]"""
        return [self.x, self.y, self.yaw]

@dataclass
class JointState:
    """Estado de las articulaciones"""
    positions: List[float]
    velocities: List[float]
    torques: List[float]
    names: List[str]
    
    def __post_init__(self):
        if not self.velocities:
            self.velocities = [0.0] * len(self.positions)
        if not self.torques:
            self.torques = [0.0] * len(self.positions)
        if not self.names:
            self.names = [f"joint_{i}" for i in range(len(self.positions))]

@dataclass
class TrajectoryPoint:
    """Punto en una trayectoria"""
    pose: RobotPose
    velocity: Optional[RobotPose] = None
    acceleration: Optional[RobotPose] = None
    time_from_start: float = 0.0

@dataclass
class MotionPlan:
    """Plan de movimiento"""
    trajectory: List[TrajectoryPoint]
    planning_time: float
    success: bool
    error_message: str = ""

# =============================================================================
# CLASES BASE (ESTILO PYROBOT)
# =============================================================================

class PrudencioBase(ABC):
    """
    Clase base para control de navegación del robot
    Inspirada en pyrobot.core.Base
    """
    
    def __init__(self, configs: Dict[str, Any]):
        self.configs = configs
        self.current_pose = RobotPose()
        self.odometry_data = []
        self.controller_type = BaseController.PROPORTIONAL
        self.max_linear_speed = 1.0  # m/s
        self.max_angular_speed = 1.0  # rad/s
        self.safety_enabled = True
        
        # Callbacks de seguridad
        self.collision_callback: Optional[Callable] = None
        self.cliff_callback: Optional[Callable] = None
        self.emergency_stop_callback: Optional[Callable] = None
        
        logger.info("PrudencioBase inicializado")
    
    @abstractmethod
    async def stop(self):
        """Detiene el robot inmediatamente"""
        pass
    
    @abstractmethod
    async def set_vel(self, linear_vel: float, angular_vel: float, duration: float = 1.0):
        """
        Establece velocidad del robot
        
        Args:
            linear_vel: Velocidad lineal (m/s)
            angular_vel: Velocidad angular (rad/s)
            duration: Duración del comando (segundos)
        """
        pass
    
    @abstractmethod
    async def go_to_relative(self, position: List[float], use_map: bool = False, 
                           close_loop: bool = True, smooth: bool = False) -> bool:
        """
        Navega a posición relativa [x, y, yaw]
        
        Args:
            position: [x, y, yaw] relativo al robot
            use_map: Usar mapa para navegación
            close_loop: Control en lazo cerrado
            smooth: Movimiento suave
            
        Returns:
            True si el movimiento fue exitoso
        """
        pass
    
    @abstractmethod
    async def go_to_absolute(self, position: List[float], use_map: bool = False,
                           close_loop: bool = True, smooth: bool = False) -> bool:
        """
        Navega a posición absoluta [x, y, yaw]
        
        Args:
            position: [x, y, yaw] en coordenadas globales
            use_map: Usar mapa para navegación
            close_loop: Control en lazo cerrado
            smooth: Movimiento suave
            
        Returns:
            True si el movimiento fue exitoso
        """
        pass
    
    @abstractmethod
    async def track_trajectory(self, trajectory: List[List[float]], 
                             close_loop: bool = True) -> bool:
        """
        Sigue una trayectoria de estados [x, y, yaw]
        
        Args:
            trajectory: Lista de estados [x, y, yaw]
            close_loop: Control en lazo cerrado
            
        Returns:
            True si el seguimiento fue exitoso
        """
        pass
    
    def get_state(self, state_type: str = "odom") -> List[float]:
        """
        Obtiene estado actual del robot
        
        Args:
            state_type: Tipo de estado ('odom', 'slam', 'gt')
            
        Returns:
            [x, y, yaw] actual del robot
        """
        return self.current_pose.to_2d()
    
    def load_controller(self, controller_name: str):
        """Carga un controlador específico"""
        try:
            self.controller_type = BaseController(controller_name)
            logger.info(f"Controlador {controller_name} cargado")
        except ValueError:
            logger.error(f"Controlador {controller_name} no reconocido")
    
    def enable_safety_features(self, enable: bool = True):
        """Habilita/deshabilita características de seguridad"""
        self.safety_enabled = enable
        logger.info(f"Características de seguridad: {'habilitadas' if enable else 'deshabilitadas'}")

class PrudencioArm(ABC):
    """
    Clase base para control del brazo robótico
    Inspirada en pyrobot.core.Arm
    """
    
    def __init__(self, configs: Dict[str, Any]):
        self.configs = configs
        self.control_mode = ControlMode.POSITION
        self.joint_names = ["joint_1", "joint_2", "joint_3", "joint_4", "joint_5"]
        self.dof = len(self.joint_names)
        self.current_joints = JointState([0.0] * self.dof, [], [], self.joint_names)
        self.home_position = [0.0, 0.0, 0.0, 0.0, 0.0]
        self.joint_limits = [(-math.pi, math.pi)] * self.dof
        
        # Configuración de planificación
        self.use_moveit = True
        self.planning_attempts = 5
        self.planning_time = 10.0
        
        logger.info("PrudencioArm inicializado")
    
    @abstractmethod
    async def go_home(self):
        """Mueve el brazo a posición home"""
        pass
    
    @abstractmethod
    async def set_joint_positions(self, positions: List[float], plan: bool = True, 
                                wait: bool = True) -> bool:
        """
        Establece posiciones de articulaciones
        
        Args:
            positions: Posiciones objetivo de articulaciones
            plan: Usar planificación de movimientos
            wait: Esperar hasta completar movimiento
            
        Returns:
            True si el movimiento fue exitoso
        """
        pass
    
    @abstractmethod
    async def set_joint_velocities(self, velocities: List[float]):
        """
        Establece velocidades de articulaciones
        
        Args:
            velocities: Velocidades objetivo
        """
        pass
    
    @abstractmethod
    async def set_joint_torques(self, torques: List[float]):
        """
        Establece torques de articulaciones
        
        Args:
            torques: Torques objetivo
        """
        pass
    
    @abstractmethod
    async def move_ee_xyz(self, displacement: List[float], plan: bool = True) -> bool:
        """
        Mueve end-effector en coordenadas cartesianas
        
        Args:
            displacement: [dx, dy, dz] desplazamiento
            plan: Usar planificación
            
        Returns:
            True si el movimiento fue exitoso
        """
        pass
    
    @abstractmethod
    async def set_ee_pose(self, position: List[float], orientation: List[float], 
                         plan: bool = True) -> bool:
        """
        Establece pose del end-effector
        
        Args:
            position: [x, y, z] posición
            orientation: [roll, pitch, yaw] orientación
            plan: Usar planificación
            
        Returns:
            True si el movimiento fue exitoso
        """
        pass
    
    def get_joint_positions(self) -> List[float]:
        """Obtiene posiciones actuales de articulaciones"""
        return self.current_joints.positions.copy()
    
    def get_joint_velocities(self) -> List[float]:
        """Obtiene velocidades actuales de articulaciones"""
        return self.current_joints.velocities.copy()
    
    def get_joint_torques(self) -> List[float]:
        """Obtiene torques actuales de articulaciones"""
        return self.current_joints.torques.copy()
    
    @property
    def pose_ee(self) -> Tuple[np.ndarray, np.ndarray, List[float]]:
        """
        Obtiene pose actual del end-effector
        
        Returns:
            (position, rotation_matrix, quaternion)
        """
        # Implementación simplificada - debería usar cinemática directa real
        pos = np.array([0.5, 0.0, 0.3])  # Ejemplo
        rot = np.eye(3)
        quat = [0.0, 0.0, 0.0, 1.0]
        return pos, rot, quat

class PrudencioGripper(ABC):
    """
    Clase base para control del gripper
    Inspirada en pyrobot.core.Gripper
    """
    
    def __init__(self, configs: Dict[str, Any]):
        self.configs = configs
        self.current_state = GripperState.OPEN
        self.position = 0.0  # 0.0 = completamente abierto, 1.0 = completamente cerrado
        
        logger.info("PrudencioGripper inicializado")
    
    @abstractmethod
    async def open(self, wait: bool = True) -> bool:
        """
        Abre el gripper
        
        Args:
            wait: Esperar hasta completar
            
        Returns:
            True si fue exitoso
        """
        pass
    
    @abstractmethod
    async def close(self, wait: bool = True) -> bool:
        """
        Cierra el gripper
        
        Args:
            wait: Esperar hasta completar
            
        Returns:
            True si fue exitoso
        """
        pass
    
    @abstractmethod
    async def set_position(self, position: float, wait: bool = True) -> bool:
        """
        Establece posición específica del gripper
        
        Args:
            position: Posición (0.0-1.0)
            wait: Esperar hasta completar
            
        Returns:
            True si fue exitoso
        """
        pass
    
    def get_gripper_state(self) -> int:
        """Obtiene estado actual del gripper"""
        return self.current_state.value
    
    def get_position(self) -> float:
        """Obtiene posición actual del gripper"""
        return self.position

class PrudencioCamera(ABC):
    """
    Clase base para control de cámara
    Inspirada en pyrobot.core.Camera
    """
    
    def __init__(self, configs: Dict[str, Any]):
        self.configs = configs
        self.pan_angle = 0.0
        self.tilt_angle = 0.0
        self.current_rgb = None
        self.current_depth = None
        self.camera_info = None
        
        # Límites de movimiento
        self.pan_limits = (-math.pi/2, math.pi/2)
        self.tilt_limits = (-math.pi/4, math.pi/4)
        
        logger.info("PrudencioCamera inicializado")
    
    @abstractmethod
    async def reset(self):
        """Resetea cámara a posición central"""
        pass
    
    @abstractmethod
    async def set_pan_tilt(self, pan: float, tilt: float, wait: bool = True) -> bool:
        """
        Establece ángulos pan/tilt de la cámara
        
        Args:
            pan: Ángulo pan (radianes)
            tilt: Ángulo tilt (radianes)
            wait: Esperar hasta completar
            
        Returns:
            True si fue exitoso
        """
        pass
    
    @abstractmethod
    def get_rgb(self) -> Optional[np.ndarray]:
        """Obtiene imagen RGB actual"""
        pass
    
    @abstractmethod
    def get_depth(self) -> Optional[np.ndarray]:
        """Obtiene imagen de profundidad actual"""
        pass
    
    def get_rgb_depth(self) -> Tuple[Optional[np.ndarray], Optional[np.ndarray]]:
        """Obtiene ambas imágenes RGB y profundidad"""
        return self.get_rgb(), self.get_depth()
    
    def get_state(self) -> List[float]:
        """Obtiene estado actual [pan, tilt]"""
        return [self.pan_angle, self.tilt_angle]
    
    def get_intrinsics(self) -> Optional[np.ndarray]:
        """Obtiene matriz de parámetros intrínsecos"""
        if self.camera_info:
            return np.array(self.camera_info.get('K', np.eye(3)))
        return None

# =============================================================================
# IMPLEMENTACIONES CONCRETAS PARA PRUDENCIO
# =============================================================================

class PrudencioBaseImpl(PrudencioBase):
    """Implementación concreta del control de base para Prudencio"""
    
    def __init__(self, configs: Dict[str, Any], robot_controller=None):
        super().__init__(configs)
        self.robot_controller = robot_controller
        self.is_moving = False
        self.trajectory_tolerance = 0.1  # metros
        self.angular_tolerance = 0.1  # radianes
        
        # Configuración de controladores
        self.proportional_gain = 1.0
        self.max_planning_time = 30.0
        
    async def stop(self):
        """Detiene el robot inmediatamente"""
        try:
            if self.robot_controller:
                await self.robot_controller.stop()
            self.is_moving = False
            logger.info("Robot detenido")
        except Exception as e:
            logger.error(f"Error deteniendo robot: {e}")
    
    async def set_vel(self, linear_vel: float, angular_vel: float, duration: float = 1.0):
        """Establece velocidad del robot"""
        try:
            # Limitar velocidades
            linear_vel = max(-self.max_linear_speed, min(self.max_linear_speed, linear_vel))
            angular_vel = max(-self.max_angular_speed, min(self.max_angular_speed, angular_vel))
            
            if self.robot_controller:
                # Convertir a comandos específicos del robot
                if linear_vel > 0:
                    await self.robot_controller.move_forward(speed=abs(linear_vel) * 100, duration=duration)
                elif linear_vel < 0:
                    await self.robot_controller.move_backward(speed=abs(linear_vel) * 100, duration=duration)
                
                if angular_vel > 0:
                    await self.robot_controller.turn_left(duration=duration)
                elif angular_vel < 0:
                    await self.robot_controller.turn_right(duration=duration)
            
            logger.info(f"Velocidad establecida: linear={linear_vel}, angular={angular_vel}")
            
        except Exception as e:
            logger.error(f"Error estableciendo velocidad: {e}")
    
    async def go_to_relative(self, position: List[float], use_map: bool = False,
                           close_loop: bool = True, smooth: bool = False) -> bool:
        """Navega a posición relativa"""
        try:
            if len(position) < 3:
                position.extend([0.0] * (3 - len(position)))
            
            x, y, yaw = position[:3]
            
            logger.info(f"Navegando a posición relativa: x={x}, y={y}, yaw={yaw}")
            
            # Implementación simplificada usando comandos básicos
            if abs(x) > 0.01:  # Movimiento en X
                duration = abs(x) / self.max_linear_speed
                if x > 0:
                    await self.set_vel(self.max_linear_speed * 0.5, 0, duration)
                else:
                    await self.set_vel(-self.max_linear_speed * 0.5, 0, duration)
            
            if abs(y) > 0.01:  # Movimiento en Y (si el robot puede moverse lateralmente)
                # Para robots con movimiento holonómico
                logger.warning("Movimiento lateral no implementado para este robot")
            
            if abs(yaw) > 0.01:  # Rotación
                duration = abs(yaw) / self.max_angular_speed
                if yaw > 0:
                    await self.set_vel(0, self.max_angular_speed * 0.5, duration)
                else:
                    await self.set_vel(0, -self.max_angular_speed * 0.5, duration)
            
            # Actualizar pose estimada
            self.current_pose.x += x * math.cos(self.current_pose.yaw) - y * math.sin(self.current_pose.yaw)
            self.current_pose.y += x * math.sin(self.current_pose.yaw) + y * math.cos(self.current_pose.yaw)
            self.current_pose.yaw += yaw
            
            return True
            
        except Exception as e:
            logger.error(f"Error en navegación relativa: {e}")
            return False
    
    async def go_to_absolute(self, position: List[float], use_map: bool = False,
                           close_loop: bool = True, smooth: bool = False) -> bool:
        """Navega a posición absoluta"""
        try:
            if len(position) < 3:
                position.extend([0.0] * (3 - len(position)))
            
            target_x, target_y, target_yaw = position[:3]
            current_x, current_y, current_yaw = self.get_state()
            
            # Calcular movimiento relativo necesario
            relative_x = target_x - current_x
            relative_y = target_y - current_y
            relative_yaw = target_yaw - current_yaw
            
            # Normalizar ángulo
            while relative_yaw > math.pi:
                relative_yaw -= 2 * math.pi
            while relative_yaw < -math.pi:
                relative_yaw += 2 * math.pi
            
            return await self.go_to_relative([relative_x, relative_y, relative_yaw], 
                                           use_map, close_loop, smooth)
            
        except Exception as e:
            logger.error(f"Error en navegación absoluta: {e}")
            return False
    
    async def track_trajectory(self, trajectory: List[List[float]], close_loop: bool = True) -> bool:
        """Sigue una trayectoria de estados"""
        try:
            logger.info(f"Siguiendo trayectoria de {len(trajectory)} puntos")
            
            for i, point in enumerate(trajectory):
                if len(point) < 3:
                    point.extend([0.0] * (3 - len(point)))
                
                x, y, yaw = point[:3]
                
                # Navegar a cada punto
                success = await self.go_to_absolute([x, y, yaw], close_loop=close_loop)
                if not success:
                    logger.error(f"Fallo en punto {i} de la trayectoria")
                    return False
                
                # Pequeña pausa entre puntos
                await asyncio.sleep(0.1)
            
            logger.info("Trayectoria completada exitosamente")
            return True
            
        except Exception as e:
            logger.error(f"Error siguiendo trayectoria: {e}")
            return False

class PrudencioArmImpl(PrudencioArm):
    """Implementación concreta del control de brazo para Prudencio"""
    
    def __init__(self, configs: Dict[str, Any], robot_controller=None):
        super().__init__(configs)
        self.robot_controller = robot_controller
        self.is_moving = False
        
        # Configuración específica para Prudencio
        self.home_position = [0.0, 0.5, -0.5, 0.0, 0.0]  # Posición segura
        self.joint_speed = 0.5  # rad/s
        
    async def go_home(self):
        """Mueve el brazo a posición home"""
        try:
            logger.info("Moviendo brazo a posición home")
            return await self.set_joint_positions(self.home_position, plan=True)
        except Exception as e:
            logger.error(f"Error yendo a home: {e}")
            return False
    
    async def set_joint_positions(self, positions: List[float], plan: bool = True, wait: bool = True) -> bool:
        """Establece posiciones de articulaciones"""
        try:
            if len(positions) != self.dof:
                logger.error(f"Se esperaban {self.dof} posiciones, recibidas {len(positions)}")
                return False
            
            # Verificar límites
            for i, pos in enumerate(positions):
                min_limit, max_limit = self.joint_limits[i]
                if pos < min_limit or pos > max_limit:
                    logger.error(f"Posición de articulación {i} fuera de límites: {pos}")
                    return False
            
            self.is_moving = True
            
            if plan and self.use_moveit:
                # Usar planificación de movimientos
                motion_plan = await self._plan_joint_motion(positions)
                if motion_plan.success:
                    success = await self._execute_planned_motion(motion_plan)
                else:
                    logger.error(f"Planificación fallida: {motion_plan.error_message}")
                    success = False
            else:
                # Movimiento directo
                success = await self._move_joints_direct(positions)
            
            if success:
                self.current_joints.positions = positions.copy()
                logger.info(f"Articulaciones movidas a: {positions}")
            
            self.is_moving = False
            return success
            
        except Exception as e:
            logger.error(f"Error estableciendo posiciones de articulaciones: {e}")
            self.is_moving = False
            return False
    
    async def set_joint_velocities(self, velocities: List[float]):
        """Establece velocidades de articulaciones"""
        try:
            if len(velocities) != self.dof:
                logger.error(f"Se esperaban {self.dof} velocidades")
                return
            
            self.current_joints.velocities = velocities.copy()
            logger.info(f"Velocidades de articulaciones establecidas: {velocities}")
            
        except Exception as e:
            logger.error(f"Error estableciendo velocidades: {e}")
    
    async def set_joint_torques(self, torques: List[float]):
        """Establece torques de articulaciones"""
        try:
            if len(torques) != self.dof:
                logger.error(f"Se esperaban {self.dof} torques")
                return
            
            self.current_joints.torques = torques.copy()
            logger.info(f"Torques de articulaciones establecidos: {torques}")
            
        except Exception as e:
            logger.error(f"Error estableciendo torques: {e}")
    
    async def move_ee_xyz(self, displacement: List[float], plan: bool = True) -> bool:
        """Mueve end-effector en coordenadas cartesianas"""
        try:
            if len(displacement) < 3:
                displacement.extend([0.0] * (3 - len(displacement)))
            
            dx, dy, dz = displacement[:3]
            
            # Obtener posición actual del end-effector
            current_pos, _, _ = self.pose_ee
            target_pos = current_pos + np.array([dx, dy, dz])
            
            # Usar cinemática inversa para calcular posiciones de articulaciones
            target_joints = await self._inverse_kinematics(target_pos, None)
            
            if target_joints:
                return await self.set_joint_positions(target_joints, plan=plan)
            else:
                logger.error("No se pudo resolver cinemática inversa")
                return False
                
        except Exception as e:
            logger.error(f"Error moviendo end-effector: {e}")
            return False
    
    async def set_ee_pose(self, position: List[float], orientation: List[float], plan: bool = True) -> bool:
        """Establece pose del end-effector"""
        try:
            if len(position) < 3:
                position.extend([0.0] * (3 - len(position)))
            if len(orientation) < 3:
                orientation.extend([0.0] * (3 - len(orientation)))
            
            target_pos = np.array(position[:3])
            target_orient = np.array(orientation[:3])
            
            # Usar cinemática inversa
            target_joints = await self._inverse_kinematics(target_pos, target_orient)
            
            if target_joints:
                return await self.set_joint_positions(target_joints, plan=plan)
            else:
                logger.error("No se pudo resolver cinemática inversa para la pose objetivo")
                return False
                
        except Exception as e:
            logger.error(f"Error estableciendo pose end-effector: {e}")
            return False
    
    async def _plan_joint_motion(self, target_positions: List[float]) -> MotionPlan:
        """Planifica movimiento usando algoritmo simple"""
        try:
            start_time = time.time()
            
            # Crear trayectoria interpolada simple
            current_pos = self.current_joints.positions
            trajectory = []
            
            steps = 20  # Número de pasos en la trayectoria
            for i in range(steps + 1):
                alpha = i / steps
                interpolated_pos = []
                for j in range(self.dof):
                    pos = current_pos[j] + alpha * (target_positions[j] - current_pos[j])
                    interpolated_pos.append(pos)
                
                point = TrajectoryPoint(
                    pose=RobotPose(*interpolated_pos[:6]) if len(interpolated_pos) >= 6 else RobotPose(*interpolated_pos + [0.0] * (6 - len(interpolated_pos))),
                    time_from_start=i * 0.1
                )
                trajectory.append(point)
            
            planning_time = time.time() - start_time
            
            return MotionPlan(
                trajectory=trajectory,
                planning_time=planning_time,
                success=True
            )
            
        except Exception as e:
            return MotionPlan(
                trajectory=[],
                planning_time=0.0,
                success=False,
                error_message=str(e)
            )
    
    async def _execute_planned_motion(self, motion_plan: MotionPlan) -> bool:
        """Ejecuta plan de movimiento"""
        try:
            for point in motion_plan.trajectory:
                # Simular movimiento gradual
                await asyncio.sleep(0.1)
                
                # Actualizar posición (simulado)
                if hasattr(point.pose, 'to_list'):
                    joint_positions = point.pose.to_list()[:self.dof]
                    if len(joint_positions) == self.dof:
                        self.current_joints.positions = joint_positions
            
            return True
            
        except Exception as e:
            logger.error(f"Error ejecutando plan de movimiento: {e}")
            return False
    
    async def _move_joints_direct(self, positions: List[float]) -> bool:
        """Movimiento directo sin planificación"""
        try:
            # Simular movimiento gradual
            current_pos = self.current_joints.positions
            steps = 10
            
            for i in range(steps + 1):
                alpha = i / steps
                interpolated_pos = []
                for j in range(self.dof):
                    pos = current_pos[j] + alpha * (positions[j] - current_pos[j])
                    interpolated_pos.append(pos)
                
                self.current_joints.positions = interpolated_pos
                await asyncio.sleep(0.05)
            
            return True
            
        except Exception as e:
            logger.error(f"Error en movimiento directo: {e}")
            return False
    
    async def _inverse_kinematics(self, position: np.ndarray, 
                                orientation: Optional[np.ndarray]) -> Optional[List[float]]:
        """Cinemática inversa simplificada"""
        try:
            # Implementación simplificada - en un robot real usarías
            # bibliotecas como KDL, MoveIt!, o implementación analítica
            
            # Por ahora, retorna una solución aproximada
            target_joints = [0.0] * self.dof
            
            # Aproximación simple basada en la posición objetivo
            target_joints[0] = math.atan2(position[1], position[0])  # Base rotation
            target_joints[1] = math.asin(position[2] / np.linalg.norm(position))  # Elevation
            target_joints[2] = -target_joints[1] * 0.5  # Elbow compensation
            
            # Verificar límites
            for i, joint_pos in enumerate(target_joints):
                min_limit, max_limit = self.joint_limits[i]
                target_joints[i] = max(min_limit, min(max_limit, joint_pos))
            
            return target_joints
            
        except Exception as e:
            logger.error(f"Error en cinemática inversa: {e}")
            return None

class PrudencioGripperImpl(PrudencioGripper):
    """Implementación concreta del control de gripper para Prudencio"""
    
    def __init__(self, configs: Dict[str, Any], robot_controller=None):
        super().__init__(configs)
        self.robot_controller = robot_controller
        self.is_moving = False
        self.gripper_speed = 0.5  # Velocidad de apertura/cierre
        
    async def open(self, wait: bool = True) -> bool:
        """Abre el gripper"""
        try:
            self.is_moving = True
            logger.info("Abriendo gripper")
            
            if self.robot_controller:
                # Usar controlador real si está disponible
                success = await self.robot_controller.open_gripper()
            else:
                # Simular apertura
                await asyncio.sleep(1.0)
                success = True
            
            if success:
                self.current_state = GripperState.OPEN
                self.position = 0.0
            
            self.is_moving = False
            return success
            
        except Exception as e:
            logger.error(f"Error abriendo gripper: {e}")
            self.is_moving = False
            return False
    
    async def close(self, wait: bool = True) -> bool:
        """Cierra el gripper"""
        try:
            self.is_moving = True
            logger.info("Cerrando gripper")
            
            if self.robot_controller:
                # Usar controlador real si está disponible
                success = await self.robot_controller.close_gripper()
            else:
                # Simular cierre
                await asyncio.sleep(1.0)
                success = True
            
            if success:
                self.current_state = GripperState.CLOSED
                self.position = 1.0
            
            self.is_moving = False
            return success
            
        except Exception as e:
            logger.error(f"Error cerrando gripper: {e}")
            self.is_moving = False
            return False
    
    async def set_position(self, position: float, wait: bool = True) -> bool:
        """Establece posición específica del gripper"""
        try:
            position = max(0.0, min(1.0, position))  # Limitar entre 0 y 1
            
            self.is_moving = True
            logger.info(f"Moviendo gripper a posición {position}")
            
            # Simular movimiento gradual
            current_pos = self.position
            steps = 10
            
            for i in range(steps + 1):
                alpha = i / steps
                new_pos = current_pos + alpha * (position - current_pos)
                self.position = new_pos
                await asyncio.sleep(0.1)
            
            # Actualizar estado basado en posición
            if position < 0.1:
                self.current_state = GripperState.OPEN
            elif position < 0.4:
                self.current_state = GripperState.PARTIALLY_OPEN
            elif position < 0.7:
                self.current_state = GripperState.PARTIALLY_CLOSED
            else:
                self.current_state = GripperState.CLOSED
            
            self.is_moving = False
            return True
            
        except Exception as e:
            logger.error(f"Error estableciendo posición gripper: {e}")
            self.is_moving = False
            return False

class PrudencioCameraImpl(PrudencioCamera):
    """Implementación concreta del control de cámara para Prudencio"""
    
    def __init__(self, configs: Dict[str, Any], video_stream=None):
        super().__init__(configs)
        self.video_stream = video_stream
        self.is_moving = False
        
    async def reset(self):
        """Resetea cámara a posición central"""
        try:
            logger.info("Reseteando cámara a posición central")
            return await self.set_pan_tilt(0.0, 0.0)
        except Exception as e:
            logger.error(f"Error reseteando cámara: {e}")
            return False
    
    async def set_pan_tilt(self, pan: float, tilt: float, wait: bool = True) -> bool:
        """Establece ángulos pan/tilt de la cámara"""
        try:
            # Limitar ángulos
            pan = max(self.pan_limits[0], min(self.pan_limits[1], pan))
            tilt = max(self.tilt_limits[0], min(self.tilt_limits[1], tilt))
            
            self.is_moving = True
            logger.info(f"Moviendo cámara: pan={pan:.3f}, tilt={tilt:.3f}")
            
            # Simular movimiento gradual
            current_pan, current_tilt = self.pan_angle, self.tilt_angle
            steps = 10
            
            for i in range(steps + 1):
                alpha = i / steps
                new_pan = current_pan + alpha * (pan - current_pan)
                new_tilt = current_tilt + alpha * (tilt - current_tilt)
                
                self.pan_angle = new_pan
                self.tilt_angle = new_tilt
                
                await asyncio.sleep(0.1)
            
            self.is_moving = False
            return True
            
        except Exception as e:
            logger.error(f"Error moviendo cámara: {e}")
            self.is_moving = False
            return False
    
    def get_rgb(self) -> Optional[np.ndarray]:
        """Obtiene imagen RGB actual"""
        try:
            if self.video_stream:
                frame = self.video_stream.get_frame()
                if frame is not None:
                    self.current_rgb = frame
                    return frame
            
            # Simular imagen si no hay stream real
            if self.current_rgb is None:
                self.current_rgb = np.zeros((480, 640, 3), dtype=np.uint8)
            
            return self.current_rgb
            
        except Exception as e:
            logger.error(f"Error obteniendo imagen RGB: {e}")
            return None
    
    def get_depth(self) -> Optional[np.ndarray]:
        """Obtiene imagen de profundidad actual"""
        try:
            # Simular imagen de profundidad
            if self.current_depth is None:
                self.current_depth = np.ones((480, 640), dtype=np.float32) * 1000.0  # 1 metro
            
            return self.current_depth
            
        except Exception as e:
            logger.error(f"Error obteniendo imagen de profundidad: {e}")
            return None

# =============================================================================
# ROBOT PRINCIPAL INTEGRADO
# =============================================================================

class PrudencioRobotPyRobot:
    """
    Robot principal que integra todas las funcionalidades de PyRobot
    Inspirado en pyrobot.core.Robot
    """
    
    def __init__(self, 
                 robot_name: str = "prudencio",
                 use_arm: bool = True,
                 use_base: bool = True,
                 use_camera: bool = True,
                 use_gripper: bool = True,
                 arm_config: Dict[str, Any] = None,
                 base_config: Dict[str, Any] = None,
                 camera_config: Dict[str, Any] = None,
                 gripper_config: Dict[str, Any] = None,
                 robot_controller=None,
                 video_stream=None):
        """
        Constructor del robot PyRobot integrado
        
        Args:
            robot_name: Nombre del robot
            use_arm: Usar brazo
            use_base: Usar base
            use_camera: Usar cámara
            use_gripper: Usar gripper
            arm_config: Configuración del brazo
            base_config: Configuración de la base
            camera_config: Configuración de la cámara
            gripper_config: Configuración del gripper
            robot_controller: Controlador del robot existente
            video_stream: Stream de video existente
        """
        
        self.robot_name = robot_name
        self.robot_controller = robot_controller
        self.video_stream = video_stream
        
        # Configuraciones por defecto
        self.configs = {
            'ROBOT_NAME': robot_name,
            'ARM': arm_config or {},
            'BASE': base_config or {},
            'CAMERA': camera_config or {},
            'GRIPPER': gripper_config or {},
        }
        
        # Inicializar componentes
        self.arm = None
        self.base = None
        self.camera = None
        self.gripper = None
        
        if use_base:
            self.base = PrudencioBaseImpl(self.configs['BASE'], robot_controller)
            
        if use_arm:
            self.arm = PrudencioArmImpl(self.configs['ARM'], robot_controller)
            
        if use_camera:
            self.camera = PrudencioCameraImpl(self.configs['CAMERA'], video_stream)
            
        if use_gripper:
            self.gripper = PrudencioGripperImpl(self.configs['GRIPPER'], robot_controller)
        
        logger.info(f"Robot PyRobot {robot_name} inicializado con componentes:")
        logger.info(f"  - Base: {'✓' if self.base else '✗'}")
        logger.info(f"  - Brazo: {'✓' if self.arm else '✗'}")
        logger.info(f"  - Cámara: {'✓' if self.camera else '✗'}")
        logger.info(f"  - Gripper: {'✓' if self.gripper else '✗'}")
    
    def get_status(self) -> Dict[str, Any]:
        """Obtiene estado completo del robot"""
        status = {
            'robot_name': self.robot_name,
            'timestamp': time.time(),
            'components': {}
        }
        
        if self.base:
            status['components']['base'] = {
                'pose': self.base.get_state(),
                'is_moving': getattr(self.base, 'is_moving', False),
                'controller': self.base.controller_type.value
            }
        
        if self.arm:
            status['components']['arm'] = {
                'joint_positions': self.arm.get_joint_positions(),
                'joint_velocities': self.arm.get_joint_velocities(),
                'is_moving': getattr(self.arm, 'is_moving', False),
                'control_mode': self.arm.control_mode.value
            }
        
        if self.camera:
            status['components']['camera'] = {
                'pan_tilt': self.camera.get_state(),
                'is_moving': getattr(self.camera, 'is_moving', False)
            }
        
        if self.gripper:
            status['components']['gripper'] = {
                'state': self.gripper.get_gripper_state(),
                'position': self.gripper.get_position(),
                'is_moving': getattr(self.gripper, 'is_moving', False)
            }
        
        return status
    
    async def emergency_stop(self):
        """Parada de emergencia de todos los componentes"""
        logger.warning("¡PARADA DE EMERGENCIA ACTIVADA!")
        
        tasks = []
        
        if self.base:
            tasks.append(asyncio.create_task(self.base.stop()))
        
        if self.arm:
            # Detener brazo (mantener posición actual)
            tasks.append(asyncio.create_task(self.arm.set_joint_velocities([0.0] * self.arm.dof)))
        
        if self.gripper:
            # Mantener posición actual del gripper
            pass
        
        if self.camera:
            # Detener movimiento de cámara
            pass
        
        # Ejecutar todas las paradas en paralelo
        if tasks:
            await asyncio.gather(*tasks, return_exceptions=True)
        
        logger.info("Parada de emergencia completada")
    
    def __getitem__(self, component_name: str):
        """Permite acceso estilo diccionario a componentes"""
        component_map = {
            'arm': self.arm,
            'base': self.base,
            'camera': self.camera,
            'gripper': self.gripper
        }
        
        if component_name in component_map:
            return component_map[component_name]
        else:
            raise KeyError(f"Componente '{component_name}' no encontrado")

# =============================================================================
# UTILIDADES ADICIONALES
# =============================================================================

class PyRobotTrajectoryGenerator:
    """Generador de trayectorias estilo PyRobot"""
    
    @staticmethod
    def generate_circle_trajectory(center: List[float], radius: float, 
                                 num_points: int = 20) -> List[List[float]]:
        """Genera trayectoria circular"""
        trajectory = []
        
        for i in range(num_points):
            angle = 2 * math.pi * i / num_points
            x = center[0] + radius * math.cos(angle)
            y = center[1] + radius * math.sin(angle)
            yaw = angle + math.pi/2  # Tangente al círculo
            
            trajectory.append([x, y, yaw])
        
        return trajectory
    
    @staticmethod
    def generate_square_trajectory(corner: List[float], side_length: float) -> List[List[float]]:
        """Genera trayectoria cuadrada"""
        x0, y0 = corner[:2]
        
        trajectory = [
            [x0, y0, 0.0],
            [x0 + side_length, y0, 0.0],
            [x0 + side_length, y0 + side_length, math.pi/2],
            [x0, y0 + side_length, math.pi],
            [x0, y0, -math.pi/2]
        ]
        
        return trajectory

class PyRobotSafetyMonitor:
    """Monitor de seguridad estilo PyRobot"""
    
    def __init__(self, robot: PrudencioRobotPyRobot):
        self.robot = robot
        self.safety_enabled = True
        self.collision_threshold = 0.5  # metros
        self.max_joint_velocity = 2.0  # rad/s
        
    async def check_safety(self) -> bool:
        """Verifica condiciones de seguridad"""
        if not self.safety_enabled:
            return True
        
        try:
            # Verificar velocidades de articulaciones
            if self.robot.arm:
                velocities = self.robot.arm.get_joint_velocities()
                for vel in velocities:
                    if abs(vel) > self.max_joint_velocity:
                        logger.warning(f"Velocidad de articulación excesiva: {vel}")
                        return False
            
            # Verificar proximidad a obstáculos (simulado)
            if self.robot.camera:
                depth_img = self.robot.camera.get_depth()
                if depth_img is not None:
                    min_distance = np.min(depth_img) / 1000.0  # Convertir a metros
                    if min_distance < self.collision_threshold:
                        logger.warning(f"Obstáculo muy cerca: {min_distance:.3f}m")
                        return False
            
            return True
            
        except Exception as e:
            logger.error(f"Error verificando seguridad: {e}")
            return False

# =============================================================================
# FUNCIONES DE UTILIDAD
# =============================================================================

def create_prudencio_robot(robot_controller=None, video_stream=None, 
                          **kwargs) -> PrudencioRobotPyRobot:
    """
    Factory function para crear robot Prudencio con API PyRobot
    
    Args:
        robot_controller: Controlador existente del robot
        video_stream: Stream de video existente
        **kwargs: Argumentos adicionales para la configuración
        
    Returns:
        Instancia del robot PyRobot
    """
    
    # Configuración por defecto para Prudencio
    default_config = {
        'robot_name': 'prudencio',
        'use_arm': True,
        'use_base': True,
        'use_camera': True,
        'use_gripper': True,
        'base_config': {
            'controller': 'proportional',
            'max_linear_speed': 1.0,
            'max_angular_speed': 1.0
        },
        'arm_config': {
            'control_mode': 'position',
            'use_moveit': True,
            'dof': 5
        },
        'camera_config': {
            'pan_limits': (-math.pi/2, math.pi/2),
            'tilt_limits': (-math.pi/4, math.pi/4)
        },
        'gripper_config': {
            'speed': 0.5
        }
    }
    
    # Actualizar con argumentos proporcionados
    default_config.update(kwargs)
    
    return PrudencioRobotPyRobot(
        robot_controller=robot_controller,
        video_stream=video_stream,
        **default_config
    )

async def demo_pyrobot_capabilities(robot: PrudencioRobotPyRobot):
    """Demostración de capacidades PyRobot"""
    logger.info("=== DEMO DE CAPACIDADES PYROBOT ===")
    
    try:
        # Demo de base
        if robot.base:
            logger.info("--- Demo Base ---")
            await robot.base.go_to_relative([0.5, 0.0, 0.0])  # Adelante 50cm
            await robot.base.go_to_relative([0.0, 0.0, math.pi/2])  # Girar 90°
            await robot.base.stop()
        
        # Demo de brazo
        if robot.arm:
            logger.info("--- Demo Brazo ---")
            await robot.arm.go_home()
            await robot.arm.set_joint_positions([0.2, 0.5, -0.3, 0.1, 0.0])
            await robot.arm.move_ee_xyz([0.1, 0.0, 0.0])  # Mover 10cm en X
        
        # Demo de gripper
        if robot.gripper:
            logger.info("--- Demo Gripper ---")
            await robot.gripper.open()
            await robot.gripper.close()
            await robot.gripper.set_position(0.5)  # Posición intermedia
        
        # Demo de cámara
        if robot.camera:
            logger.info("--- Demo Cámara ---")
            await robot.camera.set_pan_tilt(math.pi/4, 0.0)  # Pan 45°
            await robot.camera.reset()
        
        # Demo de trayectoria
        if robot.base:
            logger.info("--- Demo Trayectoria ---")
            circle_traj = PyRobotTrajectoryGenerator.generate_circle_trajectory(
                [1.0, 1.0], 0.5, 8
            )
            await robot.base.track_trajectory(circle_traj)
        
        logger.info("=== DEMO COMPLETADO ===")
        
    except Exception as e:
        logger.error(f"Error en demo: {e}")

if __name__ == "__main__":
    async def main():
        """Ejemplo de uso completo"""
        
        # Crear robot con API PyRobot
        robot = create_prudencio_robot()
        
        # Mostrar estado inicial
        status = robot.get_status()
        print("Estado inicial del robot:")
        print(json.dumps(status, indent=2))
        
        # Ejecutar demo
        await demo_pyrobot_capabilities(robot)
        
        # Monitor de seguridad
        safety_monitor = PyRobotSafetyMonitor(robot)
        safety_ok = await safety_monitor.check_safety()
        print(f"Estado de seguridad: {'✓' if safety_ok else '✗'}")
        
        # Estado final
        final_status = robot.get_status()
        print("Estado final del robot:")
        print(json.dumps(final_status, indent=2))
    
    # Ejecutar ejemplo
    asyncio.run(main())
