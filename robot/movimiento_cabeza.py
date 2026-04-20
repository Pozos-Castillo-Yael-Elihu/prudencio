"""
MOVIMIENTO CABEZA CONTROLLER - PRUDENCIO ROBOT
==============================================

Sistema avanzado de control de movimientos de cabeza para el robot humanoide Prudencio.
Gestiona movimientos naturales, seguimiento visual y expresiones corporales.

CARACTERÍSTICAS:
- Control preciso de pan/tilt con servos
- Movimientos naturales y suaves
- Gestos expresivos de cabeza
- Seguimiento de objetivos
- Comportamientos autónomos
- Sincronización con diálogos

AUTOR: YoyobubuXD (Yael Elihu Pozos Castillo)
FECHA: Agosto 2025
VERSIÓN: 2.0
"""

import asyncio
import time
import math
import random
from enum import Enum
from typing import Dict, List, Tuple, Optional, Callable
from dataclasses import dataclass
import logging

# Configurar logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class HeadMovement(Enum):
    """Tipos de movimientos de cabeza."""
    NOD_YES = "nod_yes"           # Asentir (sí)
    SHAKE_NO = "shake_no"         # Negar (no)
    TILT_LEFT = "tilt_left"       # Inclinar izquierda
    TILT_RIGHT = "tilt_right"     # Inclinar derecha
    LOOK_UP = "look_up"           # Mirar arriba
    LOOK_DOWN = "look_down"       # Mirar abajo
    LOOK_LEFT = "look_left"       # Mirar izquierda
    LOOK_RIGHT = "look_right"     # Mirar derecha
    SCAN_LEFT_RIGHT = "scan_lr"   # Escanear izq-der
    SCAN_UP_DOWN = "scan_ud"      # Escanear arriba-abajo
    CIRCLE_CLOCKWISE = "circle_cw"     # Círculo horario
    CIRCLE_COUNTER = "circle_ccw"      # Círculo antihorario
    CONFUSED = "confused"         # Confundido
    CURIOUS = "curious"           # Curioso
    THINKING = "thinking"         # Pensando
    SURPRISE = "surprise"         # Sorpresa
    FOLLOW = "follow"             # Seguir objetivo
    SEARCH = "search"             # Buscar
    CUSTOM = "custom"

class HeadBehavior(Enum):
    """Comportamientos autónomos de cabeza."""
    IDLE = "idle"                 # Reposo con micro-movimientos
    ATTENTIVE = "attentive"       # Atento al usuario
    SCANNING = "scanning"         # Escaneando entorno
    CONVERSATIONAL = "conversational"  # Modo conversación
    CURIOUS = "curious"           # Curioso explorando
    SLEEPY = "sleepy"            # Somnoliento
    ALERT = "alert"              # Alerta máxima

@dataclass
class HeadPosition:
    """Posición de la cabeza en coordenadas pan/tilt."""
    pan: float    # -90 a +90 grados (izq/der)
    tilt: float   # -45 a +45 grados (arriba/abajo)
    
    def __post_init__(self):
        """Valida los rangos de movimiento."""
        self.pan = max(-90, min(90, self.pan))
        self.tilt = max(-45, min(45, self.tilt))
    
    def to_servo_angles(self) -> Tuple[float, float]:
        """Convierte a ángulos de servo (0-180)."""
        pan_servo = 90 + self.pan      # -90..+90 -> 0..180
        tilt_servo = 90 - self.tilt    # -45..+45 -> 135..45
        return pan_servo, tilt_servo

@dataclass
class MovementConfig:
    """Configuración de un movimiento de cabeza."""
    name: str
    positions: List[HeadPosition]
    durations: List[float]         # Duración para cada posición
    smooth: bool = True
    repeat: int = 1
    delay_between_repeats: float = 0.5
    return_to_center: bool = True

class ServoHeadController:
    """Controlador de servo para movimientos de cabeza."""
    
    def __init__(self, pin: int, min_angle: float = 0, max_angle: float = 180):
        self.pin = pin
        self.min_angle = min_angle
        self.max_angle = max_angle
        self.current_angle = 90.0
        self.target_angle = 90.0
        self.is_moving = False
        self.movement_speed = 90.0  # grados por segundo
        
    async def move_to(self, angle: float, duration: float = None, smooth: bool = True):
        """Mueve el servo a un ángulo específico."""
        angle = max(self.min_angle, min(self.max_angle, angle))
        
        if duration is None:
            # Calcular duración basada en velocidad
            angle_diff = abs(angle - self.current_angle)
            duration = angle_diff / self.movement_speed
        
        self.target_angle = angle
        
        if not smooth or duration < 0.05:
            self.current_angle = angle
            self._write_servo(angle)
            return
        
        # Movimiento suave
        start_angle = self.current_angle
        steps = max(1, int(duration * 60))  # 60 FPS
        step_delay = duration / steps
        
        self.is_moving = True
        
        try:
            for i in range(steps + 1):
                if not self.is_moving:
                    break
                
                progress = i / steps
                # Usar interpolación suave
                smooth_progress = self._ease_in_out_cubic(progress)
                current = start_angle + (angle - start_angle) * smooth_progress
                
                self.current_angle = current
                self._write_servo(current)
                await asyncio.sleep(step_delay)
        finally:
            self.current_angle = angle
            self.is_moving = False
    
    def _ease_in_out_cubic(self, t: float) -> float:
        """Función de interpolación cúbica suave."""
        if t < 0.5:
            return 4 * t * t * t
        else:
            p = 2 * t - 2
            return 1 + p * p * p / 2
    
    def _write_servo(self, angle: float):
        """Escribe el ángulo al servo (simulado)."""
        pulse_width = int(1000 + (angle / 180) * 1000)
        logger.debug(f"Head servo pin {self.pin}: {angle:.1f}° (PWM: {pulse_width}μs)")
    
    def stop(self):
        """Detiene el movimiento del servo."""
        self.is_moving = False
    
    def set_speed(self, degrees_per_second: float):
        """Establece la velocidad de movimiento."""
        self.movement_speed = max(10, min(360, degrees_per_second))

class MovimientoCabezaController:
    """
    Controlador principal de movimientos de cabeza del robot Prudencio.
    
    Gestiona todos los aspectos del control de cabeza incluyendo:
    - Movimientos expresivos y comunicativos
    - Comportamientos autónomos
    - Seguimiento de objetivos
    - Sincronización con diálogos y emociones
    """
    
    def __init__(self):
        # Configuración de hardware
        self.servo_pins = {
            'pan': 6,   # Servo horizontal (izquierda/derecha)
            'tilt': 7   # Servo vertical (arriba/abajo)
        }
        
        # Inicializar servos
        self.servos = {
            'pan': ServoHeadController(self.servo_pins['pan'], 0, 180),
            'tilt': ServoHeadController(self.servo_pins['tilt'], 45, 135)  # Rango limitado para tilt
        }
        
        # Posiciones de referencia
        self.home_position = HeadPosition(0, 0)  # Centro
        self.current_position = HeadPosition(0, 0)
        
        # Límites de movimiento (grados)
        self.movement_limits = {
            'pan_min': -90,
            'pan_max': 90,
            'tilt_min': -45,
            'tilt_max': 45
        }
        
        # Movimientos predefinidos
        self.movements = self._initialize_movements()
        
        # Estado del controlador
        self.is_initialized = False
        self.is_moving = False
        self.current_behavior = HeadBehavior.IDLE
        self.behavior_task = None
        self.target_tracking = False
        self.target_position = None
        
        # Configuración de comportamientos
        self.behavior_config = {
            'micro_movement_interval': (3.0, 8.0),  # Rango de tiempo entre micro-movimientos
            'micro_movement_range': 5.0,            # Rango de micro-movimientos en grados
            'scanning_speed': 30.0,                 # Velocidad de escaneo
            'tracking_sensitivity': 2.0             # Sensibilidad de seguimiento
        }
        
        # Callbacks
        self.movement_callbacks: List[Callable] = []
        self.position_callbacks: List[Callable] = []
        
    async def initialize(self):
        """Inicializa el sistema de control de cabeza."""
        try:
            logger.info("Inicializando sistema de control de cabeza...")
            
            # Mover a posición inicial
            await self.move_to_home()
            
            # Configurar velocidades por defecto
            self.servos['pan'].set_speed(60)  # grados/segundo
            self.servos['tilt'].set_speed(45)
            
            # Realizar test de calibración
            await self._calibration_test()
            
            # Iniciar comportamiento por defecto
            await self.set_behavior(HeadBehavior.IDLE)
            
            self.is_initialized = True
            logger.info("Sistema de control de cabeza inicializado correctamente")
            return True
            
        except Exception as e:
            logger.error(f"Error inicializando control de cabeza: {e}")
            return False
    
    async def move_to_position(self, position: HeadPosition, duration: float = 1.0, 
                              smooth: bool = True):
        """Mueve la cabeza a una posición específica."""
        if not self.is_initialized:
            return False
        
        try:
            # Validar posición
            validated_position = HeadPosition(
                max(self.movement_limits['pan_min'], 
                    min(self.movement_limits['pan_max'], position.pan)),
                max(self.movement_limits['tilt_min'], 
                    min(self.movement_limits['tilt_max'], position.tilt))
            )
            
            # Convertir a ángulos de servo
            pan_angle, tilt_angle = validated_position.to_servo_angles()
            
            logger.debug(f"Moviendo cabeza a Pan:{validated_position.pan:.1f}° Tilt:{validated_position.tilt:.1f}°")
            
            self.is_moving = True
            
            # Mover ambos servos simultáneamente
            await asyncio.gather(
                self.servos['pan'].move_to(pan_angle, duration, smooth),
                self.servos['tilt'].move_to(tilt_angle, duration, smooth)
            )
            
            # Actualizar posición actual
            self.current_position = validated_position
            
            # Notificar callbacks
            await self._notify_position_callbacks(validated_position)
            
            self.is_moving = False
            return True
            
        except Exception as e:
            logger.error(f"Error moviendo cabeza: {e}")
            self.is_moving = False
            return False
    
    async def perform_movement(self, movement_type: HeadMovement, speed: float = 1.0, 
                              repeat: int = 1):
        """Ejecuta un movimiento predefinido."""
        if movement_type not in self.movements:
            logger.error(f"Movimiento {movement_type} no encontrado")
            return False
        
        try:
            config = self.movements[movement_type]
            
            logger.info(f"Ejecutando movimiento: {movement_type.value}")
            
            # Notificar inicio del movimiento
            await self._notify_movement_callbacks('start', movement_type)
            
            for rep in range(repeat or config.repeat):
                for i, position in enumerate(config.positions):
                    duration = config.durations[i] / speed if i < len(config.durations) else 1.0
                    await self.move_to_position(position, duration, config.smooth)
                
                if rep < (repeat or config.repeat) - 1:
                    await asyncio.sleep(config.delay_between_repeats)
            
            # Retornar al centro si está configurado
            if config.return_to_center:
                await self.move_to_home()
            
            # Notificar finalización
            await self._notify_movement_callbacks('complete', movement_type)
            
            return True
            
        except Exception as e:
            logger.error(f"Error ejecutando movimiento {movement_type}: {e}")
            await self._notify_movement_callbacks('error', movement_type)
            return False
    
    async def set_behavior(self, behavior: HeadBehavior):
        """Establece un comportamiento autónomo de cabeza."""
        # Detener comportamiento anterior
        if self.behavior_task:
            self.behavior_task.cancel()
        
        self.current_behavior = behavior
        
        if behavior != HeadBehavior.IDLE:
            self.behavior_task = asyncio.create_task(self._behavior_loop(behavior))
        
        logger.info(f"Comportamiento de cabeza cambiado a: {behavior.value}")
    
    async def _behavior_loop(self, behavior: HeadBehavior):
        """Loop de comportamiento autónomo."""
        try:
            while self.current_behavior == behavior:
                if behavior == HeadBehavior.IDLE:
                    await self._idle_behavior()
                elif behavior == HeadBehavior.SCANNING:
                    await self._scanning_behavior()
                elif behavior == HeadBehavior.CONVERSATIONAL:
                    await self._conversational_behavior()
                elif behavior == HeadBehavior.CURIOUS:
                    await self._curious_behavior()
                elif behavior == HeadBehavior.ATTENTIVE:
                    await self._attentive_behavior()
                elif behavior == HeadBehavior.SLEEPY:
                    await self._sleepy_behavior()
                elif behavior == HeadBehavior.ALERT:
                    await self._alert_behavior()
                else:
                    await asyncio.sleep(1.0)
                    
        except asyncio.CancelledError:
            pass
        except Exception as e:
            logger.error(f"Error en comportamiento {behavior}: {e}")
    
    async def _idle_behavior(self):
        """Comportamiento de reposo con micro-movimientos."""
        # Micro-movimientos ocasionales
        interval = random.uniform(*self.behavior_config['micro_movement_interval'])
        await asyncio.sleep(interval)
        
        if not self.is_moving and self.current_behavior == HeadBehavior.IDLE:
            # Pequeño movimiento aleatorio
            range_deg = self.behavior_config['micro_movement_range']
            pan_offset = random.uniform(-range_deg, range_deg)
            tilt_offset = random.uniform(-range_deg/2, range_deg/2)
            
            micro_position = HeadPosition(pan_offset, tilt_offset)
            await self.move_to_position(micro_position, 2.0, True)
            
            # Retornar al centro después de un momento
            await asyncio.sleep(random.uniform(1.0, 3.0))
            await self.move_to_home()
    
    async def _scanning_behavior(self):
        """Comportamiento de escaneo del entorno."""
        # Escaneo horizontal
        scan_positions = [
            HeadPosition(-60, 0),
            HeadPosition(-30, 10),
            HeadPosition(0, 5),
            HeadPosition(30, 10),
            HeadPosition(60, 0),
            HeadPosition(30, -5),
            HeadPosition(0, 0),
            HeadPosition(-30, -5)
        ]
        
        for position in scan_positions:
            if self.current_behavior != HeadBehavior.SCANNING:
                break
            await self.move_to_position(position, 1.5, True)
            await asyncio.sleep(0.5)
    
    async def _conversational_behavior(self):
        """Comportamiento conversacional natural."""
        # Movimientos sutiles que acompañan la conversación
        conv_movements = [
            HeadPosition(0, 5),      # Ligeramente arriba (atento)
            HeadPosition(-10, 2),    # Ligera inclinación
            HeadPosition(10, 3),     # Hacia el otro lado
            HeadPosition(0, 0)       # Centro
        ]
        
        for position in conv_movements:
            if self.current_behavior != HeadBehavior.CONVERSATIONAL:
                break
            await self.move_to_position(position, 2.0, True)
            await asyncio.sleep(random.uniform(2.0, 4.0))
    
    async def _curious_behavior(self):
        """Comportamiento curioso exploratorio."""
        # Movimientos de exploración
        await self.perform_movement(HeadMovement.TILT_LEFT)
        await asyncio.sleep(1.0)
        await self.perform_movement(HeadMovement.TILT_RIGHT)
        await asyncio.sleep(1.0)
        await self.perform_movement(HeadMovement.LOOK_UP)
        await asyncio.sleep(2.0)
    
    async def _attentive_behavior(self):
        """Comportamiento atento al usuario."""
        # Mantener posición centrada con pequeños ajustes
        attentive_position = HeadPosition(0, 8)  # Ligeramente hacia arriba
        await self.move_to_position(attentive_position, 1.0, True)
        await asyncio.sleep(random.uniform(5.0, 10.0))
    
    async def _sleepy_behavior(self):
        """Comportamiento somnoliento."""
        # Cabeza ligeramente hacia abajo, movimientos lentos
        sleepy_position = HeadPosition(
            random.uniform(-20, 20),
            random.uniform(-15, -5)
        )
        await self.move_to_position(sleepy_position, 3.0, True)
        await asyncio.sleep(random.uniform(8.0, 15.0))
    
    async def _alert_behavior(self):
        """Comportamiento de alerta máxima."""
        # Movimientos rápidos de exploración
        alert_positions = [
            HeadPosition(-45, 15),
            HeadPosition(45, 15),
            HeadPosition(0, 20),
            HeadPosition(-30, 0),
            HeadPosition(30, 0)
        ]
        
        for position in alert_positions:
            if self.current_behavior != HeadBehavior.ALERT:
                break
            await self.move_to_position(position, 0.8, True)
            await asyncio.sleep(0.3)
    
    async def start_target_tracking(self, target_position: Tuple[float, float]):
        """Inicia el seguimiento de un objetivo."""
        self.target_tracking = True
        self.target_position = target_position
        logger.info(f"Iniciando seguimiento de objetivo en: {target_position}")
        
        # Crear tarea de seguimiento
        asyncio.create_task(self._track_target())
    
    async def stop_target_tracking(self):
        """Detiene el seguimiento de objetivo."""
        self.target_tracking = False
        self.target_position = None
        logger.info("Seguimiento de objetivo detenido")
    
    async def _track_target(self):
        """Loop de seguimiento de objetivo."""
        try:
            while self.target_tracking and self.target_position:
                # Calcular posición de cabeza para mirar al objetivo
                target_x, target_y = self.target_position
                
                # Convertir coordenadas de objetivo a ángulos de cabeza
                # (implementación simplificada)
                pan_angle = max(-90, min(90, target_x * 90))
                tilt_angle = max(-45, min(45, target_y * 45))
                
                target_head_pos = HeadPosition(pan_angle, tilt_angle)
                await self.move_to_position(target_head_pos, 0.5, True)
                
                await asyncio.sleep(0.1)  # Actualización rápida
                
        except Exception as e:
            logger.error(f"Error en seguimiento de objetivo: {e}")
    
    async def express_emotion_with_head(self, emotion: str, intensity: float = 1.0):
        """Expresa emociones mediante movimientos de cabeza."""
        emotion_movements = {
            'happy': [HeadMovement.NOD_YES, HeadMovement.TILT_LEFT],
            'sad': [HeadMovement.LOOK_DOWN],
            'surprised': [HeadMovement.LOOK_UP, HeadMovement.TILT_RIGHT],
            'confused': [HeadMovement.CONFUSED],
            'thinking': [HeadMovement.THINKING],
            'curious': [HeadMovement.TILT_LEFT, HeadMovement.TILT_RIGHT]
        }
        
        if emotion.lower() in emotion_movements:
            movements = emotion_movements[emotion.lower()]
            for movement in movements:
                await self.perform_movement(movement, speed=intensity)
                await asyncio.sleep(0.5)
    
    async def move_to_home(self):
        """Mueve la cabeza a la posición inicial."""
        return await self.move_to_position(self.home_position, 1.5, True)
    
    async def _calibration_test(self):
        """Realiza un test de calibración de movimientos."""
        logger.info("Realizando test de calibración de cabeza...")
        
        test_positions = [
            HeadPosition(-45, 0),   # Izquierda
            HeadPosition(45, 0),    # Derecha
            HeadPosition(0, 30),    # Arriba
            HeadPosition(0, -30),   # Abajo
            HeadPosition(0, 0)      # Centro
        ]
        
        for position in test_positions:
            await self.move_to_position(position, 1.0, True)
            await asyncio.sleep(0.5)
        
        logger.info("Test de calibración completado")
    
    def _initialize_movements(self) -> Dict[HeadMovement, MovementConfig]:
        """Inicializa los movimientos predefinidos."""
        movements = {}
        
        # Asentir (sí)
        movements[HeadMovement.NOD_YES] = MovementConfig(
            name="Asentir",
            positions=[
                HeadPosition(0, 15),
                HeadPosition(0, -10),
                HeadPosition(0, 10),
                HeadPosition(0, 0)
            ],
            durations=[0.4, 0.4, 0.4, 0.4],
            repeat=2
        )
        
        # Negar (no)
        movements[HeadMovement.SHAKE_NO] = MovementConfig(
            name="Negar",
            positions=[
                HeadPosition(-25, 0),
                HeadPosition(25, 0),
                HeadPosition(-20, 0),
                HeadPosition(20, 0),
                HeadPosition(0, 0)
            ],
            durations=[0.3, 0.3, 0.3, 0.3, 0.4],
            repeat=1
        )
        
        # Confundido
        movements[HeadMovement.CONFUSED] = MovementConfig(
            name="Confundido",
            positions=[
                HeadPosition(-15, 5),
                HeadPosition(15, -5),
                HeadPosition(-10, -5),
                HeadPosition(10, 5),
                HeadPosition(0, 0)
            ],
            durations=[0.6, 0.6, 0.6, 0.6, 0.8]
        )
        
        # Pensando
        movements[HeadMovement.THINKING] = MovementConfig(
            name="Pensando",
            positions=[
                HeadPosition(-20, 10),
                HeadPosition(-25, 15),
                HeadPosition(-20, 10),
                HeadPosition(0, 0)
            ],
            durations=[1.0, 2.0, 1.0, 1.0]
        )
        
        # Sorpresa
        movements[HeadMovement.SURPRISE] = MovementConfig(
            name="Sorpresa",
            positions=[
                HeadPosition(0, 25),
                HeadPosition(-10, 20),
                HeadPosition(10, 20),
                HeadPosition(0, 15),
                HeadPosition(0, 0)
            ],
            durations=[0.3, 0.5, 0.5, 0.5, 0.8]
        )
        
        # Escaneo izquierda-derecha
        movements[HeadMovement.SCAN_LEFT_RIGHT] = MovementConfig(
            name="Escaneo horizontal",
            positions=[
                HeadPosition(-60, 0),
                HeadPosition(60, 0),
                HeadPosition(0, 0)
            ],
            durations=[2.0, 2.0, 1.0]
        )
        
        # Círculo completo
        movements[HeadMovement.CIRCLE_CLOCKWISE] = MovementConfig(
            name="Círculo horario",
            positions=[
                HeadPosition(0, 20),
                HeadPosition(30, 10),
                HeadPosition(30, -10),
                HeadPosition(0, -20),
                HeadPosition(-30, -10),
                HeadPosition(-30, 10),
                HeadPosition(0, 20),
                HeadPosition(0, 0)
            ],
            durations=[0.5] * 8
        )
        
        return movements
    
    async def _notify_movement_callbacks(self, event_type: str, movement: HeadMovement):
        """Notifica eventos de movimientos a los callbacks."""
        for callback in self.movement_callbacks:
            try:
                await callback(event_type, movement)
            except Exception as e:
                logger.error(f"Error en callback de movimiento: {e}")
    
    async def _notify_position_callbacks(self, position: HeadPosition):
        """Notifica cambios de posición a los callbacks."""
        for callback in self.position_callbacks:
            try:
                await callback(position)
            except Exception as e:
                logger.error(f"Error en callback de posición: {e}")
    
    def add_movement_callback(self, callback: Callable):
        """Añade un callback para eventos de movimientos."""
        self.movement_callbacks.append(callback)
    
    def add_position_callback(self, callback: Callable):
        """Añade un callback para cambios de posición."""
        self.position_callbacks.append(callback)
    
    def get_current_position(self) -> HeadPosition:
        """Retorna la posición actual de la cabeza."""
        return self.current_position
    
    def get_movement_list(self) -> List[str]:
        """Retorna lista de movimientos disponibles."""
        return [movement.value for movement in HeadMovement if movement != HeadMovement.CUSTOM]
    
    def get_current_behavior(self) -> HeadBehavior:
        """Retorna el comportamiento actual."""
        return self.current_behavior
    
    async def emergency_stop(self):
        """Parada de emergencia de movimientos de cabeza."""
        logger.warning("PARADA DE EMERGENCIA - Cabeza")
        
        # Detener servos
        for servo in self.servos.values():
            servo.stop()
        
        # Detener comportamientos
        if self.behavior_task:
            self.behavior_task.cancel()
        
        # Detener seguimiento
        await self.stop_target_tracking()
        
        self.is_moving = False
        
        # Mover a posición segura
        await self.move_to_home()
    
    async def shutdown(self):
        """Apaga el sistema de control de cabeza."""
        logger.info("Apagando sistema de control de cabeza...")
        
        # Detener comportamientos
        if self.behavior_task:
            self.behavior_task.cancel()
        
        # Detener seguimiento
        await self.stop_target_tracking()
        
        # Mover a posición de reposo
        await self.move_to_home()
        
        # Detener servos
        for servo in self.servos.values():
            servo.stop()
        
        self.is_initialized = False
        logger.info("Sistema de control de cabeza apagado")

# Función de utilidad
def create_movimiento_cabeza_controller():
    """Crea una nueva instancia del controlador de movimiento de cabeza."""
    return MovimientoCabezaController()

# Ejemplo de uso
if __name__ == "__main__":
    async def demo():
        """Demostración del sistema de control de cabeza."""
        cabeza = MovimientoCabezaController()
        
        if await cabeza.initialize():
            print("Sistema inicializado. Ejecutando demostración...")
            
            # Demostrar varios movimientos
            demo_movements = [
                HeadMovement.NOD_YES,
                HeadMovement.SHAKE_NO,
                HeadMovement.THINKING,
                HeadMovement.SURPRISE,
                HeadMovement.SCAN_LEFT_RIGHT
            ]
            
            for movement in demo_movements:
                print(f"Ejecutando: {movement.value}")
                await cabeza.perform_movement(movement)
                await asyncio.sleep(1)
            
            # Demostrar comportamientos
            print("Cambiando a comportamiento curioso...")
            await cabeza.set_behavior(HeadBehavior.CURIOUS)
            await asyncio.sleep(5)
            
            print("Cambiando a comportamiento conversacional...")
            await cabeza.set_behavior(HeadBehavior.CONVERSATIONAL)
            await asyncio.sleep(5)
            
            await cabeza.shutdown()
        else:
            print("Error inicializando sistema de control de cabeza")
    
    # Ejecutar demo
    asyncio.run(demo())