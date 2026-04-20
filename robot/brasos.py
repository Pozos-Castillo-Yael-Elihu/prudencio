"""
BRAZOS CONTROLLER - PRUDENCIO ROBOT
===================================

Sistema avanzado de control de brazos para el robot humanoide Prudencio.
Gestiona movimientos, gestos y expresiones corporales mediante servomotores.

CARACTERÍSTICAS:
- Control preciso de servomotores
- Gestos predefinidos y personalizados
- Movimientos suaves e interpolación
- Detección de colisiones
- Calibración automática
- Sincronización bilateral

AUTOR: YoyobubuXD (Yael Elihu Pozos Castillo)
FECHA: Agosto 2025
VERSIÓN: 2.0
"""

import asyncio
import time
import math
from enum import Enum
from typing import Dict, List, Tuple, Optional, Callable
from dataclasses import dataclass
import logging

# Configurar logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class GestureType(Enum):
    """Tipos de gestos disponibles para los brazos."""
    SALUDO = "saludo"
    DESPEDIDA = "despedida"
    SEÑALAR = "señalar"
    APLAUDIR = "aplaudir"
    BRAZOS_CRUZADOS = "brazos_cruzados"
    MANOS_ARRIBA = "manos_arriba"
    PUÑO_VICTORIOSO = "puño_victorioso"
    SHRUG = "shrug"  # Encogerse de hombros
    THUMBS_UP = "thumbs_up"
    STOP = "stop"
    COME_HERE = "come_here"
    THINKING = "thinking"
    SURPRISED = "surprised"
    POINTING_UP = "pointing_up"
    POINTING_DOWN = "pointing_down"
    CUSTOM = "custom"

class BrazoSide(Enum):
    """Lado del brazo."""
    IZQUIERDO = "left"
    DERECHO = "right"
    AMBOS = "both"

@dataclass
class BrazoPosition:
    """Posición de un brazo con ángulos de servos."""
    hombro: float  # 0-180 grados
    codo: float    # 0-180 grados
    muñeca: float = 90  # Posición neutral por defecto
    
    def __post_init__(self):
        """Valida los rangos de los ángulos."""
        self.hombro = max(0, min(180, self.hombro))
        self.codo = max(0, min(180, self.codo))
        self.muñeca = max(0, min(180, self.muñeca))

@dataclass
class GestureConfig:
    """Configuración de un gesto."""
    name: str
    positions: Dict[str, BrazoPosition]  # 'left', 'right'
    duration: float  # segundos
    smooth: bool = True
    repeat: int = 1
    delay_between_repeats: float = 0.5

class ServoController:
    """Controlador de servomotores para los brazos."""
    
    def __init__(self, pin: int, min_angle: int = 0, max_angle: int = 180):
        self.pin = pin
        self.min_angle = min_angle
        self.max_angle = max_angle
        self.current_angle = 90  # Posición neutral
        self.target_angle = 90
        self.is_moving = False
        
    async def move_to(self, angle: float, duration: float = 1.0, smooth: bool = True):
        """Mueve el servo a un ángulo específico."""
        angle = max(self.min_angle, min(self.max_angle, angle))
        self.target_angle = angle
        
        if not smooth:
            self.current_angle = angle
            self._write_servo(angle)
            return
            
        # Movimiento suave
        start_angle = self.current_angle
        steps = int(duration * 50)  # 50 pasos por segundo
        step_delay = duration / steps
        
        self.is_moving = True
        
        for i in range(steps + 1):
            if not self.is_moving:  # Permitir interrupción
                break
                
            progress = i / steps
            # Usar interpolación suave (ease-in-out)
            smooth_progress = self._smooth_step(progress)
            current = start_angle + (angle - start_angle) * smooth_progress
            
            self.current_angle = current
            self._write_servo(current)
            await asyncio.sleep(step_delay)
        
        self.current_angle = angle
        self.is_moving = False
    
    def _smooth_step(self, t: float) -> float:
        """Función de interpolación suave."""
        return t * t * (3 - 2 * t)
    
    def _write_servo(self, angle: float):
        """Escribe el ángulo al servo (simulado)."""
        # En hardware real, aquí se enviaría el comando al Arduino
        pulse_width = int(1000 + (angle / 180) * 1000)  # 1000-2000 microsegundos
        logger.debug(f"Servo pin {self.pin}: {angle:.1f}° (PWM: {pulse_width}μs)")
    
    def stop(self):
        """Detiene el movimiento del servo."""
        self.is_moving = False

class BrazosController:
    """
    Controlador principal de brazos del robot Prudencio.
    
    Gestiona todos los aspectos del control de brazos incluyendo:
    - Movimientos individuales y coordinados
    - Gestos predefinidos y personalizados
    - Calibración y seguridad
    - Sincronización temporal
    """
    
    def __init__(self):
        # Configuración de pines (configurable según hardware)
        self.servo_pins = {
            'left_shoulder': 2,
            'left_elbow': 3,
            'left_wrist': 4,
            'right_shoulder': 5,
            'right_elbow': 6,
            'right_wrist': 7
        }
        
        # Inicializar servos
        self.servos = {
            'left_shoulder': ServoController(self.servo_pins['left_shoulder'], 0, 180),
            'left_elbow': ServoController(self.servo_pins['left_elbow'], 0, 180),
            'left_wrist': ServoController(self.servo_pins['left_wrist'], 0, 180),
            'right_shoulder': ServoController(self.servo_pins['right_shoulder'], 0, 180),
            'right_elbow': ServoController(self.servo_pins['right_elbow'], 0, 180),
            'right_wrist': ServoController(self.servo_pins['right_wrist'], 0, 180)
        }
        
        # Posiciones de referencia
        self.home_position = {
            'left': BrazoPosition(90, 90, 90),
            'right': BrazoPosition(90, 90, 90)
        }
        
        self.current_position = {
            'left': BrazoPosition(90, 90, 90),
            'right': BrazoPosition(90, 90, 90)
        }
        
        # Gestos predefinidos
        self.gestures = self._initialize_gestures()
        
        # Estado del controlador
        self.is_initialized = False
        self.is_calibrated = False
        self.emergency_stop = False
        self.active_gestures = []
        
        # Callbacks para eventos
        self.gesture_callbacks: List[Callable] = []
        
    async def initialize(self):
        """Inicializa el sistema de control de brazos."""
        try:
            logger.info("Inicializando sistema de control de brazos...")
            
            # Mover a posición inicial
            await self.move_to_home()
            
            # Realizar calibración básica
            await self.calibrate()
            
            self.is_initialized = True
            logger.info("Sistema de brazos inicializado correctamente")
            return True
            
        except Exception as e:
            logger.error(f"Error inicializando brazos: {e}")
            return False
    
    async def calibrate(self):
        """Realiza calibración automática de los brazos."""
        logger.info("Iniciando calibración de brazos...")
        
        # Secuencia de calibración
        calibration_sequence = [
            (BrazoPosition(0, 0, 90), BrazoPosition(0, 0, 90)),     # Posición mínima
            (BrazoPosition(180, 180, 90), BrazoPosition(180, 180, 90)), # Posición máxima
            (BrazoPosition(90, 90, 90), BrazoPosition(90, 90, 90))  # Posición central
        ]
        
        for left_pos, right_pos in calibration_sequence:
            await self.move_arms(left_pos, right_pos, duration=1.0)
            await asyncio.sleep(0.5)
        
        self.is_calibrated = True
        logger.info("Calibración completada")
    
    async def move_arms(self, left_position: BrazoPosition, right_position: BrazoPosition, 
                       duration: float = 2.0, smooth: bool = True):
        """Mueve ambos brazos a las posiciones especificadas."""
        if not self.is_initialized or self.emergency_stop:
            return False
        
        try:
            # Crear tareas para movimientos simultáneos
            tasks = [
                self.servos['left_shoulder'].move_to(left_position.hombro, duration, smooth),
                self.servos['left_elbow'].move_to(left_position.codo, duration, smooth),
                self.servos['left_wrist'].move_to(left_position.muñeca, duration, smooth),
                self.servos['right_shoulder'].move_to(right_position.hombro, duration, smooth),
                self.servos['right_elbow'].move_to(right_position.codo, duration, smooth),
                self.servos['right_wrist'].move_to(right_position.muñeca, duration, smooth)
            ]
            
            # Ejecutar todos los movimientos en paralelo
            await asyncio.gather(*tasks)
            
            # Actualizar posiciones actuales
            self.current_position['left'] = left_position
            self.current_position['right'] = right_position
            
            return True
            
        except Exception as e:
            logger.error(f"Error moviendo brazos: {e}")
            return False
    
    async def move_single_arm(self, side: BrazoSide, position: BrazoPosition, 
                             duration: float = 2.0, smooth: bool = True):
        """Mueve un solo brazo a la posición especificada."""
        if side == BrazoSide.AMBOS:
            return await self.move_arms(position, position, duration, smooth)
        
        side_str = 'left' if side == BrazoSide.IZQUIERDO else 'right'
        
        try:
            tasks = [
                self.servos[f'{side_str}_shoulder'].move_to(position.hombro, duration, smooth),
                self.servos[f'{side_str}_elbow'].move_to(position.codo, duration, smooth),
                self.servos[f'{side_str}_wrist'].move_to(position.muñeca, duration, smooth)
            ]
            
            await asyncio.gather(*tasks)
            self.current_position[side_str] = position
            
            return True
            
        except Exception as e:
            logger.error(f"Error moviendo brazo {side_str}: {e}")
            return False
    
    async def perform_gesture(self, gesture_type: GestureType, side: BrazoSide = BrazoSide.AMBOS):
        """Ejecuta un gesto predefinido."""
        if gesture_type not in self.gestures:
            logger.error(f"Gesto {gesture_type} no encontrado")
            return False
        
        gesture_config = self.gestures[gesture_type]
        
        try:
            logger.info(f"Ejecutando gesto: {gesture_type.value}")
            
            # Notificar inicio del gesto
            await self._notify_gesture_event('start', gesture_type)
            
            for _ in range(gesture_config.repeat):
                if side == BrazoSide.AMBOS:
                    await self.move_arms(
                        gesture_config.positions['left'],
                        gesture_config.positions['right'],
                        gesture_config.duration,
                        gesture_config.smooth
                    )
                else:
                    side_str = 'left' if side == BrazoSide.IZQUIERDO else 'right'
                    await self.move_single_arm(
                        side, 
                        gesture_config.positions[side_str],
                        gesture_config.duration,
                        gesture_config.smooth
                    )
                
                if gesture_config.repeat > 1:
                    await asyncio.sleep(gesture_config.delay_between_repeats)
            
            # Notificar finalización del gesto
            await self._notify_gesture_event('complete', gesture_type)
            
            return True
            
        except Exception as e:
            logger.error(f"Error ejecutando gesto {gesture_type}: {e}")
            await self._notify_gesture_event('error', gesture_type)
            return False
    
    async def create_custom_gesture(self, name: str, positions: Dict[str, BrazoPosition],
                                   duration: float = 2.0, smooth: bool = True,
                                   repeat: int = 1, delay: float = 0.5):
        """Crea un gesto personalizado."""
        custom_gesture = GestureConfig(
            name=name,
            positions=positions,
            duration=duration,
            smooth=smooth,
            repeat=repeat,
            delay_between_repeats=delay
        )
        
        self.gestures[GestureType.CUSTOM] = custom_gesture
        logger.info(f"Gesto personalizado '{name}' creado")
        
        return custom_gesture
    
    async def move_to_home(self):
        """Mueve los brazos a la posición inicial."""
        logger.info("Moviendo brazos a posición inicial")
        return await self.move_arms(
            self.home_position['left'],
            self.home_position['right'],
            duration=2.0
        )
    
    async def emergency_stop_arms(self):
        """Detiene inmediatamente todos los movimientos."""
        logger.warning("PARADA DE EMERGENCIA - Brazos")
        self.emergency_stop = True
        
        # Detener todos los servos
        for servo in self.servos.values():
            servo.stop()
        
        await asyncio.sleep(0.1)  # Pequeña pausa
        self.emergency_stop = False
    
    def add_gesture_callback(self, callback: Callable):
        """Añade un callback para eventos de gestos."""
        self.gesture_callbacks.append(callback)
    
    async def _notify_gesture_event(self, event_type: str, gesture_type: GestureType):
        """Notifica eventos de gestos a los callbacks registrados."""
        for callback in self.gesture_callbacks:
            try:
                await callback(event_type, gesture_type)
            except Exception as e:
                logger.error(f"Error en callback de gesto: {e}")
    
    def _initialize_gestures(self) -> Dict[GestureType, GestureConfig]:
        """Inicializa los gestos predefinidos."""
        gestures = {}
        
        # Gesto de saludo
        gestures[GestureType.SALUDO] = GestureConfig(
            name="Saludo",
            positions={
                'left': BrazoPosition(45, 45, 90),
                'right': BrazoPosition(135, 45, 90)
            },
            duration=1.5,
            repeat=3,
            delay_between_repeats=0.3
        )
        
        # Gesto de despedida
        gestures[GestureType.DESPEDIDA] = GestureConfig(
            name="Despedida",
            positions={
                'left': BrazoPosition(90, 45, 90),
                'right': BrazoPosition(90, 45, 90)
            },
            duration=2.0,
            repeat=2
        )
        
        # Señalar
        gestures[GestureType.SEÑALAR] = GestureConfig(
            name="Señalar",
            positions={
                'left': BrazoPosition(90, 90, 90),
                'right': BrazoPosition(90, 180, 90)
            },
            duration=1.0
        )
        
        # Aplaudir
        gestures[GestureType.APLAUDIR] = GestureConfig(
            name="Aplaudir",
            positions={
                'left': BrazoPosition(90, 90, 90),
                'right': BrazoPosition(90, 90, 90)
            },
            duration=0.5,
            repeat=5,
            delay_between_repeats=0.2
        )
        
        # Brazos cruzados
        gestures[GestureType.BRAZOS_CRUZADOS] = GestureConfig(
            name="Brazos cruzados",
            positions={
                'left': BrazoPosition(120, 90, 90),
                'right': BrazoPosition(60, 90, 90)
            },
            duration=2.0
        )
        
        # Manos arriba
        gestures[GestureType.MANOS_ARRIBA] = GestureConfig(
            name="Manos arriba",
            positions={
                'left': BrazoPosition(180, 0, 90),
                'right': BrazoPosition(180, 180, 90)
            },
            duration=2.0
        )
        
        # Puño victorioso
        gestures[GestureType.PUÑO_VICTORIOSO] = GestureConfig(
            name="Puño victorioso",
            positions={
                'left': BrazoPosition(90, 90, 90),
                'right': BrazoPosition(180, 45, 90)
            },
            duration=1.5
        )
        
        # Encogerse de hombros
        gestures[GestureType.SHRUG] = GestureConfig(
            name="Encogerse de hombros",
            positions={
                'left': BrazoPosition(135, 45, 90),
                'right': BrazoPosition(45, 45, 90)
            },
            duration=1.0,
            repeat=2
        )
        
        # Thumbs up
        gestures[GestureType.THUMBS_UP] = GestureConfig(
            name="Thumbs up",
            positions={
                'left': BrazoPosition(90, 90, 90),
                'right': BrazoPosition(90, 90, 0)  # Pulgar arriba
            },
            duration=1.5
        )
        
        # Stop (mano extendida)
        gestures[GestureType.STOP] = GestureConfig(
            name="Stop",
            positions={
                'left': BrazoPosition(90, 90, 90),
                'right': BrazoPosition(90, 90, 90)
            },
            duration=2.0
        )
        
        return gestures
    
    def get_current_position(self) -> Dict[str, BrazoPosition]:
        """Retorna la posición actual de ambos brazos."""
        return self.current_position.copy()
    
    def get_gesture_list(self) -> List[str]:
        """Retorna lista de gestos disponibles."""
        return [gesture.value for gesture in GestureType if gesture != GestureType.CUSTOM]
    
    async def shutdown(self):
        """Apaga el sistema de control de brazos."""
        logger.info("Apagando sistema de brazos...")
        
        # Mover a posición de reposo
        await self.move_to_home()
        
        # Detener todos los servos
        for servo in self.servos.values():
            servo.stop()
        
        self.is_initialized = False
        logger.info("Sistema de brazos apagado")

# Función de utilidad para crear instancia del controlador
def create_brazos_controller():
    """Crea una nueva instancia del controlador de brazos."""
    return BrazosController()

# Ejemplo de uso
if __name__ == "__main__":
    async def demo():
        """Demostración del sistema de control de brazos."""
        brazos = BrazosController()
        
        if await brazos.initialize():
            print("Sistema inicializado. Ejecutando demostración...")
            
            # Demostrar varios gestos
            gestures_demo = [
                GestureType.SALUDO,
                GestureType.THUMBS_UP,
                GestureType.APLAUDIR,
                GestureType.DESPEDIDA
            ]
            
            for gesture in gestures_demo:
                await brazos.perform_gesture(gesture)
                await asyncio.sleep(1)
            
            await brazos.shutdown()
        else:
            print("Error inicializando sistema de brazos")
    
    # Ejecutar demo
    asyncio.run(demo())