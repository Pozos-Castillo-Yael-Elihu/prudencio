"""
SEGUIR MIRADA CONTROLLER - PRUDENCIO ROBOT
==========================================

Sistema avanzado de seguimiento de mirada y contacto visual para el robot Prudencio.
Detecta caras, objetos y gestos para mantener contacto visual natural con el usuario.

CARACTERÍSTICAS:
- Detección de caras en tiempo real
- Seguimiento de ojos y contacto visual
- Predicción de movimientos
- Comportamientos de mirada naturales
- Integración con expresiones faciales
- Detección de atención del usuario

AUTOR: YoyobubuXD (Yael Elihu Pozos Castillo)
FECHA: Agosto 2025
VERSIÓN: 2.0
"""

import asyncio
import cv2
import numpy as np
import time
import math
import random
from enum import Enum
from typing import Dict, List, Tuple, Optional, Callable, Any
from dataclasses import dataclass
import logging

# Configurar logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class GazeTarget(Enum):
    """Tipos de objetivos de mirada."""
    FACE = "face"               # Cara detectada
    EYES = "eyes"               # Ojos específicos
    HAND = "hand"               # Mano detectada
    OBJECT = "object"           # Objeto de interés
    MOVEMENT = "movement"       # Movimiento detectado
    MANUAL = "manual"           # Objetivo manual
    SEARCH = "search"           # Búsqueda activa

class GazeBehavior(Enum):
    """Comportamientos de mirada."""
    NATURAL = "natural"         # Mirada natural con parpadeos
    FOCUSED = "focused"         # Mirada enfocada en objetivo
    SCANNING = "scanning"       # Escaneando el entorno
    CURIOUS = "curious"         # Mirada curiosa explorando
    SHY = "shy"                # Mirada tímida (evita contacto)
    ATTENTIVE = "attentive"     # Atento al usuario principal
    SLEEPY = "sleepy"          # Mirada soñolienta
    EXCITED = "excited"         # Mirada emocionada

class AttentionLevel(Enum):
    """Niveles de atención detectados."""
    NONE = 0
    LOW = 1
    MEDIUM = 2
    HIGH = 3
    FOCUSED = 4

@dataclass
class GazeTarget:
    """Información de un objetivo de mirada."""
    id: str
    type: GazeTarget
    position: Tuple[float, float]  # Coordenadas normalizadas (-1 a 1)
    confidence: float
    size: float
    last_seen: float
    velocity: Tuple[float, float] = (0.0, 0.0)
    predicted_position: Optional[Tuple[float, float]] = None
    is_looking_at_robot: bool = False
    attention_level: AttentionLevel = AttentionLevel.NONE

@dataclass
class EyeContact:
    """Información de contacto visual."""
    has_contact: bool
    duration: float
    intensity: float
    last_contact: float
    total_contact_time: float = 0.0
    contact_frequency: float = 0.0

@dataclass
class GazeState:
    """Estado actual del sistema de mirada."""
    current_target: Optional[GazeTarget] = None
    eye_contact: EyeContact = None
    head_position: Tuple[float, float] = (0.0, 0.0)
    is_tracking: bool = False
    behavior: GazeBehavior = GazeBehavior.NATURAL
    attention_score: float = 0.0

class FaceDetector:
    """Detector de caras usando OpenCV."""
    
    def __init__(self):
        self.face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')
        self.eye_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_eye.xml')
        self.smile_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_smile.xml')
        
        # Configuración de detección
        self.detection_config = {
            'scale_factor': 1.1,
            'min_neighbors': 5,
            'min_size': (30, 30),
            'max_size': (300, 300)
        }
        
        # Filtros temporales
        self.face_history = []
        self.history_size = 10
        
    def detect_faces(self, frame: np.ndarray) -> List[Dict]:
        """Detecta caras en el frame."""
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        
        # Detectar caras
        faces = self.face_cascade.detectMultiScale(
            gray,
            scaleFactor=self.detection_config['scale_factor'],
            minNeighbors=self.detection_config['min_neighbors'],
            minSize=self.detection_config['min_size'],
            maxSize=self.detection_config['max_size']
        )
        
        face_data = []
        
        for (x, y, w, h) in faces:
            # Detectar ojos en la región de la cara
            face_roi_gray = gray[y:y+h, x:x+w]
            face_roi_color = frame[y:y+h, x:x+w]
            
            eyes = self.eye_cascade.detectMultiScale(face_roi_gray)
            
            # Detectar sonrisa
            smiles = self.smile_cascade.detectMultiScale(
                face_roi_gray,
                scaleFactor=1.8,
                minNeighbors=20
            )
            
            # Calcular centro de la cara
            center_x = x + w // 2
            center_y = y + h // 2
            
            # Normalizar coordenadas (-1 a 1)
            frame_height, frame_width = frame.shape[:2]
            norm_x = (center_x / frame_width) * 2 - 1
            norm_y = (center_y / frame_height) * 2 - 1
            
            # Calcular confianza basada en tamaño y número de ojos
            confidence = min(1.0, (w * h) / (100 * 100))
            if len(eyes) >= 2:
                confidence += 0.3
            if len(smiles) > 0:
                confidence += 0.1
            
            face_info = {
                'bbox': (x, y, w, h),
                'center': (center_x, center_y),
                'normalized_pos': (norm_x, norm_y),
                'confidence': min(1.0, confidence),
                'eyes': eyes,
                'smiles': smiles,
                'size': w * h,
                'is_frontal': len(eyes) >= 2
            }
            
            face_data.append(face_info)
        
        # Filtrar mediante historial
        filtered_faces = self._filter_faces_temporal(face_data)
        
        return filtered_faces
    
    def _filter_faces_temporal(self, faces: List[Dict]) -> List[Dict]:
        """Aplica filtros temporales para estabilizar detección."""
        if not faces:
            return faces
        
        # Agregar al historial
        self.face_history.append(faces)
        if len(self.face_history) > self.history_size:
            self.face_history.pop(0)
        
        # Validar consistencia temporal
        if len(self.face_history) < 3:
            return faces
        
        validated_faces = []
        
        for face in faces:
            # Buscar caras similares en frames anteriores
            consistency_score = 0
            for prev_faces in self.face_history[-3:]:
                for prev_face in prev_faces:
                    # Calcular distancia entre posiciones
                    curr_pos = face['normalized_pos']
                    prev_pos = prev_face['normalized_pos']
                    distance = math.sqrt((curr_pos[0] - prev_pos[0])**2 + 
                                       (curr_pos[1] - prev_pos[1])**2)
                    
                    if distance < 0.2:  # Umbral de similitud
                        consistency_score += 1
            
            # Solo mantener caras con consistencia temporal
            if consistency_score >= 2:
                validated_faces.append(face)
        
        return validated_faces
    
    def estimate_gaze_direction(self, face_data: Dict) -> Tuple[float, float]:
        """Estima dirección de la mirada basada en ojos."""
        if not face_data['eyes'] or len(face_data['eyes']) < 2:
            return (0.0, 0.0)
        
        # Análisis simplificado de dirección de mirada
        # En implementación real usaríamos análisis más sofisticado
        eyes = face_data['eyes']
        
        # Calcular posición promedio de ojos
        eye_centers = []
        for (ex, ey, ew, eh) in eyes:
            eye_centers.append((ex + ew//2, ey + eh//2))
        
        if len(eye_centers) >= 2:
            # Calcular orientación facial
            eye1, eye2 = eye_centers[:2]
            angle = math.atan2(eye2[1] - eye1[1], eye2[0] - eye1[0])
            
            # Simular dirección de mirada
            gaze_x = math.cos(angle) * 0.3
            gaze_y = math.sin(angle) * 0.3
            
            return (gaze_x, gaze_y)
        
        return (0.0, 0.0)

class MovementPredictor:
    """Predictor de movimientos de objetivos."""
    
    def __init__(self, history_size: int = 10):
        self.history_size = history_size
        self.position_history: Dict[str, List[Tuple[float, float, float]]] = {}
    
    def update_position(self, target_id: str, position: Tuple[float, float]):
        """Actualiza la posición de un objetivo."""
        current_time = time.time()
        
        if target_id not in self.position_history:
            self.position_history[target_id] = []
        
        history = self.position_history[target_id]
        history.append((position[0], position[1], current_time))
        
        # Mantener tamaño del historial
        if len(history) > self.history_size:
            history.pop(0)
    
    def predict_position(self, target_id: str, prediction_time: float = 0.5) -> Optional[Tuple[float, float]]:
        """Predice la posición futura de un objetivo."""
        if target_id not in self.position_history:
            return None
        
        history = self.position_history[target_id]
        if len(history) < 3:
            return None
        
        # Calcular velocidad promedio
        velocities = []
        for i in range(1, len(history)):
            prev_x, prev_y, prev_t = history[i-1]
            curr_x, curr_y, curr_t = history[i]
            
            dt = curr_t - prev_t
            if dt > 0:
                vx = (curr_x - prev_x) / dt
                vy = (curr_y - prev_y) / dt
                velocities.append((vx, vy))
        
        if not velocities:
            return None
        
        # Velocidad promedio
        avg_vx = sum(v[0] for v in velocities) / len(velocities)
        avg_vy = sum(v[1] for v in velocities) / len(velocities)
        
        # Posición actual
        last_x, last_y, _ = history[-1]
        
        # Predicción
        predicted_x = last_x + avg_vx * prediction_time
        predicted_y = last_y + avg_vy * prediction_time
        
        return (predicted_x, predicted_y)
    
    def get_velocity(self, target_id: str) -> Tuple[float, float]:
        """Obtiene la velocidad actual de un objetivo."""
        if target_id not in self.position_history:
            return (0.0, 0.0)
        
        history = self.position_history[target_id]
        if len(history) < 2:
            return (0.0, 0.0)
        
        # Velocidad entre últimas dos posiciones
        prev_x, prev_y, prev_t = history[-2]
        curr_x, curr_y, curr_t = history[-1]
        
        dt = curr_t - prev_t
        if dt <= 0:
            return (0.0, 0.0)
        
        vx = (curr_x - prev_x) / dt
        vy = (curr_y - prev_y) / dt
        
        return (vx, vy)

class SeguirMiradaController:
    """
    Controlador principal de seguimiento de mirada del robot Prudencio.
    
    Gestiona el seguimiento visual, contacto visual y comportamientos de mirada
    naturales para crear interacciones más humanas y realistas.
    """
    
    def __init__(self):
        # Componentes principales
        self.face_detector = FaceDetector()
        self.movement_predictor = MovementPredictor()
        
        # Estado del sistema
        self.gaze_state = GazeState()
        self.gaze_state.eye_contact = EyeContact(
            has_contact=False,
            duration=0.0,
            intensity=0.0,
            last_contact=0.0
        )
        
        # Objetivos detectados
        self.detected_targets: Dict[str, GazeTarget] = {}
        self.primary_target_id: Optional[str] = None
        
        # Configuración del sistema
        self.config = {
            'camera_index': 0,
            'frame_width': 640,
            'frame_height': 480,
            'fps': 30,
            'detection_interval': 0.1,  # Detectar cada 100ms
            'tracking_smoothing': 0.3,   # Factor de suavizado
            'prediction_time': 0.5,      # Tiempo de predicción
            'attention_timeout': 3.0,    # Timeout de atención
            'eye_contact_threshold': 0.7, # Umbral para contacto visual
            'movement_threshold': 0.1     # Umbral de movimiento
        }
        
        # Estado de la cámara
        self.camera = None
        self.is_camera_active = False
        
        # Tareas asíncronas
        self.detection_task = None
        self.tracking_task = None
        self.behavior_task = None
        
        # Controlador de cabeza (referencia externa)
        self.head_controller = None
        
        # Callbacks
        self.gaze_callbacks: List[Callable] = []
        self.attention_callbacks: List[Callable] = []
        
        # Métricas
        self.metrics = {
            'faces_detected': 0,
            'tracking_time': 0.0,
            'eye_contact_time': 0.0,
            'attention_score': 0.0
        }
        
        # Estado de inicialización
        self.is_initialized = False
        
    async def initialize(self, head_controller=None):
        """Inicializa el sistema de seguimiento de mirada."""
        try:
            logger.info("Inicializando sistema de seguimiento de mirada...")
            
            # Configurar controlador de cabeza
            self.head_controller = head_controller
            
            # Inicializar cámara
            if not await self._initialize_camera():
                return False
            
            # Iniciar tareas de procesamiento
            self.detection_task = asyncio.create_task(self._detection_loop())
            self.tracking_task = asyncio.create_task(self._tracking_loop())
            self.behavior_task = asyncio.create_task(self._behavior_loop())
            
            # Configurar comportamiento inicial
            await self.set_gaze_behavior(GazeBehavior.NATURAL)
            
            self.is_initialized = True
            logger.info("Sistema de seguimiento de mirada inicializado correctamente")
            return True
            
        except Exception as e:
            logger.error(f"Error inicializando seguimiento de mirada: {e}")
            return False
    
    async def _initialize_camera(self) -> bool:
        """Inicializa la cámara."""
        try:
            self.camera = cv2.VideoCapture(self.config['camera_index'])
            
            if not self.camera.isOpened():
                logger.error("No se pudo abrir la cámara")
                return False
            
            # Configurar resolución
            self.camera.set(cv2.CAP_PROP_FRAME_WIDTH, self.config['frame_width'])
            self.camera.set(cv2.CAP_PROP_FRAME_HEIGHT, self.config['frame_height'])
            self.camera.set(cv2.CAP_PROP_FPS, self.config['fps'])
            
            self.is_camera_active = True
            logger.info("Cámara inicializada correctamente")
            return True
            
        except Exception as e:
            logger.error(f"Error inicializando cámara: {e}")
            return False
    
    async def _detection_loop(self):
        """Loop principal de detección de objetivos."""
        try:
            while self.is_camera_active:
                if self.camera and self.camera.isOpened():
                    ret, frame = self.camera.read()
                    
                    if ret:
                        # Detectar caras
                        faces = self.face_detector.detect_faces(frame)
                        await self._process_detections(faces)
                        
                        # Actualizar métricas
                        self.metrics['faces_detected'] = len(faces)
                
                await asyncio.sleep(self.config['detection_interval'])
                
        except asyncio.CancelledError:
            pass
        except Exception as e:
            logger.error(f"Error en loop de detección: {e}")
    
    async def _process_detections(self, faces: List[Dict]):
        """Procesa las detecciones de caras."""
        current_time = time.time()
        detected_ids = set()
        
        for i, face_data in enumerate(faces):
            target_id = f"face_{i}"
            detected_ids.add(target_id)
            
            # Crear o actualizar objetivo
            if target_id in self.detected_targets:
                target = self.detected_targets[target_id]
                # Actualizar posición
                target.position = face_data['normalized_pos']
                target.confidence = face_data['confidence']
                target.size = face_data['size']
                target.last_seen = current_time
                
                # Calcular velocidad
                self.movement_predictor.update_position(target_id, target.position)
                target.velocity = self.movement_predictor.get_velocity(target_id)
                
                # Predecir posición futura
                target.predicted_position = self.movement_predictor.predict_position(
                    target_id, self.config['prediction_time']
                )
                
                # Detectar si está mirando al robot
                gaze_direction = self.face_detector.estimate_gaze_direction(face_data)
                target.is_looking_at_robot = self._estimate_attention(face_data, gaze_direction)
                
            else:
                # Crear nuevo objetivo
                target = GazeTarget(
                    id=target_id,
                    type=GazeTarget.FACE,
                    position=face_data['normalized_pos'],
                    confidence=face_data['confidence'],
                    size=face_data['size'],
                    last_seen=current_time
                )
                
                self.detected_targets[target_id] = target
                self.movement_predictor.update_position(target_id, target.position)
        
        # Limpiar objetivos antiguos
        self._cleanup_old_targets(current_time, detected_ids)
        
        # Seleccionar objetivo principal
        await self._select_primary_target()
    
    def _estimate_attention(self, face_data: Dict, gaze_direction: Tuple[float, float]) -> bool:
        """Estima si la persona está prestando atención al robot."""
        # Factores de atención
        factors = []
        
        # 1. Cara frontal (tiene al menos 2 ojos detectados)
        if face_data['is_frontal']:
            factors.append(0.4)
        
        # 2. Tamaño de la cara (persona cerca)
        size_factor = min(1.0, face_data['size'] / (150 * 150))
        factors.append(size_factor * 0.3)
        
        # 3. Dirección de mirada hacia la cámara
        gaze_magnitude = math.sqrt(gaze_direction[0]**2 + gaze_direction[1]**2)
        if gaze_magnitude < 0.5:  # Mirando aproximadamente hacia la cámara
            factors.append(0.3)
        
        # Calcular puntuación de atención
        attention_score = sum(factors)
        
        return attention_score > self.config['eye_contact_threshold']
    
    def _cleanup_old_targets(self, current_time: float, active_ids: set):
        """Limpia objetivos que no han sido vistos recientemente."""
        timeout = self.config['attention_timeout']
        to_remove = []
        
        for target_id, target in self.detected_targets.items():
            if (target_id not in active_ids and 
                current_time - target.last_seen > timeout):
                to_remove.append(target_id)
        
        for target_id in to_remove:
            del self.detected_targets[target_id]
            if target_id == self.primary_target_id:
                self.primary_target_id = None
    
    async def _select_primary_target(self):
        """Selecciona el objetivo principal a seguir."""
        if not self.detected_targets:
            self.primary_target_id = None
            return
        
        # Criterios de selección
        best_target_id = None
        best_score = 0.0
        
        for target_id, target in self.detected_targets.items():
            score = 0.0
            
            # Factor de confianza
            score += target.confidence * 0.3
            
            # Factor de tamaño (más cerca = mejor)
            size_factor = min(1.0, target.size / (200 * 200))
            score += size_factor * 0.3
            
            # Factor de atención (está mirando al robot)
            if target.is_looking_at_robot:
                score += 0.4
            
            # Bonus por ser el objetivo actual (continuidad)
            if target_id == self.primary_target_id:
                score += 0.2
            
            if score > best_score:
                best_score = score
                best_target_id = target_id
        
        # Cambiar objetivo principal si es necesario
        if best_target_id != self.primary_target_id:
            self.primary_target_id = best_target_id
            logger.debug(f"Nuevo objetivo principal: {best_target_id}")
    
    async def _tracking_loop(self):
        """Loop principal de seguimiento."""
        try:
            while self.is_initialized:
                if (self.primary_target_id and 
                    self.primary_target_id in self.detected_targets):
                    
                    target = self.detected_targets[self.primary_target_id]
                    await self._track_target(target)
                    
                    # Actualizar estado de contacto visual
                    await self._update_eye_contact(target)
                
                await asyncio.sleep(1.0 / 30.0)  # 30 FPS de seguimiento
                
        except asyncio.CancelledError:
            pass
        except Exception as e:
            logger.error(f"Error en loop de seguimiento: {e}")
    
    async def _track_target(self, target: GazeTarget):
        """Realiza el seguimiento de un objetivo específico."""
        if not self.head_controller:
            return
        
        # Determinar posición objetivo
        track_position = target.position
        
        # Usar posición predicha si está disponible y el objetivo se mueve rápido
        if (target.predicted_position and 
            math.sqrt(target.velocity[0]**2 + target.velocity[1]**2) > self.config['movement_threshold']):
            track_position = target.predicted_position
        
        # Aplicar suavizado
        current_head_pos = self.gaze_state.head_position
        smoothing = self.config['tracking_smoothing']
        
        smooth_x = current_head_pos[0] + (track_position[0] - current_head_pos[0]) * smoothing
        smooth_y = current_head_pos[1] + (track_position[1] - current_head_pos[1]) * smoothing
        
        # Convertir a ángulos de cabeza
        head_pan = smooth_x * 45   # -45 a +45 grados
        head_tilt = smooth_y * 30  # -30 a +30 grados
        
        # Enviar comando al controlador de cabeza
        try:
            from robot.movimiento_cabeza import HeadPosition
            head_position = HeadPosition(head_pan, head_tilt)
            await self.head_controller.move_to_position(head_position, 0.3, True)
            
            # Actualizar estado
            self.gaze_state.head_position = (smooth_x, smooth_y)
            self.gaze_state.current_target = target
            self.gaze_state.is_tracking = True
            
        except Exception as e:
            logger.error(f"Error moviendo cabeza: {e}")
    
    async def _update_eye_contact(self, target: GazeTarget):
        """Actualiza el estado de contacto visual."""
        current_time = time.time()
        
        if target.is_looking_at_robot:
            if not self.gaze_state.eye_contact.has_contact:
                # Inicio de contacto visual
                self.gaze_state.eye_contact.has_contact = True
                self.gaze_state.eye_contact.last_contact = current_time
                logger.debug("Contacto visual iniciado")
            
            # Actualizar duración
            self.gaze_state.eye_contact.duration = current_time - self.gaze_state.eye_contact.last_contact
            self.gaze_state.eye_contact.intensity = target.confidence
            
        else:
            if self.gaze_state.eye_contact.has_contact:
                # Fin de contacto visual
                self.gaze_state.eye_contact.total_contact_time += self.gaze_state.eye_contact.duration
                self.gaze_state.eye_contact.has_contact = False
                logger.debug(f"Contacto visual finalizado (duración: {self.gaze_state.eye_contact.duration:.1f}s)")
        
        # Notificar callbacks de atención
        await self._notify_attention_callbacks()
    
    async def _behavior_loop(self):
        """Loop de comportamientos de mirada."""
        try:
            while self.is_initialized:
                behavior = self.gaze_state.behavior
                
                if behavior == GazeBehavior.NATURAL:
                    await self._natural_gaze_behavior()
                elif behavior == GazeBehavior.SCANNING:
                    await self._scanning_gaze_behavior()
                elif behavior == GazeBehavior.SHY:
                    await self._shy_gaze_behavior()
                elif behavior == GazeBehavior.CURIOUS:
                    await self._curious_gaze_behavior()
                elif behavior == GazeBehavior.SLEEPY:
                    await self._sleepy_gaze_behavior()
                elif behavior == GazeBehavior.EXCITED:
                    await self._excited_gaze_behavior()
                
                await asyncio.sleep(0.5)  # Evaluar comportamiento cada 500ms
                
        except asyncio.CancelledError:
            pass
        except Exception as e:
            logger.error(f"Error en loop de comportamiento: {e}")
    
    async def _natural_gaze_behavior(self):
        """Comportamiento de mirada natural."""
        # Parpadeos ocasionales y micro-movimientos
        if random.random() < 0.1:  # 10% de probabilidad
            # Simular parpadeo con micro-movimiento
            if self.head_controller:
                await self._micro_head_movement()
    
    async def _scanning_gaze_behavior(self):
        """Comportamiento de escaneo activo."""
        if not self.primary_target_id:
            # Sin objetivo, escanear entorno
            scan_positions = [
                (-0.7, 0.0),
                (-0.3, 0.2),
                (0.0, 0.1),
                (0.3, 0.2),
                (0.7, 0.0),
                (0.0, -0.1)
            ]
            
            for pos in scan_positions:
                if self.gaze_state.behavior != GazeBehavior.SCANNING:
                    break
                
                if self.head_controller:
                    from robot.movimiento_cabeza import HeadPosition
                    head_pos = HeadPosition(pos[0] * 45, pos[1] * 30)
                    await self.head_controller.move_to_position(head_pos, 1.0, True)
                
                await asyncio.sleep(1.5)
    
    async def _shy_gaze_behavior(self):
        """Comportamiento de mirada tímida."""
        # Evitar contacto visual directo
        if (self.primary_target_id and 
            self.gaze_state.eye_contact.has_contact and
            self.gaze_state.eye_contact.duration > 2.0):
            
            # Mirar ligeramente hacia otro lado
            if self.head_controller:
                offset_x = random.uniform(-0.3, 0.3)
                offset_y = random.uniform(-0.2, 0.1)
                
                from robot.movimiento_cabeza import HeadPosition
                head_pos = HeadPosition(offset_x * 45, offset_y * 30)
                await self.head_controller.move_to_position(head_pos, 1.5, True)
                
                await asyncio.sleep(random.uniform(1.0, 3.0))
    
    async def _curious_gaze_behavior(self):
        """Comportamiento de mirada curiosa."""
        # Movimientos exploratorios ocasionales
        if random.random() < 0.2:
            if self.head_controller:
                # Inclinar cabeza curiosamente
                tilt_angle = random.choice([-15, 15])
                from robot.movimiento_cabeza import HeadPosition
                head_pos = HeadPosition(0, tilt_angle)
                await self.head_controller.move_to_position(head_pos, 0.8, True)
                
                await asyncio.sleep(2.0)
                
                # Volver a posición normal
                head_pos = HeadPosition(0, 0)
                await self.head_controller.move_to_position(head_pos, 0.8, True)
    
    async def _sleepy_gaze_behavior(self):
        """Comportamiento de mirada soñolienta."""
        # Movimientos lentos y ocasionales "cabeceos"
        if random.random() < 0.1:
            if self.head_controller:
                # Cabeceo somnoliento
                from robot.movimiento_cabeza import HeadPosition
                head_pos = HeadPosition(0, -10)
                await self.head_controller.move_to_position(head_pos, 2.0, True)
                
                await asyncio.sleep(1.0)
                
                head_pos = HeadPosition(0, 0)
                await self.head_controller.move_to_position(head_pos, 1.5, True)
    
    async def _excited_gaze_behavior(self):
        """Comportamiento de mirada emocionada."""
        # Movimientos más rápidos y expressivos
        if random.random() < 0.3:
            if self.head_controller:
                # Movimientos rápidos de búsqueda
                positions = [
                    (10, 5),
                    (-10, 5),
                    (0, 10),
                    (0, 0)
                ]
                
                for pan, tilt in positions:
                    from robot.movimiento_cabeza import HeadPosition
                    head_pos = HeadPosition(pan, tilt)
                    await self.head_controller.move_to_position(head_pos, 0.4, True)
                    await asyncio.sleep(0.3)
    
    async def _micro_head_movement(self):
        """Realiza un micro-movimiento de cabeza."""
        if not self.head_controller:
            return
        
        # Pequeño movimiento aleatorio
        micro_pan = random.uniform(-3, 3)
        micro_tilt = random.uniform(-2, 2)
        
        try:
            from robot.movimiento_cabeza import HeadPosition
            current_pos = self.gaze_state.head_position
            
            micro_pos = HeadPosition(
                current_pos[0] * 45 + micro_pan,
                current_pos[1] * 30 + micro_tilt
            )
            
            await self.head_controller.move_to_position(micro_pos, 0.3, True)
            await asyncio.sleep(0.2)
            
            # Volver a posición original
            original_pos = HeadPosition(
                current_pos[0] * 45,
                current_pos[1] * 30
            )
            await self.head_controller.move_to_position(original_pos, 0.3, True)
            
        except Exception as e:
            logger.error(f"Error en micro-movimiento: {e}")
    
    async def set_gaze_behavior(self, behavior: GazeBehavior):
        """Establece el comportamiento de mirada."""
        self.gaze_state.behavior = behavior
        logger.info(f"Comportamiento de mirada cambiado a: {behavior.value}")
        
        # Notificar cambio
        await self._notify_gaze_callbacks('behavior_changed', behavior)
    
    async def look_at_position(self, position: Tuple[float, float], duration: float = 2.0):
        """Mira hacia una posición específica."""
        if not self.head_controller:
            return False
        
        try:
            from robot.movimiento_cabeza import HeadPosition
            head_pos = HeadPosition(position[0] * 45, position[1] * 30)
            await self.head_controller.move_to_position(head_pos, duration, True)
            
            # Actualizar estado
            self.gaze_state.head_position = position
            
            return True
            
        except Exception as e:
            logger.error(f"Error mirando a posición: {e}")
            return False
    
    async def start_manual_tracking(self, position: Tuple[float, float]):
        """Inicia seguimiento manual de una posición."""
        # Crear objetivo manual
        manual_target = GazeTarget(
            id="manual_target",
            type=GazeTarget.MANUAL,
            position=position,
            confidence=1.0,
            size=1.0,
            last_seen=time.time()
        )
        
        self.detected_targets["manual_target"] = manual_target
        self.primary_target_id = "manual_target"
        
        logger.info(f"Seguimiento manual iniciado en: {position}")
    
    async def stop_manual_tracking(self):
        """Detiene el seguimiento manual."""
        if "manual_target" in self.detected_targets:
            del self.detected_targets["manual_target"]
        
        if self.primary_target_id == "manual_target":
            self.primary_target_id = None
        
        logger.info("Seguimiento manual detenido")
    
    def get_gaze_state(self) -> GazeState:
        """Retorna el estado actual de la mirada."""
        return self.gaze_state
    
    def get_attention_metrics(self) -> Dict[str, Any]:
        """Retorna métricas de atención."""
        return {
            'eye_contact_active': self.gaze_state.eye_contact.has_contact,
            'eye_contact_duration': self.gaze_state.eye_contact.duration,
            'total_contact_time': self.gaze_state.eye_contact.total_contact_time,
            'targets_detected': len(self.detected_targets),
            'primary_target': self.primary_target_id,
            'attention_score': self.gaze_state.attention_score,
            'behavior': self.gaze_state.behavior.value
        }
    
    async def _notify_gaze_callbacks(self, event_type: str, data: Any):
        """Notifica eventos de mirada a los callbacks."""
        for callback in self.gaze_callbacks:
            try:
                await callback(event_type, data)
            except Exception as e:
                logger.error(f"Error en callback de mirada: {e}")
    
    async def _notify_attention_callbacks(self):
        """Notifica cambios de atención a los callbacks."""
        attention_data = {
            'has_contact': self.gaze_state.eye_contact.has_contact,
            'duration': self.gaze_state.eye_contact.duration,
            'intensity': self.gaze_state.eye_contact.intensity,
            'target_count': len(self.detected_targets)
        }
        
        for callback in self.attention_callbacks:
            try:
                await callback(attention_data)
            except Exception as e:
                logger.error(f"Error en callback de atención: {e}")
    
    def add_gaze_callback(self, callback: Callable):
        """Añade un callback para eventos de mirada."""
        self.gaze_callbacks.append(callback)
    
    def add_attention_callback(self, callback: Callable):
        """Añade un callback para eventos de atención."""
        self.attention_callbacks.append(callback)
    
    async def emergency_stop(self):
        """Parada de emergencia del sistema de mirada."""
        logger.warning("PARADA DE EMERGENCIA - Seguimiento de mirada")
        
        # Detener tareas
        if self.detection_task:
            self.detection_task.cancel()
        if self.tracking_task:
            self.tracking_task.cancel()
        if self.behavior_task:
            self.behavior_task.cancel()
        
        # Detener seguimiento
        await self.stop_manual_tracking()
        self.primary_target_id = None
        self.detected_targets.clear()
        
        # Centrar cabeza
        if self.head_controller:
            from robot.movimiento_cabeza import HeadPosition
            center_pos = HeadPosition(0, 0)
            await self.head_controller.move_to_position(center_pos, 1.0, True)
    
    async def shutdown(self):
        """Apaga el sistema de seguimiento de mirada."""
        logger.info("Apagando sistema de seguimiento de mirada...")
        
        # Detener tareas
        if self.detection_task:
            self.detection_task.cancel()
        if self.tracking_task:
            self.tracking_task.cancel()
        if self.behavior_task:
            self.behavior_task.cancel()
        
        # Cerrar cámara
        if self.camera:
            self.camera.release()
            self.is_camera_active = False
        
        # Limpiar estado
        self.detected_targets.clear()
        self.primary_target_id = None
        
        self.is_initialized = False
        logger.info("Sistema de seguimiento de mirada apagado")

# Función de utilidad
def create_seguir_mirada_controller():
    """Crea una nueva instancia del controlador de seguimiento de mirada."""
    return SeguirMiradaController()

# Ejemplo de uso
if __name__ == "__main__":
    async def demo():
        """Demostración del sistema de seguimiento de mirada."""
        mirada = SeguirMiradaController()
        
        if await mirada.initialize():
            print("Sistema de seguimiento de mirada inicializado")
            
            # Cambiar comportamientos
            behaviors = [
                GazeBehavior.NATURAL,
                GazeBehavior.CURIOUS,
                GazeBehavior.SCANNING,
                GazeBehavior.ATTENTIVE
            ]
            
            for behavior in behaviors:
                print(f"Cambiando a comportamiento: {behavior.value}")
                await mirada.set_gaze_behavior(behavior)
                await asyncio.sleep(5)
            
            # Demo de seguimiento manual
            print("Iniciando seguimiento manual...")
            await mirada.start_manual_tracking((0.5, 0.2))
            await asyncio.sleep(3)
            
            await mirada.look_at_position((-0.5, -0.2))
            await asyncio.sleep(2)
            
            await mirada.stop_manual_tracking()
            
            # Mostrar métricas
            metrics = mirada.get_attention_metrics()
            print(f"Métricas finales: {metrics}")
            
            await mirada.shutdown()
        else:
            print("Error inicializando sistema de seguimiento de mirada")
    
    # Ejecutar demo
    asyncio.run(demo())