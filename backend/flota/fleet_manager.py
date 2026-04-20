"""
Gestión de flota de robots para el proyecto Prudencio.
Permite coordinar múltiples robots, asignar tareas y monitorear estado.
"""

import asyncio
import uuid
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
from enum import Enum
from dataclasses import dataclass, asdict
import json
import logging

logger = logging.getLogger(__name__)

class RobotStatus(str, Enum):
    """Estados posibles de un robot en la flota."""
    ACTIVE = "active"
    IDLE = "idle"
    MAINTENANCE = "maintenance"
    ERROR = "error"
    OFFLINE = "offline"

class TaskStatus(str, Enum):
    """Estados de las tareas asignadas."""
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"

@dataclass
class Robot:
    """Representa un robot en la flota."""
    id: str
    name: str
    status: RobotStatus
    location: Dict[str, float]  # {x, y, z}
    battery_level: float
    last_seen: datetime
    capabilities: List[str]
    current_task_id: Optional[str] = None
    metadata: Dict[str, Any] = None
    
    def __post_init__(self):
        if self.metadata is None:
            self.metadata = {}

@dataclass
class Task:
    """Representa una tarea que puede ser asignada a un robot."""
    id: str
    type: str
    description: str
    priority: int  # 1-10, mayor número = mayor prioridad
    status: TaskStatus
    assigned_robot_id: Optional[str]
    created_at: datetime
    estimated_duration: timedelta
    parameters: Dict[str, Any]
    required_capabilities: List[str]
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    
    def __post_init__(self):
        if self.parameters is None:
            self.parameters = {}

class FleetManager:
    """
    Gestor principal de la flota de robots.
    Coordina robots, asigna tareas y monitorea el estado general.
    """
    
    def __init__(self):
        self.robots: Dict[str, Robot] = {}
        self.tasks: Dict[str, Task] = {}
        self.task_queue: List[str] = []  # IDs de tareas pendientes
        self._running = False
        self._task_scheduler = None
    
    async def start(self):
        """Inicia el gestor de flota."""
        self._running = True
        self._task_scheduler = asyncio.create_task(self._task_scheduler_loop())
        logger.info("Gestor de flota iniciado")
    
    async def stop(self):
        """Detiene el gestor de flota."""
        self._running = False
        if self._task_scheduler:
            self._task_scheduler.cancel()
        logger.info("Gestor de flota detenido")
    
    def register_robot(self, robot_data: Dict[str, Any]) -> str:
        """
        Registra un nuevo robot en la flota.
        """
        robot_id = robot_data.get("id", str(uuid.uuid4()))
        
        robot = Robot(
            id=robot_id,
            name=robot_data["name"],
            status=RobotStatus.IDLE,
            location=robot_data.get("location", {"x": 0, "y": 0, "z": 0}),
            battery_level=robot_data.get("battery_level", 100.0),
            last_seen=datetime.now(),
            capabilities=robot_data.get("capabilities", []),
            metadata=robot_data.get("metadata", {})
        )
        
        self.robots[robot_id] = robot
        logger.info(f"Robot {robot.name} ({robot_id}) registrado en la flota")
        
        return robot_id
    
    def unregister_robot(self, robot_id: str) -> bool:
        """
        Elimina un robot de la flota.
        """
        if robot_id in self.robots:
            robot = self.robots[robot_id]
            
            # Cancelar tarea actual si existe
            if robot.current_task_id:
                self.cancel_task(robot.current_task_id)
            
            del self.robots[robot_id]
            logger.info(f"Robot {robot.name} ({robot_id}) eliminado de la flota")
            return True
        
        return False
    
    def update_robot_status(self, robot_id: str, status_data: Dict[str, Any]) -> bool:
        """
        Actualiza el estado de un robot.
        """
        if robot_id not in self.robots:
            return False
        
        robot = self.robots[robot_id]
        
        # Actualizar campos disponibles
        if "status" in status_data:
            robot.status = RobotStatus(status_data["status"])
        if "location" in status_data:
            robot.location = status_data["location"]
        if "battery_level" in status_data:
            robot.battery_level = status_data["battery_level"]
        if "metadata" in status_data:
            robot.metadata.update(status_data["metadata"])
        
        robot.last_seen = datetime.now()
        
        logger.debug(f"Estado del robot {robot_id} actualizado")
        return True
    
    def create_task(self, task_data: Dict[str, Any]) -> str:
        """
        Crea una nueva tarea y la añade a la cola.
        """
        task_id = task_data.get("id", str(uuid.uuid4()))
        
        task = Task(
            id=task_id,
            type=task_data["type"],
            description=task_data["description"],
            priority=task_data.get("priority", 5),
            status=TaskStatus.PENDING,
            assigned_robot_id=None,
            created_at=datetime.now(),
            estimated_duration=timedelta(seconds=task_data.get("estimated_duration", 300)),
            parameters=task_data.get("parameters", {}),
            required_capabilities=task_data.get("required_capabilities", [])
        )
        
        self.tasks[task_id] = task
        self.task_queue.append(task_id)
        self.task_queue.sort(key=lambda tid: self.tasks[tid].priority, reverse=True)
        
        logger.info(f"Tarea {task_id} creada: {task.description}")
        return task_id
    
    def cancel_task(self, task_id: str) -> bool:
        """
        Cancela una tarea.
        """
        if task_id not in self.tasks:
            return False
        
        task = self.tasks[task_id]
        
        if task.status == TaskStatus.IN_PROGRESS:
            # Notificar al robot que cancele la tarea
            if task.assigned_robot_id:
                robot = self.robots.get(task.assigned_robot_id)
                if robot:
                    robot.current_task_id = None
                    robot.status = RobotStatus.IDLE
        
        task.status = TaskStatus.CANCELLED
        
        # Remover de la cola si está pendiente
        if task_id in self.task_queue:
            self.task_queue.remove(task_id)
        
        logger.info(f"Tarea {task_id} cancelada")
        return True
    
    async def _task_scheduler_loop(self):
        """
        Loop principal del scheduler de tareas.
        """
        while self._running:
            try:
                await self._assign_tasks()
                await self._check_task_timeouts()
                await self._update_robot_health()
                await asyncio.sleep(5)  # Verificar cada 5 segundos
            except Exception as e:
                logger.error(f"Error en scheduler de tareas: {e}")
                await asyncio.sleep(1)
    
    async def _assign_tasks(self):
        """
        Asigna tareas pendientes a robots disponibles.
        """
        available_robots = [
            r for r in self.robots.values() 
            if r.status == RobotStatus.IDLE and r.current_task_id is None
        ]
        
        for task_id in self.task_queue.copy():
            if not available_robots:
                break
            
            task = self.tasks[task_id]
            if task.status != TaskStatus.PENDING:
                continue
            
            # Encontrar robot compatible
            suitable_robot = self._find_suitable_robot(task, available_robots)
            if suitable_robot:
                # Asignar tarea
                task.assigned_robot_id = suitable_robot.id
                task.status = TaskStatus.IN_PROGRESS
                task.started_at = datetime.now()
                
                suitable_robot.current_task_id = task_id
                suitable_robot.status = RobotStatus.ACTIVE
                
                self.task_queue.remove(task_id)
                available_robots.remove(suitable_robot)
                
                logger.info(f"Tarea {task_id} asignada a robot {suitable_robot.name}")
    
    def _find_suitable_robot(self, task: Task, available_robots: List[Robot]) -> Optional[Robot]:
        """
        Encuentra el robot más adecuado para una tarea.
        """
        suitable_robots = []
        
        for robot in available_robots:
            # Verificar capacidades requeridas
            if all(cap in robot.capabilities for cap in task.required_capabilities):
                # Verificar nivel de batería (mínimo 20%)
                if robot.battery_level >= 20.0:
                    suitable_robots.append(robot)
        
        if not suitable_robots:
            return None
        
        # Priorizar robot con mayor batería
        return max(suitable_robots, key=lambda r: r.battery_level)
    
    async def _check_task_timeouts(self):
        """
        Verifica tareas que han excedido su tiempo estimado.
        """
        now = datetime.now()
        
        for task in self.tasks.values():
            if task.status == TaskStatus.IN_PROGRESS and task.started_at:
                elapsed = now - task.started_at
                if elapsed > task.estimated_duration * 2:  # 200% del tiempo estimado
                    logger.warning(f"Tarea {task.id} ha excedido el tiempo estimado")
                    # Podrías implementar lógica adicional aquí
    
    async def _update_robot_health(self):
        """
        Actualiza el estado de salud de los robots.
        """
        now = datetime.now()
        timeout = timedelta(minutes=5)
        
        for robot in self.robots.values():
            # Marcar robots como offline si no han reportado en 5 minutos
            if now - robot.last_seen > timeout:
                if robot.status != RobotStatus.OFFLINE:
                    robot.status = RobotStatus.OFFLINE
                    if robot.current_task_id:
                        self.cancel_task(robot.current_task_id)
                    logger.warning(f"Robot {robot.name} marcado como offline")
    
    def get_fleet_status(self) -> Dict[str, Any]:
        """
        Obtiene el estado general de la flota.
        """
        total_robots = len(self.robots)
        active_robots = sum(1 for r in self.robots.values() if r.status == RobotStatus.ACTIVE)
        idle_robots = sum(1 for r in self.robots.values() if r.status == RobotStatus.IDLE)
        offline_robots = sum(1 for r in self.robots.values() if r.status == RobotStatus.OFFLINE)
        
        total_tasks = len(self.tasks)
        pending_tasks = len(self.task_queue)
        active_tasks = sum(1 for t in self.tasks.values() if t.status == TaskStatus.IN_PROGRESS)
        completed_tasks = sum(1 for t in self.tasks.values() if t.status == TaskStatus.COMPLETED)
        
        return {
            "fleet": {
                "total_robots": total_robots,
                "active_robots": active_robots,
                "idle_robots": idle_robots,
                "offline_robots": offline_robots
            },
            "tasks": {
                "total_tasks": total_tasks,
                "pending_tasks": pending_tasks,
                "active_tasks": active_tasks,
                "completed_tasks": completed_tasks
            },
            "timestamp": datetime.now().isoformat()
        }
    
    def get_robot_list(self) -> List[Dict[str, Any]]:
        """
        Obtiene la lista de todos los robots.
        """
        return [asdict(robot) for robot in self.robots.values()]
    
    def get_task_list(self) -> List[Dict[str, Any]]:
        """
        Obtiene la lista de todas las tareas.
        """
        return [asdict(task) for task in self.tasks.values()]
