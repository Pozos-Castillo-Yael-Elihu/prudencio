"""
EXPRESIONES CONTROLLER - PRUDENCIO ROBOT
========================================

Sistema avanzado de control de expresiones faciales para el robot humanoide Prudencio.
Gestiona emociones, micro-expresiones y comunicación no verbal mediante servos y LEDs.

CARACTERÍSTICAS:
- 12 expresiones básicas + personalizable
- Control de intensidad emocional
- Transiciones suaves entre expresiones
- Sincronización con diálogos
- Detección de contexto emocional
- Sistema de micro-expresiones

AUTOR: YoyobubuXD (Yael Elihu Pozos Castillo)
FECHA: Agosto 2025
VERSIÓN: 2.0
"""

import asyncio
import time
import random
import math
from enum import Enum
from typing import Dict, List, Tuple, Optional, Callable
from dataclasses import dataclass
import logging
import json

# Configurar logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class FacialExpression(Enum):
    """Expresiones faciales disponibles."""
    NEUTRAL = "neutral"
    FELIZ = "happy"
    TRISTE = "sad"
    ENOJADO = "angry"
    SORPRENDIDO = "surprised"
    MIEDO = "fear"
    DISGUSTO = "disgust"
    PENSATIVO = "thinking"
    CONFUNDIDO = "confused"
    EMOCIONADO = "excited"
    CANSADO = "tired"
    CONCENTRADO = "focused"
    SONRIENTE = "smiling"
    GUIÑO = "wink"
    DURMIENDO = "sleeping"
    CUSTOM = "custom"

class EmotionIntensity(Enum):
    """Intensidad de las emociones."""
    MUY_BAJO = 0.2
    BAJO = 0.4
    MEDIO = 0.6
    ALTO = 0.8
    MUY_ALTO = 1.0

class ExpressionTrigger(Enum):
    """Disparadores de expresiones."""
    MANUAL = "manual"
    AUDIO_RESPONSE = "audio_response"
    CONTEXT_CHANGE = "context_change"
    EMOTION_DETECTION = "emotion_detection"
    TIMER = "timer"
    RANDOM = "random"

@dataclass
class FacialComponents:
    """Componentes faciales controlables."""
    # Cejas (0-180 grados)
    ceja_izquierda: float = 90
    ceja_derecha: float = 90
    
    # Ojos (0-180 para párpados, 0-255 para LEDs)
    parpado_izquierdo: float = 90
    parpado_derecho: float = 90
    led_ojo_izquierdo: int = 255  # Intensidad LED
    led_ojo_derecho: int = 255
    
    # Boca (servo + LEDs)
    boca_apertura: float = 90
    boca_curvatura: float = 90  # Sonrisa/ceño
    led_boca_r: int = 255
    led_boca_g: int = 255
    led_boca_b: int = 255
    
    def __post_init__(self):
        """Valida los rangos de los componentes."""
        # Validar servos (0-180)
        self.ceja_izquierda = max(0, min(180, self.ceja_izquierda))
        self.ceja_derecha = max(0, min(180, self.ceja_derecha))
        self.parpado_izquierdo = max(0, min(180, self.parpado_izquierdo))
        self.parpado_derecho = max(0, min(180, self.parpado_derecho))
        self.boca_apertura = max(0, min(180, self.boca_apertura))
        self.boca_curvatura = max(0, min(180, self.boca_curvatura))
        
        # Validar LEDs (0-255)
        self.led_ojo_izquierdo = max(0, min(255, self.led_ojo_izquierdo))
        self.led_ojo_derecho = max(0, min(255, self.led_ojo_derecho))
        self.led_boca_r = max(0, min(255, self.led_boca_r))
        self.led_boca_g = max(0, min(255, self.led_boca_g))
        self.led_boca_b = max(0, min(255, self.led_boca_b))

@dataclass
class ExpressionConfig:
    """Configuración de una expresión facial."""
    name: str
    components: FacialComponents
    duration: float = 2.0
    transition_in: float = 0.5
    transition_out: float = 0.5
    priority: int = 1  # 1-10, mayor número = mayor prioridad
    can_interrupt: bool = True
    auto_return_neutral: bool = True

class LEDController:
    """Controlador de LEDs para expresiones."""
    
    def __init__(self, pin: int, led_type: str = "RGB"):
        self.pin = pin
        self.led_type = led_type
        self.current_color = (255, 255, 255)
        self.brightness = 255
        self.is_blinking = False
        
    async def set_color(self, r: int, g: int, b: int, brightness: int = None):
        """Establece el color del LED."""
        if brightness is not None:
            self.brightness = max(0, min(255, brightness))
        
        # Aplicar brillo
        factor = self.brightness / 255.0
        final_r = int(r * factor)
        final_g = int(g * factor)
        final_b = int(b * factor)
        
        self.current_color = (final_r, final_g, final_b)
        self._write_led(final_r, final_g, final_b)
        
    async def fade_to_color(self, r: int, g: int, b: int, duration: float = 1.0):
        """Transición suave a un color."""
        start_r, start_g, start_b = self.current_color
        steps = int(duration * 30)  # 30 FPS
        step_delay = duration / steps
        
        for i in range(steps + 1):
            progress = i / steps
            current_r = int(start_r + (r - start_r) * progress)
            current_g = int(start_g + (g - start_g) * progress)
            current_b = int(start_b + (b - start_b) * progress)
            
            await self.set_color(current_r, current_g, current_b)
            await asyncio.sleep(step_delay)
    
    async def blink(self, times: int = 1, duration: float = 0.3, color: Tuple[int, int, int] = None):
        """Parpadeo de LED."""
        if color is None:
            color = self.current_color
            
        original_color = self.current_color
        
        for _ in range(times):
            await self.set_color(0, 0, 0)  # Apagar
            await asyncio.sleep(duration / 2)
            await self.set_color(*color)  # Encender
            await asyncio.sleep(duration / 2)
        
        await self.set_color(*original_color)  # Restaurar
    
    def _write_led(self, r: int, g: int, b: int):
        """Escribe valores al LED (simulado)."""
        logger.debug(f"LED pin {self.pin}: RGB({r}, {g}, {b})")

class ServoExpressionController:
    """Controlador de servo para expresiones faciales."""
    
    def __init__(self, pin: int, min_angle: int = 0, max_angle: int = 180):
        self.pin = pin
        self.min_angle = min_angle
        self.max_angle = max_angle
        self.current_angle = 90
        self.is_moving = False
        
    async def move_to(self, angle: float, duration: float = 1.0):
        """Mueve el servo a un ángulo específico."""
        angle = max(self.min_angle, min(self.max_angle, angle))
        
        start_angle = self.current_angle
        steps = int(duration * 50)  # 50 pasos por segundo
        step_delay = duration / steps
        
        self.is_moving = True
        
        for i in range(steps + 1):
            if not self.is_moving:
                break
                
            progress = i / steps
            smooth_progress = self._ease_in_out(progress)
            current = start_angle + (angle - start_angle) * smooth_progress
            
            self.current_angle = current
            self._write_servo(current)
            await asyncio.sleep(step_delay)
        
        self.current_angle = angle
        self.is_moving = False
    
    def _ease_in_out(self, t: float) -> float:
        """Función de interpolación suave."""
        return t * t * (3 - 2 * t)
    
    def _write_servo(self, angle: float):
        """Escribe el ángulo al servo (simulado)."""
        pulse_width = int(1000 + (angle / 180) * 1000)
        logger.debug(f"Servo pin {self.pin}: {angle:.1f}° (PWM: {pulse_width}μs)")
    
    def stop(self):
        """Detiene el movimiento del servo."""
        self.is_moving = False

class ExpresionesController:
    """
    Controlador principal de expresiones faciales del robot Prudencio.
    
    Gestiona todas las expresiones faciales mediante:
    - Control de servomotores para movimientos mecánicos
    - LEDs RGB para iluminación expresiva
    - Transiciones suaves entre expresiones
    - Sistema de prioridades y interrupciones
    - Micro-expresiones automáticas
    """
    
    def __init__(self):
        # Configuración de hardware
        self.servo_pins = {
            'ceja_izquierda': 8,
            'ceja_derecha': 9,
            'parpado_izquierdo': 10,
            'parpado_derecho': 11,
            'boca_apertura': 12,
            'boca_curvatura': 13
        }
        
        self.led_pins = {
            'ojo_izquierdo': 14,
            'ojo_derecho': 15,
            'boca': 16
        }
        
        # Inicializar controladores
        self.servos = {
            name: ServoExpressionController(pin) 
            for name, pin in self.servo_pins.items()
        }
        
        self.leds = {
            name: LEDController(pin, "RGB") 
            for name, pin in self.led_pins.items()
        }
        
        # Estado actual
        self.current_expression = FacialExpression.NEUTRAL
        self.current_components = FacialComponents()
        self.current_intensity = EmotionIntensity.MEDIO
        
        # Expresiones predefinidas
        self.expressions = self._initialize_expressions()
        
        # Control de estado
        self.is_initialized = False
        self.is_expressing = False
        self.expression_queue = []
        self.active_micro_expressions = False
        
        # Callbacks y eventos
        self.expression_callbacks: List[Callable] = []
        self.emotion_history = []
        
        # Configuración de micro-expresiones
        self.micro_expression_interval = 5.0  # segundos
        self.micro_expression_task = None
        
    async def initialize(self):
        """Inicializa el sistema de expresiones faciales."""
        try:
            logger.info("Inicializando sistema de expresiones faciales...")
            
            # Mover a posición neutral
            await self.set_expression(FacialExpression.NEUTRAL)
            
            # Realizar test de componentes
            await self._test_components()
            
            # Iniciar micro-expresiones
            await self.start_micro_expressions()
            
            self.is_initialized = True
            logger.info("Sistema de expresiones inicializado correctamente")
            return True
            
        except Exception as e:
            logger.error(f"Error inicializando expresiones: {e}")
            return False
    
    async def set_expression(self, expression: FacialExpression, 
                           intensity: EmotionIntensity = EmotionIntensity.MEDIO,
                           duration: float = None, force: bool = False):
        """Establece una expresión facial específica."""
        if not self.is_initialized:
            return False
        
        if expression not in self.expressions:
            logger.error(f"Expresión {expression} no encontrada")
            return False
        
        config = self.expressions[expression]
        
        # Verificar prioridades si no es forzado
        if not force and self.is_expressing:
            current_config = self.expressions.get(self.current_expression)
            if current_config and current_config.priority > config.priority:
                logger.info(f"Expresión {expression} bloqueada por prioridad")
                return False
        
        try:
            logger.info(f"Aplicando expresión: {expression.value} (intensidad: {intensity.value})")
            
            # Notificar inicio
            await self._notify_expression_event('start', expression, intensity)
            
            self.is_expressing = True
            
            # Aplicar intensidad a los componentes
            components = self._apply_intensity(config.components, intensity)
            
            # Transición de entrada
            await self._transition_to_components(components, config.transition_in)
            
            # Mantener expresión
            expression_duration = duration or config.duration
            await asyncio.sleep(expression_duration)
            
            # Transición de salida (si es necesario)
            if config.auto_return_neutral and expression != FacialExpression.NEUTRAL:
                neutral_config = self.expressions[FacialExpression.NEUTRAL]
                await self._transition_to_components(neutral_config.components, config.transition_out)
                self.current_expression = FacialExpression.NEUTRAL
            else:
                self.current_expression = expression
            
            self.current_intensity = intensity
            self.is_expressing = False
            
            # Guardar en historial
            self.emotion_history.append({
                'expression': expression,
                'intensity': intensity,
                'timestamp': time.time(),
                'duration': expression_duration
            })
            
            # Limpiar historial si es muy largo
            if len(self.emotion_history) > 100:
                self.emotion_history = self.emotion_history[-50:]
            
            # Notificar finalización
            await self._notify_expression_event('complete', expression, intensity)
            
            return True
            
        except Exception as e:
            logger.error(f"Error aplicando expresión {expression}: {e}")
            self.is_expressing = False
            await self._notify_expression_event('error', expression, intensity)
            return False
    
    async def queue_expression(self, expression: FacialExpression, 
                              intensity: EmotionIntensity = EmotionIntensity.MEDIO,
                              duration: float = None):
        """Añade una expresión a la cola de ejecución."""
        self.expression_queue.append({
            'expression': expression,
            'intensity': intensity,
            'duration': duration,
            'timestamp': time.time()
        })
        
        # Procesar cola si no está ocupado
        if not self.is_expressing:
            await self._process_expression_queue()
    
    async def _process_expression_queue(self):
        """Procesa la cola de expresiones."""
        while self.expression_queue and not self.is_expressing:
            item = self.expression_queue.pop(0)
            await self.set_expression(
                item['expression'],
                item['intensity'],
                item['duration']
            )
    
    async def create_custom_expression(self, name: str, components: FacialComponents,
                                     duration: float = 2.0, priority: int = 1):
        """Crea una expresión personalizada."""
        custom_config = ExpressionConfig(
            name=name,
            components=components,
            duration=duration,
            priority=priority
        )
        
        self.expressions[FacialExpression.CUSTOM] = custom_config
        logger.info(f"Expresión personalizada '{name}' creada")
        
        return custom_config
    
    async def blink(self, times: int = 1, duration: float = 0.3):
        """Parpadeo natural."""
        for _ in range(times):
            # Cerrar párpados
            await asyncio.gather(
                self.servos['parpado_izquierdo'].move_to(0, duration/3),
                self.servos['parpado_derecho'].move_to(0, duration/3)
            )
            
            await asyncio.sleep(duration/3)
            
            # Abrir párpados
            await asyncio.gather(
                self.servos['parpado_izquierdo'].move_to(90, duration/3),
                self.servos['parpado_derecho'].move_to(90, duration/3)
            )
            
            if times > 1:
                await asyncio.sleep(0.5)
    
    async def start_micro_expressions(self):
        """Inicia el sistema de micro-expresiones automáticas."""
        self.active_micro_expressions = True
        self.micro_expression_task = asyncio.create_task(self._micro_expression_loop())
        logger.info("Micro-expresiones activadas")
    
    async def stop_micro_expressions(self):
        """Detiene las micro-expresiones automáticas."""
        self.active_micro_expressions = False
        if self.micro_expression_task:
            self.micro_expression_task.cancel()
        logger.info("Micro-expresiones desactivadas")
    
    async def _micro_expression_loop(self):
        """Loop de micro-expresiones automáticas."""
        try:
            while self.active_micro_expressions:
                await asyncio.sleep(self.micro_expression_interval + random.uniform(-1, 1))
                
                if not self.is_expressing and self.current_expression == FacialExpression.NEUTRAL:
                    # Parpadeo ocasional
                    if random.random() < 0.7:
                        await self.blink()
                    
                    # Micro-expresiones sutiles
                    if random.random() < 0.3:
                        micro_expressions = [
                            FacialExpression.PENSATIVO,
                            FacialExpression.CONCENTRADO
                        ]
                        micro_expr = random.choice(micro_expressions)
                        await self.set_expression(micro_expr, EmotionIntensity.MUY_BAJO, 1.0)
                        
        except asyncio.CancelledError:
            pass
        except Exception as e:
            logger.error(f"Error en micro-expresiones: {e}")
    
    def _apply_intensity(self, components: FacialComponents, intensity: EmotionIntensity) -> FacialComponents:
        """Aplica intensidad a los componentes de una expresión."""
        factor = intensity.value
        
        # Crear copia de los componentes
        adjusted = FacialComponents()
        
        # Aplicar intensidad a cada componente
        # Para servos, interpolar desde posición neutral (90°)
        neutral_angle = 90
        
        adjusted.ceja_izquierda = neutral_angle + (components.ceja_izquierda - neutral_angle) * factor
        adjusted.ceja_derecha = neutral_angle + (components.ceja_derecha - neutral_angle) * factor
        adjusted.parpado_izquierdo = neutral_angle + (components.parpado_izquierdo - neutral_angle) * factor
        adjusted.parpado_derecho = neutral_angle + (components.parpado_derecho - neutral_angle) * factor
        adjusted.boca_apertura = neutral_angle + (components.boca_apertura - neutral_angle) * factor
        adjusted.boca_curvatura = neutral_angle + (components.boca_curvatura - neutral_angle) * factor
        
        # Para LEDs, aplicar intensidad directamente
        adjusted.led_ojo_izquierdo = int(components.led_ojo_izquierdo * factor)
        adjusted.led_ojo_derecho = int(components.led_ojo_derecho * factor)
        adjusted.led_boca_r = int(components.led_boca_r * factor)
        adjusted.led_boca_g = int(components.led_boca_g * factor)
        adjusted.led_boca_b = int(components.led_boca_b * factor)
        
        return adjusted
    
    async def _transition_to_components(self, components: FacialComponents, duration: float):
        """Transición suave a componentes específicos."""
        # Mover servos
        servo_tasks = [
            self.servos['ceja_izquierda'].move_to(components.ceja_izquierda, duration),
            self.servos['ceja_derecha'].move_to(components.ceja_derecha, duration),
            self.servos['parpado_izquierdo'].move_to(components.parpado_izquierdo, duration),
            self.servos['parpado_derecho'].move_to(components.parpado_derecho, duration),
            self.servos['boca_apertura'].move_to(components.boca_apertura, duration),
            self.servos['boca_curvatura'].move_to(components.boca_curvatura, duration)
        ]
        
        # Mover LEDs
        led_tasks = [
            self.leds['ojo_izquierdo'].fade_to_color(255, 255, 255, duration),  # Blanco por defecto
            self.leds['ojo_derecho'].fade_to_color(255, 255, 255, duration),
            self.leds['boca'].fade_to_color(
                components.led_boca_r, 
                components.led_boca_g, 
                components.led_boca_b, 
                duration
            )
        ]
        
        # Ejecutar todo en paralelo
        await asyncio.gather(*servo_tasks, *led_tasks)
        
        # Actualizar estado actual
        self.current_components = components
    
    async def _test_components(self):
        """Test básico de todos los componentes."""
        logger.info("Realizando test de componentes...")
        
        # Test de servos - movimiento completo
        test_sequence = [
            (45, 135),   # Rango bajo-alto
            (135, 45),   # Rango alto-bajo  
            (90, 90)     # Posición neutral
        ]
        
        for low, high in test_sequence:
            tasks = []
            for servo in self.servos.values():
                tasks.append(servo.move_to(low, 0.5))
            await asyncio.gather(*tasks)
            
            await asyncio.sleep(0.2)
            
            tasks = []
            for servo in self.servos.values():
                tasks.append(servo.move_to(high, 0.5))
            await asyncio.gather(*tasks)
            
            await asyncio.sleep(0.2)
        
        # Test de LEDs - ciclo de colores
        colors = [(255, 0, 0), (0, 255, 0), (0, 0, 255), (255, 255, 255)]
        
        for r, g, b in colors:
            for led in self.leds.values():
                await led.set_color(r, g, b)
            await asyncio.sleep(0.3)
        
        logger.info("Test de componentes completado")
    
    def _initialize_expressions(self) -> Dict[FacialExpression, ExpressionConfig]:
        """Inicializa las expresiones predefinidas."""
        expressions = {}
        
        # Expresión neutral
        expressions[FacialExpression.NEUTRAL] = ExpressionConfig(
            name="Neutral",
            components=FacialComponents(
                ceja_izquierda=90, ceja_derecha=90,
                parpado_izquierdo=90, parpado_derecho=90,
                boca_apertura=90, boca_curvatura=90,
                led_ojo_izquierdo=200, led_ojo_derecho=200,
                led_boca_r=255, led_boca_g=255, led_boca_b=255
            ),
            priority=1
        )
        
        # Expresión feliz
        expressions[FacialExpression.FELIZ] = ExpressionConfig(
            name="Feliz",
            components=FacialComponents(
                ceja_izquierda=110, ceja_derecha=110,
                parpado_izquierdo=120, parpado_derecho=120,
                boca_apertura=100, boca_curvatura=130,
                led_ojo_izquierdo=255, led_ojo_derecho=255,
                led_boca_r=255, led_boca_g=200, led_boca_b=0
            ),
            duration=3.0,
            priority=3
        )
        
        # Expresión triste
        expressions[FacialExpression.TRISTE] = ExpressionConfig(
            name="Triste",
            components=FacialComponents(
                ceja_izquierda=70, ceja_derecha=70,
                parpado_izquierdo=60, parpado_derecho=60,
                boca_apertura=80, boca_curvatura=60,
                led_ojo_izquierdo=100, led_ojo_derecho=100,
                led_boca_r=100, led_boca_g=150, led_boca_b=255
            ),
            duration=4.0,
            priority=4
        )
        
        # Expresión enojado
        expressions[FacialExpression.ENOJADO] = ExpressionConfig(
            name="Enojado",
            components=FacialComponents(
                ceja_izquierda=60, ceja_derecha=120,
                parpado_izquierdo=70, parpado_derecho=70,
                boca_apertura=70, boca_curvatura=50,
                led_ojo_izquierdo=255, led_ojo_derecho=255,
                led_boca_r=255, led_boca_g=50, led_boca_b=50
            ),
            duration=2.5,
            priority=5
        )
        
        # Expresión sorprendido
        expressions[FacialExpression.SORPRENDIDO] = ExpressionConfig(
            name="Sorprendido",
            components=FacialComponents(
                ceja_izquierda=130, ceja_derecha=130,
                parpado_izquierdo=150, parpado_derecho=150,
                boca_apertura=130, boca_curvatura=90,
                led_ojo_izquierdo=255, led_ojo_derecho=255,
                led_boca_r=255, led_boca_g=255, led_boca_b=100
            ),
            duration=2.0,
            priority=4
        )
        
        # Expresión pensativo
        expressions[FacialExpression.PENSATIVO] = ExpressionConfig(
            name="Pensativo",
            components=FacialComponents(
                ceja_izquierda=80, ceja_derecha=100,
                parpado_izquierdo=80, parpado_derecho=90,
                boca_apertura=85, boca_curvatura=85,
                led_ojo_izquierdo=150, led_ojo_derecho=200,
                led_boca_r=200, led_boca_g=200, led_boca_b=255
            ),
            duration=3.0,
            priority=2
        )
        
        # Expresión guiño
        expressions[FacialExpression.GUIÑO] = ExpressionConfig(
            name="Guiño",
            components=FacialComponents(
                ceja_izquierda=90, ceja_derecha=110,
                parpado_izquierdo=0, parpado_derecho=90,  # Ojo izquierdo cerrado
                boca_apertura=95, boca_curvatura=110,
                led_ojo_izquierdo=0, led_ojo_derecho=255,
                led_boca_r=255, led_boca_g=200, led_boca_b=150
            ),
            duration=1.0,
            priority=2
        )
        
        # Expresión durmiendo
        expressions[FacialExpression.DURMIENDO] = ExpressionConfig(
            name="Durmiendo",
            components=FacialComponents(
                ceja_izquierda=85, ceja_derecha=85,
                parpado_izquierdo=0, parpado_derecho=0,  # Ojos cerrados
                boca_apertura=85, boca_curvatura=95,
                led_ojo_izquierdo=0, led_ojo_derecho=0,  # LEDs apagados
                led_boca_r=50, led_boca_g=50, led_boca_b=100
            ),
            duration=5.0,
            priority=6,
            auto_return_neutral=False
        )
        
        return expressions
    
    async def _notify_expression_event(self, event_type: str, expression: FacialExpression, 
                                      intensity: EmotionIntensity):
        """Notifica eventos de expresiones a los callbacks."""
        for callback in self.expression_callbacks:
            try:
                await callback(event_type, expression, intensity)
            except Exception as e:
                logger.error(f"Error en callback de expresión: {e}")
    
    def add_expression_callback(self, callback: Callable):
        """Añade un callback para eventos de expresiones."""
        self.expression_callbacks.append(callback)
    
    def get_current_expression(self) -> Tuple[FacialExpression, EmotionIntensity]:
        """Retorna la expresión actual y su intensidad."""
        return self.current_expression, self.current_intensity
    
    def get_expression_list(self) -> List[str]:
        """Retorna lista de expresiones disponibles."""
        return [expr.value for expr in FacialExpression if expr != FacialExpression.CUSTOM]
    
    def get_emotion_history(self, limit: int = 10) -> List[Dict]:
        """Retorna el historial de emociones."""
        return self.emotion_history[-limit:]
    
    async def emergency_stop(self):
        """Parada de emergencia - retorna a neutral inmediatamente."""
        logger.warning("PARADA DE EMERGENCIA - Expresiones")
        
        # Detener todos los servos
        for servo in self.servos.values():
            servo.stop()
        
        # Apagar LEDs
        for led in self.leds.values():
            await led.set_color(0, 0, 0)
        
        # Resetear estado
        self.is_expressing = False
        self.expression_queue.clear()
        
        # Volver a neutral
        await self.set_expression(FacialExpression.NEUTRAL, force=True)
    
    async def shutdown(self):
        """Apaga el sistema de expresiones faciales."""
        logger.info("Apagando sistema de expresiones...")
        
        # Detener micro-expresiones
        await self.stop_micro_expressions()
        
        # Mover a neutral
        await self.set_expression(FacialExpression.NEUTRAL)
        
        # Apagar LEDs
        for led in self.leds.values():
            await led.set_color(0, 0, 0)
        
        # Detener servos
        for servo in self.servos.values():
            servo.stop()
        
        self.is_initialized = False
        logger.info("Sistema de expresiones apagado")

# Función de utilidad
def create_expresiones_controller():
    """Crea una nueva instancia del controlador de expresiones."""
    return ExpresionesController()

# Ejemplo de uso
if __name__ == "__main__":
    async def demo():
        """Demostración del sistema de expresiones."""
        expresiones = ExpresionesController()
        
        if await expresiones.initialize():
            print("Sistema inicializado. Ejecutando demostración...")
            
            # Demostrar varias expresiones
            demo_expressions = [
                (FacialExpression.FELIZ, EmotionIntensity.ALTO),
                (FacialExpression.SORPRENDIDO, EmotionIntensity.MUY_ALTO),
                (FacialExpression.PENSATIVO, EmotionIntensity.MEDIO),
                (FacialExpression.GUIÑO, EmotionIntensity.ALTO),
                (FacialExpression.NEUTRAL, EmotionIntensity.MEDIO)
            ]
            
            for expression, intensity in demo_expressions:
                await expresiones.set_expression(expression, intensity)
                await asyncio.sleep(1)
            
            await expresiones.shutdown()
        else:
            print("Error inicializando sistema de expresiones")
    
    # Ejecutar demo
    asyncio.run(demo())