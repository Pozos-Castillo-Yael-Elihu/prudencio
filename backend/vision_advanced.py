"""
PRUDENCIO ROBOT - MÓDULO DE VISIÓN AVANZADA CON MEDIAPIPE
=========================================================

Integración completa de MediaPipe para capacidades avanzadas de visión artificial
incluyendo detección facial, tracking de manos, reconocimiento de gestos,
estimación de pose, y segmentación de imagen.

FUNCIONALIDADES INTEGRADAS:
---------------------------
- **Face Detection & Landmarks**: Detección facial con 468 puntos de referencia
- **Hand Tracking**: Seguimiento de manos con 21 puntos clave por mano
- **Pose Estimation**: Estimación de pose corporal con 33 puntos clave
- **Gesture Recognition**: Reconocimiento de gestos para control del robot
- **Holistic Analysis**: Análisis completo cara + manos + pose
- **Image Segmentation**: Separación de primer plano y fondo
- **Object Detection**: Detección de objetos mejorada

INSPIRADO EN: MediaPipe Solutions de Google
AUTOR: YoyobubuXD (Yael Elihu Pozos Castillo)
VERSIÓN: 3.0 - Agosto 2025
"""

import cv2
import numpy as np
import mediapipe as mp
import logging
import asyncio
from typing import Dict, List, Optional, Tuple, Union, Any
from dataclasses import dataclass
from enum import Enum
import json
import time

# Configurar MediaPipe
mp_drawing = mp.solutions.drawing_utils
mp_drawing_styles = mp.solutions.drawing_styles
mp_face_detection = mp.solutions.face_detection
mp_face_mesh = mp.solutions.face_mesh
mp_hands = mp.solutions.hands
mp_pose = mp.solutions.pose
mp_holistic = mp.solutions.holistic
mp_selfie_segmentation = mp.solutions.selfie_segmentation
mp_objectron = mp.solutions.objectron

logger = logging.getLogger(__name__)

class GestureCommand(Enum):
    """Comandos de gestos reconocidos para control del robot"""
    STOP = "stop"
    FORWARD = "forward"
    BACKWARD = "backward"
    LEFT = "left"
    RIGHT = "right"
    FOLLOW_ME = "follow_me"
    TAKE_PHOTO = "take_photo"
    WAVE_HELLO = "wave_hello"
    THUMBS_UP = "thumbs_up"
    PEACE_SIGN = "peace_sign"
    UNKNOWN = "unknown"

@dataclass
class FaceAnalysisResult:
    """Resultado del análisis facial completo"""
    detected: bool
    bbox: Optional[Tuple[int, int, int, int]]  # (x, y, w, h)
    landmarks: Optional[List[Tuple[float, float]]]
    confidence: float
    mesh_points: Optional[List[Tuple[float, float]]]
    emotion_scores: Optional[Dict[str, float]]

@dataclass
class HandAnalysisResult:
    """Resultado del análisis de manos"""
    detected: bool
    handedness: Optional[str]  # "Left" or "Right"
    landmarks: Optional[List[Tuple[float, float]]]
    gesture: GestureCommand
    confidence: float
    bounding_box: Optional[Tuple[int, int, int, int]]

@dataclass
class PoseAnalysisResult:
    """Resultado del análisis de pose corporal"""
    detected: bool
    landmarks: Optional[List[Tuple[float, float]]]
    visibility: Optional[List[float]]
    world_landmarks: Optional[List[Tuple[float, float, float]]]
    pose_classification: Optional[str]

@dataclass
class HolisticAnalysisResult:
    """Resultado del análisis holístico completo"""
    face: FaceAnalysisResult
    left_hand: HandAnalysisResult
    right_hand: HandAnalysisResult
    pose: PoseAnalysisResult
    primary_gesture: GestureCommand
    scene_description: str

class AdvancedVisionProcessor:
    """
    Procesador de visión avanzada usando MediaPipe
    Integra múltiples modelos para análisis completo de la escena
    """
    
    def __init__(self, 
                 enable_face_detection: bool = True,
                 enable_hand_tracking: bool = True,
                 enable_pose_estimation: bool = True,
                 enable_segmentation: bool = True,
                 enable_object_detection: bool = True):
        """
        Inicializa el procesador de visión avanzada
        
        Args:
            enable_face_detection: Activar detección facial
            enable_hand_tracking: Activar seguimiento de manos
            enable_pose_estimation: Activar estimación de pose
            enable_segmentation: Activar segmentación de imagen
            enable_object_detection: Activar detección de objetos
        """
        self.enable_face_detection = enable_face_detection
        self.enable_hand_tracking = enable_hand_tracking
        self.enable_pose_estimation = enable_pose_estimation
        self.enable_segmentation = enable_segmentation
        self.enable_object_detection = enable_object_detection
        
        # Inicializar modelos MediaPipe
        self._init_models()
        
        # Estadísticas de rendimiento
        self.stats = {
            'frames_processed': 0,
            'avg_processing_time': 0.0,
            'gestures_recognized': 0,
            'faces_detected': 0,
            'hands_detected': 0
        }
        
        # Cache para optimización
        self.gesture_cache = {}
        self.last_gesture_time = 0
        
        logger.info("AdvancedVisionProcessor inicializado correctamente")

    def _init_models(self):
        """Inicializa todos los modelos MediaPipe"""
        try:
            if self.enable_face_detection:
                self.face_detection = mp_face_detection.FaceDetection(
                    model_selection=1,  # 0: short-range, 1: full-range
                    min_detection_confidence=0.5
                )
                self.face_mesh = mp_face_mesh.FaceMesh(
                    static_image_mode=False,
                    max_num_faces=2,
                    refine_landmarks=True,
                    min_detection_confidence=0.5,
                    min_tracking_confidence=0.5
                )
                
            if self.enable_hand_tracking:
                self.hands = mp_hands.Hands(
                    static_image_mode=False,
                    max_num_hands=2,
                    min_detection_confidence=0.7,
                    min_tracking_confidence=0.5
                )
                
            if self.enable_pose_estimation:
                self.pose = mp_pose.Pose(
                    static_image_mode=False,
                    model_complexity=1,
                    smooth_landmarks=True,
                    enable_segmentation=False,
                    min_detection_confidence=0.5,
                    min_tracking_confidence=0.5
                )
                
            # Modelo holístico para análisis completo
            self.holistic = mp_holistic.Holistic(
                static_image_mode=False,
                model_complexity=1,
                smooth_landmarks=True,
                enable_segmentation=True,
                smooth_segmentation=True,
                refine_face_landmarks=True,
                min_detection_confidence=0.5,
                min_tracking_confidence=0.5
            )
            
            if self.enable_segmentation:
                self.selfie_segmentation = mp_selfie_segmentation.SelfieSegmentation(
                    model_selection=1  # 0: general, 1: landscape
                )
                
            if self.enable_object_detection:
                # MediaPipe Objectron para detección de objetos 3D
                self.objectron_cup = mp_objectron.Objectron(
                    static_image_mode=False,
                    max_num_objects=3,
                    min_detection_confidence=0.5,
                    min_tracking_confidence=0.5,
                    model_name='Cup'
                )
                
            logger.info("Todos los modelos MediaPipe inicializados")
            
        except Exception as e:
            logger.error(f"Error inicializando modelos MediaPipe: {e}")
            raise

    async def process_frame_complete(self, frame: np.ndarray) -> HolisticAnalysisResult:
        """
        Procesa un frame completo con análisis holístico
        
        Args:
            frame: Frame de video en formato BGR
            
        Returns:
            HolisticAnalysisResult: Análisis completo del frame
        """
        start_time = time.time()
        
        if frame is None:
            logger.warning("Frame vacío recibido")
            return self._empty_holistic_result()
        
        try:
            # Convertir BGR a RGB para MediaPipe
            rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            rgb_frame.flags.writeable = False
            
            # Procesamiento holístico
            holistic_results = self.holistic.process(rgb_frame)
            
            # Habilitar escritura para dibujo
            rgb_frame.flags.writeable = True
            
            # Análisis facial
            face_result = await self._analyze_face(holistic_results.face_landmarks, frame)
            
            # Análisis de manos
            left_hand_result = await self._analyze_hand(
                holistic_results.left_hand_landmarks, "Left", frame
            )
            right_hand_result = await self._analyze_hand(
                holistic_results.right_hand_landmarks, "Right", frame
            )
            
            # Análisis de pose
            pose_result = await self._analyze_pose(holistic_results.pose_landmarks, frame)
            
            # Determinar gesto principal
            primary_gesture = self._determine_primary_gesture(
                left_hand_result, right_hand_result, pose_result
            )
            
            # Generar descripción de la escena
            scene_description = self._generate_scene_description(
                face_result, left_hand_result, right_hand_result, pose_result
            )
            
            # Actualizar estadísticas
            processing_time = time.time() - start_time
            self._update_stats(processing_time)
            
            return HolisticAnalysisResult(
                face=face_result,
                left_hand=left_hand_result,
                right_hand=right_hand_result,
                pose=pose_result,
                primary_gesture=primary_gesture,
                scene_description=scene_description
            )
            
        except Exception as e:
            logger.error(f"Error procesando frame: {e}")
            return self._empty_holistic_result()

    async def _analyze_face(self, face_landmarks, frame: np.ndarray) -> FaceAnalysisResult:
        """Analiza características faciales usando MediaPipe Face Mesh"""
        if face_landmarks is None:
            return FaceAnalysisResult(
                detected=False, bbox=None, landmarks=None, 
                confidence=0.0, mesh_points=None, emotion_scores=None
            )
        
        try:
            h, w = frame.shape[:2]
            
            # Extraer puntos de referencia
            landmarks = []
            mesh_points = []
            
            for landmark in face_landmarks.landmark:
                x = int(landmark.x * w)
                y = int(landmark.y * h)
                landmarks.append((landmark.x, landmark.y))
                mesh_points.append((x, y))
            
            # Calcular bounding box de la cara
            if landmarks:
                x_coords = [p[0] * w for p in landmarks]
                y_coords = [p[1] * h for p in landmarks]
                
                bbox = (
                    int(min(x_coords)),
                    int(min(y_coords)),
                    int(max(x_coords) - min(x_coords)),
                    int(max(y_coords) - min(y_coords))
                )
            else:
                bbox = None
            
            # Análisis básico de emociones basado en puntos faciales
            emotion_scores = self._basic_emotion_analysis(landmarks) if landmarks else None
            
            self.stats['faces_detected'] += 1
            
            return FaceAnalysisResult(
                detected=True,
                bbox=bbox,
                landmarks=landmarks,
                confidence=0.85,  # MediaPipe no proporciona score directo
                mesh_points=mesh_points,
                emotion_scores=emotion_scores
            )
            
        except Exception as e:
            logger.error(f"Error en análisis facial: {e}")
            return FaceAnalysisResult(
                detected=False, bbox=None, landmarks=None,
                confidence=0.0, mesh_points=None, emotion_scores=None
            )

    async def _analyze_hand(self, hand_landmarks, handedness: str, frame: np.ndarray) -> HandAnalysisResult:
        """Analiza mano y reconoce gestos"""
        if hand_landmarks is None:
            return HandAnalysisResult(
                detected=False, handedness=None, landmarks=None,
                gesture=GestureCommand.UNKNOWN, confidence=0.0, bounding_box=None
            )
        
        try:
            h, w = frame.shape[:2]
            
            # Extraer puntos de referencia de la mano
            landmarks = []
            hand_points = []
            
            for landmark in hand_landmarks.landmark:
                x = int(landmark.x * w)
                y = int(landmark.y * h)
                landmarks.append((landmark.x, landmark.y))
                hand_points.append((x, y))
            
            # Calcular bounding box
            if hand_points:
                x_coords = [p[0] for p in hand_points]
                y_coords = [p[1] for p in hand_points]
                
                bbox = (
                    min(x_coords), min(y_coords),
                    max(x_coords) - min(x_coords),
                    max(y_coords) - min(y_coords)
                )
            else:
                bbox = None
            
            # Reconocimiento de gestos
            gesture = self._recognize_hand_gesture(landmarks)
            confidence = 0.8 if gesture != GestureCommand.UNKNOWN else 0.2
            
            self.stats['hands_detected'] += 1
            if gesture != GestureCommand.UNKNOWN:
                self.stats['gestures_recognized'] += 1
            
            return HandAnalysisResult(
                detected=True,
                handedness=handedness,
                landmarks=landmarks,
                gesture=gesture,
                confidence=confidence,
                bounding_box=bbox
            )
            
        except Exception as e:
            logger.error(f"Error en análisis de mano: {e}")
            return HandAnalysisResult(
                detected=False, handedness=None, landmarks=None,
                gesture=GestureCommand.UNKNOWN, confidence=0.0, bounding_box=None
            )

    async def _analyze_pose(self, pose_landmarks, frame: np.ndarray) -> PoseAnalysisResult:
        """Analiza pose corporal completa"""
        if pose_landmarks is None:
            return PoseAnalysisResult(
                detected=False, landmarks=None, visibility=None,
                world_landmarks=None, pose_classification=None
            )
        
        try:
            # Extraer puntos de referencia de pose
            landmarks = []
            visibility = []
            
            for landmark in pose_landmarks.landmark:
                landmarks.append((landmark.x, landmark.y))
                visibility.append(landmark.visibility)
            
            # Clasificación básica de pose
            pose_classification = self._classify_pose(landmarks, visibility)
            
            return PoseAnalysisResult(
                detected=True,
                landmarks=landmarks,
                visibility=visibility,
                world_landmarks=None,  # Podríamos agregar coordenadas 3D
                pose_classification=pose_classification
            )
            
        except Exception as e:
            logger.error(f"Error en análisis de pose: {e}")
            return PoseAnalysisResult(
                detected=False, landmarks=None, visibility=None,
                world_landmarks=None, pose_classification=None
            )

    def _recognize_hand_gesture(self, landmarks: List[Tuple[float, float]]) -> GestureCommand:
        """
        Reconoce gestos de mano basados en posiciones de puntos clave
        Implementación simplificada - se puede expandir con ML más avanzado
        """
        if not landmarks or len(landmarks) < 21:
            return GestureCommand.UNKNOWN
        
        try:
            # Puntos clave de la mano (MediaPipe Hand Landmarks)
            thumb_tip = landmarks[4]
            thumb_mcp = landmarks[2]
            index_tip = landmarks[8]
            index_mcp = landmarks[5]
            middle_tip = landmarks[12]
            ring_tip = landmarks[16]
            pinky_tip = landmarks[20]
            
            # Detectar puño cerrado (STOP)
            if self._is_fist(landmarks):
                return GestureCommand.STOP
            
            # Detectar pulgar arriba (THUMBS_UP)
            if self._is_thumbs_up(landmarks):
                return GestureCommand.THUMBS_UP
            
            # Detectar paz (PEACE_SIGN)
            if self._is_peace_sign(landmarks):
                return GestureCommand.PEACE_SIGN
            
            # Detectar saludo (WAVE_HELLO)
            if self._is_waving(landmarks):
                return GestureCommand.WAVE_HELLO
            
            # Detectar índice apuntando (direcciones)
            pointing_direction = self._detect_pointing(landmarks)
            if pointing_direction:
                return pointing_direction
            
            return GestureCommand.UNKNOWN
            
        except Exception as e:
            logger.error(f"Error reconociendo gesto: {e}")
            return GestureCommand.UNKNOWN

    def _is_fist(self, landmarks: List[Tuple[float, float]]) -> bool:
        """Detecta si la mano está cerrada en puño"""
        # Verificar si las puntas de los dedos están por debajo de sus MCPs
        fingers_down = 0
        
        # Índice, medio, anular, meñique
        tip_ids = [8, 12, 16, 20]
        pip_ids = [6, 10, 14, 18]
        
        for tip_id, pip_id in zip(tip_ids, pip_ids):
            if landmarks[tip_id][1] > landmarks[pip_id][1]:  # Y mayor = más abajo
                fingers_down += 1
        
        return fingers_down >= 3

    def _is_thumbs_up(self, landmarks: List[Tuple[float, float]]) -> bool:
        """Detecta pulgar arriba"""
        thumb_tip = landmarks[4]
        thumb_mcp = landmarks[2]
        index_tip = landmarks[8]
        index_mcp = landmarks[5]
        
        # Pulgar extendido hacia arriba, otros dedos doblados
        thumb_up = thumb_tip[1] < thumb_mcp[1]
        index_down = index_tip[1] > index_mcp[1]
        
        return thumb_up and index_down

    def _is_peace_sign(self, landmarks: List[Tuple[float, float]]) -> bool:
        """Detecta signo de paz (V)"""
        index_tip = landmarks[8]
        middle_tip = landmarks[12]
        ring_tip = landmarks[16]
        pinky_tip = landmarks[20]
        
        index_mcp = landmarks[5]
        middle_mcp = landmarks[9]
        ring_mcp = landmarks[13]
        pinky_mcp = landmarks[17]
        
        # Índice y medio extendidos, anular y meñique doblados
        index_up = index_tip[1] < index_mcp[1]
        middle_up = middle_tip[1] < middle_mcp[1]
        ring_down = ring_tip[1] > ring_mcp[1]
        pinky_down = pinky_tip[1] > pinky_mcp[1]
        
        return index_up and middle_up and ring_down and pinky_down

    def _is_waving(self, landmarks: List[Tuple[float, float]]) -> bool:
        """Detecta movimiento de saludo"""
        # Implementación simplificada - en una versión completa
        # se analizaría el movimiento temporal
        return False

    def _detect_pointing(self, landmarks: List[Tuple[float, float]]) -> Optional[GestureCommand]:
        """Detecta dirección de apuntado con el índice"""
        index_tip = landmarks[8]
        index_pip = landmarks[6]
        middle_tip = landmarks[12]
        middle_mcp = landmarks[9]
        
        # Verificar que solo el índice esté extendido
        index_extended = index_tip[1] < index_pip[1]
        middle_folded = middle_tip[1] > middle_mcp[1]
        
        if not (index_extended and middle_folded):
            return None
        
        # Determinar dirección basada en la orientación del índice
        direction_x = index_tip[0] - index_pip[0]
        direction_y = index_tip[1] - index_pip[1]
        
        if abs(direction_x) > abs(direction_y):
            return GestureCommand.RIGHT if direction_x > 0 else GestureCommand.LEFT
        else:
            return GestureCommand.FORWARD if direction_y < 0 else GestureCommand.BACKWARD

    def _classify_pose(self, landmarks: List[Tuple[float, float]], 
                      visibility: List[float]) -> str:
        """Clasifica la pose corporal general"""
        if not landmarks or len(landmarks) < 33:
            return "unknown"
        
        try:
            # Puntos clave principales
            left_shoulder = landmarks[11]
            right_shoulder = landmarks[12]
            left_hip = landmarks[23]
            right_hip = landmarks[24]
            left_knee = landmarks[25]
            right_knee = landmarks[26]
            
            # Clasificaciones básicas
            if self._is_standing(landmarks):
                return "standing"
            elif self._is_sitting(landmarks):
                return "sitting"
            elif self._is_walking(landmarks):
                return "walking"
            else:
                return "other"
                
        except Exception as e:
            logger.error(f"Error clasificando pose: {e}")
            return "unknown"

    def _is_standing(self, landmarks: List[Tuple[float, float]]) -> bool:
        """Detecta si la persona está de pie"""
        try:
            hip_y = (landmarks[23][1] + landmarks[24][1]) / 2
            knee_y = (landmarks[25][1] + landmarks[26][1]) / 2
            ankle_y = (landmarks[27][1] + landmarks[28][1]) / 2
            
            # Verificar alineación vertical típica de estar de pie
            return hip_y < knee_y < ankle_y
        except:
            return False

    def _is_sitting(self, landmarks: List[Tuple[float, float]]) -> bool:
        """Detecta si la persona está sentada"""
        try:
            hip_y = (landmarks[23][1] + landmarks[24][1]) / 2
            knee_y = (landmarks[25][1] + landmarks[26][1]) / 2
            
            # En posición sentada, las rodillas suelen estar al nivel o por encima de las caderas
            return knee_y <= hip_y + 0.1
        except:
            return False

    def _is_walking(self, landmarks: List[Tuple[float, float]]) -> bool:
        """Detecta si la persona está caminando"""
        # Esta sería una implementación más compleja que requiere análisis temporal
        # Por ahora, retornamos False
        return False

    def _basic_emotion_analysis(self, landmarks: List[Tuple[float, float]]) -> Dict[str, float]:
        """
        Análisis básico de emociones basado en puntos faciales
        Implementación simplificada - se puede mejorar con modelos específicos
        """
        try:
            # Puntos clave para análisis emocional
            mouth_left = landmarks[61]
            mouth_right = landmarks[291]
            mouth_top = landmarks[13]
            mouth_bottom = landmarks[14]
            
            left_eye_top = landmarks[159]
            left_eye_bottom = landmarks[145]
            right_eye_top = landmarks[386]
            right_eye_bottom = landmarks[374]
            
            # Calcular métricas básicas
            mouth_width = abs(mouth_right[0] - mouth_left[0])
            mouth_height = abs(mouth_bottom[1] - mouth_top[1])
            mouth_curve = (mouth_left[1] + mouth_right[1]) / 2 - mouth_top[1]
            
            eye_openness = (
                abs(left_eye_top[1] - left_eye_bottom[1]) +
                abs(right_eye_top[1] - right_eye_bottom[1])
            ) / 2
            
            # Clasificación emocional básica
            emotions = {
                'happy': 0.0,
                'sad': 0.0,
                'surprised': 0.0,
                'angry': 0.0,
                'neutral': 0.5
            }
            
            # Sonrisa (boca curvada hacia arriba)
            if mouth_curve < -0.01:
                emotions['happy'] = min(0.8, abs(mouth_curve) * 80)
                emotions['neutral'] = max(0.2, 1.0 - emotions['happy'])
            
            # Tristeza (boca curvada hacia abajo)
            elif mouth_curve > 0.01:
                emotions['sad'] = min(0.8, mouth_curve * 80)
                emotions['neutral'] = max(0.2, 1.0 - emotions['sad'])
            
            # Sorpresa (ojos muy abiertos)
            if eye_openness > 0.02:
                emotions['surprised'] = min(0.8, eye_openness * 40)
                emotions['neutral'] = max(0.2, 1.0 - emotions['surprised'])
            
            return emotions
            
        except Exception as e:
            logger.error(f"Error en análisis de emociones: {e}")
            return {'neutral': 1.0}

    def _determine_primary_gesture(self, left_hand: HandAnalysisResult,
                                 right_hand: HandAnalysisResult,
                                 pose: PoseAnalysisResult) -> GestureCommand:
        """Determina el gesto principal basado en todos los análisis"""
        
        # Priorizar gestos de manos
        if left_hand.detected and left_hand.gesture != GestureCommand.UNKNOWN:
            return left_hand.gesture
        
        if right_hand.detected and right_hand.gesture != GestureCommand.UNKNOWN:
            return right_hand.gesture
        
        # Gestos corporales
        if pose.detected and pose.pose_classification:
            if pose.pose_classification == "walking":
                return GestureCommand.FOLLOW_ME
        
        return GestureCommand.UNKNOWN

    def _generate_scene_description(self, face: FaceAnalysisResult,
                                   left_hand: HandAnalysisResult,
                                   right_hand: HandAnalysisResult,
                                   pose: PoseAnalysisResult) -> str:
        """Genera descripción textual de la escena"""
        
        description_parts = []
        
        # Descripción facial
        if face.detected:
            if face.emotion_scores:
                dominant_emotion = max(face.emotion_scores, key=face.emotion_scores.get)
                description_parts.append(f"Persona detectada con expresión {dominant_emotion}")
            else:
                description_parts.append("Persona detectada")
        
        # Descripción de manos
        hands_desc = []
        if left_hand.detected:
            hands_desc.append(f"mano izquierda ({left_hand.gesture.value})")
        if right_hand.detected:
            hands_desc.append(f"mano derecha ({right_hand.gesture.value})")
        
        if hands_desc:
            description_parts.append(f"Detectadas: {', '.join(hands_desc)}")
        
        # Descripción de pose
        if pose.detected and pose.pose_classification:
            description_parts.append(f"Pose: {pose.pose_classification}")
        
        return "; ".join(description_parts) if description_parts else "Escena vacía"

    def _update_stats(self, processing_time: float):
        """Actualiza estadísticas de rendimiento"""
        self.stats['frames_processed'] += 1
        
        # Calcular tiempo promedio
        current_avg = self.stats['avg_processing_time']
        frame_count = self.stats['frames_processed']
        
        self.stats['avg_processing_time'] = (
            (current_avg * (frame_count - 1) + processing_time) / frame_count
        )

    def _empty_holistic_result(self) -> HolisticAnalysisResult:
        """Retorna resultado vacío en caso de error"""
        empty_face = FaceAnalysisResult(False, None, None, 0.0, None, None)
        empty_hand = HandAnalysisResult(False, None, None, GestureCommand.UNKNOWN, 0.0, None)
        empty_pose = PoseAnalysisResult(False, None, None, None, None)
        
        return HolisticAnalysisResult(
            face=empty_face,
            left_hand=empty_hand,
            right_hand=empty_hand,
            pose=empty_pose,
            primary_gesture=GestureCommand.UNKNOWN,
            scene_description="Error procesando frame"
        )

    def draw_annotations(self, frame: np.ndarray, 
                        result: HolisticAnalysisResult) -> np.ndarray:
        """
        Dibuja anotaciones visuales sobre el frame
        
        Args:
            frame: Frame original
            result: Resultado del análisis
            
        Returns:
            Frame con anotaciones dibujadas
        """
        annotated_frame = frame.copy()
        
        try:
            # Dibujar bounding box de cara
            if result.face.detected and result.face.bbox:
                x, y, w, h = result.face.bbox
                cv2.rectangle(annotated_frame, (x, y), (x + w, y + h), (0, 255, 0), 2)
                
                # Mostrar emoción dominante
                if result.face.emotion_scores:
                    emotion = max(result.face.emotion_scores, key=result.face.emotion_scores.get)
                    score = result.face.emotion_scores[emotion]
                    cv2.putText(annotated_frame, f"{emotion}: {score:.2f}", 
                               (x, y - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
            
            # Dibujar manos
            hands_to_draw = [
                (result.left_hand, "L", (255, 0, 0)),
                (result.right_hand, "R", (0, 0, 255))
            ]
            
            for hand_result, label, color in hands_to_draw:
                if hand_result.detected and hand_result.bounding_box:
                    x, y, w, h = hand_result.bounding_box
                    cv2.rectangle(annotated_frame, (x, y), (x + w, y + h), color, 2)
                    cv2.putText(annotated_frame, f"{label}: {hand_result.gesture.value}", 
                               (x, y - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 2)
            
            # Mostrar gesto principal
            if result.primary_gesture != GestureCommand.UNKNOWN:
                cv2.putText(annotated_frame, f"Comando: {result.primary_gesture.value}", 
                           (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 255), 2)
            
            # Mostrar descripción de escena
            cv2.putText(annotated_frame, result.scene_description, 
                       (10, frame.shape[0] - 20), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
            
            return annotated_frame
            
        except Exception as e:
            logger.error(f"Error dibujando anotaciones: {e}")
            return frame

    def get_stats(self) -> Dict[str, Any]:
        """Retorna estadísticas del procesador"""
        return self.stats.copy()

    def reset_stats(self):
        """Reinicia las estadísticas"""
        self.stats = {
            'frames_processed': 0,
            'avg_processing_time': 0.0,
            'gestures_recognized': 0,
            'faces_detected': 0,
            'hands_detected': 0
        }

    def cleanup(self):
        """Limpia recursos"""
        try:
            if hasattr(self, 'holistic'):
                self.holistic.close()
            if hasattr(self, 'face_detection'):
                self.face_detection.close()
            if hasattr(self, 'face_mesh'):
                self.face_mesh.close()
            if hasattr(self, 'hands'):
                self.hands.close()
            if hasattr(self, 'pose'):
                self.pose.close()
            if hasattr(self, 'selfie_segmentation'):
                self.selfie_segmentation.close()
            
            logger.info("Recursos de MediaPipe liberados")
            
        except Exception as e:
            logger.error(f"Error liberando recursos: {e}")

# =============================================================================
# FUNCIONES DE UTILIDAD
# =============================================================================

async def process_video_stream(video_source: Union[int, str] = 0,
                              output_path: Optional[str] = None,
                              show_preview: bool = True) -> None:
    """
    Procesa stream de video con análisis en tiempo real
    
    Args:
        video_source: Fuente de video (0 para webcam, ruta para archivo)
        output_path: Ruta para guardar video procesado (opcional)
        show_preview: Mostrar preview en tiempo real
    """
    processor = AdvancedVisionProcessor()
    cap = cv2.VideoCapture(video_source)
    
    # Configurar video writer si se requiere guardado
    writer = None
    if output_path:
        fourcc = cv2.VideoWriter_fourcc(*'mp4v')
        fps = cap.get(cv2.CAP_PROP_FPS) or 30
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        writer = cv2.VideoWriter(output_path, fourcc, fps, (width, height))
    
    try:
        logger.info("Iniciando procesamiento de video...")
        
        while cap.isOpened():
            ret, frame = cap.read()
            if not ret:
                break
            
            # Procesar frame
            result = await processor.process_frame_complete(frame)
            
            # Dibujar anotaciones
            annotated_frame = processor.draw_annotations(frame, result)
            
            # Mostrar preview
            if show_preview:
                cv2.imshow('Prudencio Advanced Vision', annotated_frame)
                
                # Control de teclado
                key = cv2.waitKey(1) & 0xFF
                if key == ord('q'):
                    break
                elif key == ord('s'):
                    # Guardar estadísticas
                    stats = processor.get_stats()
                    logger.info(f"Estadísticas: {stats}")
            
            # Guardar frame procesado
            if writer:
                writer.write(annotated_frame)
    
    finally:
        cap.release()
        if writer:
            writer.release()
        if show_preview:
            cv2.destroyAllWindows()
        processor.cleanup()
        
        logger.info("Procesamiento de video finalizado")

def create_gesture_command_mapping() -> Dict[GestureCommand, str]:
    """Crea mapeo de gestos a comandos del robot"""
    return {
        GestureCommand.STOP: "robot.stop()",
        GestureCommand.FORWARD: "robot.move_forward()",
        GestureCommand.BACKWARD: "robot.move_backward()",
        GestureCommand.LEFT: "robot.turn_left()",
        GestureCommand.RIGHT: "robot.turn_right()",
        GestureCommand.FOLLOW_ME: "robot.enable_follow_mode()",
        GestureCommand.TAKE_PHOTO: "robot.take_photo()",
        GestureCommand.WAVE_HELLO: "robot.wave_back()",
        GestureCommand.THUMBS_UP: "robot.acknowledge()",
        GestureCommand.PEACE_SIGN: "robot.peace_response()"
    }

# =============================================================================
# EJEMPLO DE USO
# =============================================================================

if __name__ == "__main__":
    async def main():
        # Ejemplo de uso del procesador avanzado
        processor = AdvancedVisionProcessor()
        
        # Procesar video desde webcam
        await process_video_stream(
            video_source=0,
            show_preview=True
        )

    # Ejecutar ejemplo
    asyncio.run(main())
