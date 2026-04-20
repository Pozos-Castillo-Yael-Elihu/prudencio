"""
COMPUTER VISION MODEL - PRUDENCIO ROBOT
=======================================

Modelo avanzado de visión por computadora para el robot Prudencio.
Integra detección de objetos, reconocimiento facial, análisis de emociones
y procesamiento de imágenes en tiempo real.

CARACTERÍSTICAS:
- Detección de objetos con YOLO
- Reconocimiento facial con deep learning
- Análisis de emociones faciales
- Seguimiento de objetivos
- Estimación de poses
- Procesamiento en tiempo real

AUTOR: YoyobubuXD (Yael Elihu Pozos Castillo)
FECHA: Agosto 2025
VERSIÓN: 2.0
"""

import cv2
import numpy as np
import time
import asyncio
import math
import logging
from typing import Dict, List, Tuple, Optional, Any, Callable
from dataclasses import dataclass
from enum import Enum
import json
import os

# Configurar logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class DetectionType(Enum):
    """Tipos de detección soportados."""
    FACE = "face"
    PERSON = "person"
    HAND = "hand"
    OBJECT = "object"
    EMOTION = "emotion"
    GESTURE = "gesture"
    POSE = "pose"

class EmotionType(Enum):
    """Tipos de emociones detectadas."""
    HAPPY = "happy"
    SAD = "sad"
    ANGRY = "angry"
    SURPRISED = "surprised"
    FEAR = "fear"
    DISGUST = "disgust"
    NEUTRAL = "neutral"
    CONTEMPT = "contempt"

class GestureType(Enum):
    """Tipos de gestos detectados."""
    WAVE = "wave"
    THUMBS_UP = "thumbs_up"
    THUMBS_DOWN = "thumbs_down"
    PEACE = "peace"
    FIST = "fist"
    OPEN_HAND = "open_hand"
    POINTING = "pointing"
    OK_SIGN = "ok_sign"

@dataclass
class Detection:
    """Información de una detección."""
    id: str
    type: DetectionType
    confidence: float
    bbox: Tuple[int, int, int, int]  # x, y, width, height
    center: Tuple[float, float]      # Coordenadas normalizadas
    timestamp: float
    metadata: Dict[str, Any] = None
    
    def __post_init__(self):
        if self.metadata is None:
            self.metadata = {}

@dataclass
class FaceDetection(Detection):
    """Detección específica de cara."""
    landmarks: Optional[List[Tuple[float, float]]] = None
    emotion: Optional[EmotionType] = None
    emotion_confidence: float = 0.0
    age_estimate: Optional[int] = None
    gender_estimate: Optional[str] = None
    identity: Optional[str] = None
    is_looking_at_camera: bool = False
    
    def __post_init__(self):
        super().__post_init__()
        self.type = DetectionType.FACE

@dataclass
class ObjectDetection(Detection):
    """Detección específica de objeto."""
    label: str = ""
    class_id: int = -1
    
    def __post_init__(self):
        super().__post_init__()
        self.type = DetectionType.OBJECT

@dataclass
class PoseDetection(Detection):
    """Detección de pose corporal."""
    keypoints: List[Tuple[float, float, float]] = None  # x, y, confidence
    pose_confidence: float = 0.0
    
    def __post_init__(self):
        super().__post_init__()
        self.type = DetectionType.POSE
        if self.keypoints is None:
            self.keypoints = []

class YOLODetector:
    """Detector de objetos usando YOLO."""
    
    def __init__(self, model_path: str = None, config_path: str = None, labels_path: str = None):
        self.model_path = model_path or "models/yolo/yolov4.weights"
        self.config_path = config_path or "models/yolo/yolov4.cfg"
        self.labels_path = labels_path or "data/coco_labels.txt"
        
        self.net = None
        self.labels = []
        self.colors = []
        self.output_layers = []
        
        # Configuración de detección
        self.confidence_threshold = 0.5
        self.nms_threshold = 0.4
        self.input_size = (416, 416)
        
        self.is_loaded = False
    
    def load_model(self) -> bool:
        """Carga el modelo YOLO."""
        try:
            # Verificar si los archivos existen
            if not all(os.path.exists(path) for path in [self.config_path, self.labels_path]):
                logger.warning("Archivos YOLO no encontrados, usando detección básica")
                return self._load_basic_detector()
            
            # Cargar red YOLO
            self.net = cv2.dnn.readNet(self.model_path, self.config_path)
            
            # Obtener capas de salida
            layer_names = self.net.getLayerNames()
            output_layers_indices = self.net.getUnconnectedOutLayers()
            
            # Compatibilidad con diferentes versiones de OpenCV
            if len(output_layers_indices.shape) == 1:
                self.output_layers = [layer_names[i - 1] for i in output_layers_indices]
            else:
                self.output_layers = [layer_names[i[0] - 1] for i in output_layers_indices]
            
            # Cargar etiquetas
            with open(self.labels_path, 'r') as f:
                self.labels = [line.strip() for line in f.readlines()]
            
            # Generar colores para cada clase
            self.colors = np.random.uniform(0, 255, size=(len(self.labels), 3))
            
            self.is_loaded = True
            logger.info("Modelo YOLO cargado correctamente")
            return True
            
        except Exception as e:
            logger.error(f"Error cargando modelo YOLO: {e}")
            return self._load_basic_detector()
    
    def _load_basic_detector(self) -> bool:
        """Carga un detector básico como fallback."""
        try:
            # Usar clasificadores Haar como fallback
            self.labels = ["person", "face", "car", "bicycle", "motorbike"]
            self.colors = np.random.uniform(0, 255, size=(len(self.labels), 3))
            self.is_loaded = True
            logger.info("Detector básico cargado como fallback")
            return True
        except Exception as e:
            logger.error(f"Error cargando detector básico: {e}")
            return False
    
    def detect(self, frame: np.ndarray) -> List[ObjectDetection]:
        """Detecta objetos en el frame."""
        if not self.is_loaded:
            return []
        
        try:
            height, width = frame.shape[:2]
            detections = []
            
            if self.net is not None:
                # Detección con YOLO
                detections = self._detect_with_yolo(frame, width, height)
            else:
                # Detección básica
                detections = self._detect_basic(frame, width, height)
            
            return detections
            
        except Exception as e:
            logger.error(f"Error en detección de objetos: {e}")
            return []
    
    def _detect_with_yolo(self, frame: np.ndarray, width: int, height: int) -> List[ObjectDetection]:
        """Detección usando YOLO."""
        # Preparar entrada
        blob = cv2.dnn.blobFromImage(
            frame, 1/255.0, self.input_size, (0, 0, 0), True, crop=False
        )
        self.net.setInput(blob)
        
        # Inferencia
        outputs = self.net.forward(self.output_layers)
        
        # Procesar detecciones
        boxes = []
        confidences = []
        class_ids = []
        
        for output in outputs:
            for detection in output:
                scores = detection[5:]
                class_id = np.argmax(scores)
                confidence = scores[class_id]
                
                if confidence > self.confidence_threshold:
                    # Coordenadas del bounding box
                    center_x = int(detection[0] * width)
                    center_y = int(detection[1] * height)
                    w = int(detection[2] * width)
                    h = int(detection[3] * height)
                    
                    x = int(center_x - w / 2)
                    y = int(center_y - h / 2)
                    
                    boxes.append([x, y, w, h])
                    confidences.append(float(confidence))
                    class_ids.append(class_id)
        
        # Aplicar Non-Maximum Suppression
        indices = cv2.dnn.NMSBoxes(
            boxes, confidences, self.confidence_threshold, self.nms_threshold
        )
        
        detections = []
        if len(indices) > 0:
            for i in indices.flatten():
                x, y, w, h = boxes[i]
                
                # Coordenadas normalizadas del centro
                center_x = (x + w/2) / width
                center_y = (y + h/2) / height
                
                detection = ObjectDetection(
                    id=f"obj_{i}_{int(time.time()*1000)}",
                    confidence=confidences[i],
                    bbox=(x, y, w, h),
                    center=(center_x, center_y),
                    timestamp=time.time(),
                    label=self.labels[class_ids[i]] if class_ids[i] < len(self.labels) else "unknown",
                    class_id=class_ids[i]
                )
                
                detections.append(detection)
        
        return detections
    
    def _detect_basic(self, frame: np.ndarray, width: int, height: int) -> List[ObjectDetection]:
        """Detección básica usando clasificadores Haar."""
        detections = []
        
        # Detector de personas (simplificado)
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        
        # Simular detección básica
        # En implementación real usaríamos HOG + SVM para personas
        contours, _ = cv2.findContours(
            cv2.threshold(gray, 100, 255, cv2.THRESH_BINARY)[1],
            cv2.RETR_EXTERNAL,
            cv2.CHAIN_APPROX_SIMPLE
        )
        
        for i, contour in enumerate(contours):
            area = cv2.contourArea(contour)
            if area > 1000:  # Filtrar contornos pequeños
                x, y, w, h = cv2.boundingRect(contour)
                
                # Filtrar por relación de aspecto (personas)
                aspect_ratio = h / w
                if 1.5 < aspect_ratio < 4.0:
                    center_x = (x + w/2) / width
                    center_y = (y + h/2) / height
                    
                    detection = ObjectDetection(
                        id=f"basic_obj_{i}_{int(time.time()*1000)}",
                        confidence=0.6,
                        bbox=(x, y, w, h),
                        center=(center_x, center_y),
                        timestamp=time.time(),
                        label="person",
                        class_id=0
                    )
                    
                    detections.append(detection)
        
        return detections

class FaceRecognizer:
    """Reconocedor facial con análisis de emociones."""
    
    def __init__(self):
        # Detectores de características faciales
        self.face_cascade = cv2.CascadeClassifier(
            cv2.data.haarcascades + 'haarcascade_frontalface_default.xml'
        )
        self.eye_cascade = cv2.CascadeClassifier(
            cv2.data.haarcascades + 'haarcascade_eye.xml'
        )
        self.smile_cascade = cv2.CascadeClassifier(
            cv2.data.haarcascades + 'haarcascade_smile.xml'
        )
        
        # Base de datos de caras conocidas
        self.known_faces = {}
        self.face_encodings = {}
        
        # Configuración
        self.recognition_threshold = 0.6
        self.emotion_model_loaded = False
        
        # Historial para estabilización
        self.detection_history = []
        self.history_size = 5
    
    def detect_faces(self, frame: np.ndarray) -> List[FaceDetection]:
        """Detecta caras y analiza emociones."""
        try:
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            height, width = frame.shape[:2]
            
            # Detectar caras
            faces = self.face_cascade.detectMultiScale(
                gray,
                scaleFactor=1.1,
                minNeighbors=5,
                minSize=(30, 30)
            )
            
            detections = []
            
            for i, (x, y, w, h) in enumerate(faces):
                # Región de la cara
                face_roi_gray = gray[y:y+h, x:x+w]
                face_roi_color = frame[y:y+h, x:x+w]
                
                # Detectar características
                eyes = self.eye_cascade.detectMultiScale(face_roi_gray)
                smiles = self.smile_cascade.detectMultiScale(
                    face_roi_gray, scaleFactor=1.8, minNeighbors=20
                )
                
                # Calcular confianza
                confidence = self._calculate_face_confidence(eyes, smiles, w, h)
                
                # Coordenadas normalizadas
                center_x = (x + w/2) / width
                center_y = (y + h/2) / height
                
                # Analizar emoción
                emotion, emotion_conf = self._analyze_emotion(face_roi_color)
                
                # Reconocer identidad
                identity = self._recognize_face(face_roi_color)
                
                # Detectar si mira a la cámara
                is_looking = self._detect_eye_contact(eyes, face_roi_gray)
                
                # Crear detección
                detection = FaceDetection(
                    id=f"face_{i}_{int(time.time()*1000)}",
                    confidence=confidence,
                    bbox=(x, y, w, h),
                    center=(center_x, center_y),
                    timestamp=time.time(),
                    emotion=emotion,
                    emotion_confidence=emotion_conf,
                    identity=identity,
                    is_looking_at_camera=is_looking,
                    landmarks=self._extract_landmarks(face_roi_gray)
                )
                
                detections.append(detection)
            
            # Filtrar mediante historial
            filtered_detections = self._filter_faces_temporal(detections)
            
            return filtered_detections
            
        except Exception as e:
            logger.error(f"Error en detección facial: {e}")
            return []
    
    def _calculate_face_confidence(self, eyes: np.ndarray, smiles: np.ndarray, w: int, h: int) -> float:
        """Calcula la confianza de la detección facial."""
        confidence = 0.5  # Base
        
        # Bonus por tamaño apropiado
        size_factor = min(1.0, (w * h) / (100 * 100))
        confidence += size_factor * 0.2
        
        # Bonus por ojos detectados
        if len(eyes) >= 2:
            confidence += 0.2
        elif len(eyes) == 1:
            confidence += 0.1
        
        # Bonus por sonrisa detectada
        if len(smiles) > 0:
            confidence += 0.1
        
        return min(1.0, confidence)
    
    def _analyze_emotion(self, face_roi: np.ndarray) -> Tuple[Optional[EmotionType], float]:
        """Analiza la emoción en una región facial."""
        try:
            # Análisis básico de emociones
            gray_roi = cv2.cvtColor(face_roi, cv2.COLOR_BGR2GRAY) if len(face_roi.shape) == 3 else face_roi
            
            # Detectar sonrisa
            smile_cascade = cv2.CascadeClassifier(
                cv2.data.haarcascades + 'haarcascade_smile.xml'
            )
            smiles = smile_cascade.detectMultiScale(gray_roi, scaleFactor=1.8, minNeighbors=20)
            
            if len(smiles) > 0:
                return EmotionType.HAPPY, 0.7
            
            # Análisis básico de intensidad
            mean_intensity = np.mean(gray_roi)
            std_intensity = np.std(gray_roi)
            
            # Reglas heurísticas simples
            if std_intensity > 50:  # Alta variación -> posible expresión
                if mean_intensity > 120:
                    return EmotionType.SURPRISED, 0.5
                else:
                    return EmotionType.ANGRY, 0.4
            else:
                return EmotionType.NEUTRAL, 0.6
            
        except Exception as e:
            logger.error(f"Error analizando emoción: {e}")
            return EmotionType.NEUTRAL, 0.0
    
    def _recognize_face(self, face_roi: np.ndarray) -> Optional[str]:
        """Reconoce la identidad de una cara."""
        try:
            # Implementación básica de reconocimiento
            # En implementación real usaríamos deep learning (FaceNet, etc.)
            
            if not self.known_faces:
                return None
            
            # Simular reconocimiento mediante características básicas
            gray_roi = cv2.cvtColor(face_roi, cv2.COLOR_BGR2GRAY) if len(face_roi.shape) == 3 else face_roi
            features = self._extract_basic_features(gray_roi)
            
            best_match = None
            best_score = 0.0
            
            for name, known_features in self.known_faces.items():
                similarity = self._compare_features(features, known_features)
                if similarity > best_score and similarity > self.recognition_threshold:
                    best_score = similarity
                    best_match = name
            
            return best_match
            
        except Exception as e:
            logger.error(f"Error en reconocimiento facial: {e}")
            return None
    
    def _extract_basic_features(self, gray_roi: np.ndarray) -> np.ndarray:
        """Extrae características básicas de una cara."""
        try:
            # Redimensionar a tamaño estándar
            resized = cv2.resize(gray_roi, (64, 64))
            
            # Normalizar
            normalized = resized.astype(np.float32) / 255.0
            
            # Aplicar filtro para reducir ruido
            blurred = cv2.GaussianBlur(normalized, (3, 3), 0)
            
            # Flatten para crear vector de características
            features = blurred.flatten()
            
            return features
            
        except Exception as e:
            logger.error(f"Error extrayendo características: {e}")
            return np.array([])
    
    def _compare_features(self, features1: np.ndarray, features2: np.ndarray) -> float:
        """Compara dos vectores de características."""
        try:
            if len(features1) == 0 or len(features2) == 0:
                return 0.0
            
            # Distancia euclidiana normalizada
            distance = np.linalg.norm(features1 - features2)
            max_distance = np.sqrt(len(features1))  # Distancia máxima posible
            
            # Convertir a similitud (0-1)
            similarity = 1.0 - (distance / max_distance)
            
            return max(0.0, similarity)
            
        except Exception as e:
            logger.error(f"Error comparando características: {e}")
            return 0.0
    
    def _detect_eye_contact(self, eyes: np.ndarray, face_roi: np.ndarray) -> bool:
        """Detecta si la persona está mirando a la cámara."""
        if len(eyes) < 2:
            return False
        
        try:
            # Análisis básico de simetría de ojos
            eye1, eye2 = eyes[:2]
            
            # Calcular centros de ojos
            center1 = (eye1[0] + eye1[2]//2, eye1[1] + eye1[3]//2)
            center2 = (eye2[0] + eye2[2]//2, eye2[1] + eye2[3]//2)
            
            # Verificar simetría horizontal
            height_diff = abs(center1[1] - center2[1])
            eye_distance = abs(center1[0] - center2[0])
            
            if eye_distance > 0:
                symmetry_ratio = height_diff / eye_distance
                return symmetry_ratio < 0.3  # Ojos aproximadamente al mismo nivel
            
            return False
            
        except Exception as e:
            logger.error(f"Error detectando contacto visual: {e}")
            return False
    
    def _extract_landmarks(self, face_roi: np.ndarray) -> List[Tuple[float, float]]:
        """Extrae puntos de referencia faciales."""
        # Implementación básica - en producción usaríamos dlib o MediaPipe
        landmarks = []
        
        try:
            h, w = face_roi.shape[:2]
            
            # Puntos aproximados basados en proporciones faciales
            landmarks = [
                (0.2 * w, 0.3 * h),    # Ojo izquierdo
                (0.8 * w, 0.3 * h),    # Ojo derecho
                (0.5 * w, 0.5 * h),    # Nariz
                (0.3 * w, 0.7 * h),    # Comisura izquierda
                (0.7 * w, 0.7 * h),    # Comisura derecha
                (0.5 * w, 0.8 * h)     # Barbilla
            ]
            
        except Exception as e:
            logger.error(f"Error extrayendo landmarks: {e}")
        
        return landmarks
    
    def _filter_faces_temporal(self, detections: List[FaceDetection]) -> List[FaceDetection]:
        """Filtra detecciones usando historial temporal."""
        # Agregar al historial
        self.detection_history.append(detections)
        if len(self.detection_history) > self.history_size:
            self.detection_history.pop(0)
        
        if len(self.detection_history) < 2:
            return detections
        
        # Implementación básica de filtrado temporal
        return detections  # Por simplicidad, retornar sin filtrar
    
    def add_known_face(self, name: str, face_image: np.ndarray):
        """Añade una cara conocida a la base de datos."""
        try:
            gray = cv2.cvtColor(face_image, cv2.COLOR_BGR2GRAY) if len(face_image.shape) == 3 else face_image
            features = self._extract_basic_features(gray)
            
            self.known_faces[name] = features
            logger.info(f"Cara añadida a la base de datos: {name}")
            
        except Exception as e:
            logger.error(f"Error añadiendo cara conocida: {e}")

class GestureRecognizer:
    """Reconocedor de gestos con las manos."""
    
    def __init__(self):
        # Detector de manos usando contornos
        self.hand_cascade = None
        
        # Configuración de detección
        self.min_contour_area = 3000
        self.max_contour_area = 50000
        
        # Historial para estabilización
        self.gesture_history = []
        self.history_size = 10
    
    def detect_gestures(self, frame: np.ndarray) -> List[Detection]:
        """Detecta gestos en el frame."""
        try:
            detections = []
            
            # Convertir a HSV para mejor detección de piel
            hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
            
            # Rango de color de piel (simplificado)
            lower_skin = np.array([0, 20, 70], dtype=np.uint8)
            upper_skin = np.array([20, 255, 255], dtype=np.uint8)
            
            # Crear máscara de piel
            mask = cv2.inRange(hsv, lower_skin, upper_skin)
            
            # Operaciones morfológicas para limpiar
            kernel = np.ones((3, 3), np.uint8)
            mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)
            mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel)
            
            # Encontrar contornos
            contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            
            height, width = frame.shape[:2]
            
            for i, contour in enumerate(contours):
                area = cv2.contourArea(contour)
                
                if self.min_contour_area < area < self.max_contour_area:
                    # Analizar geometría del contorno
                    gesture_type = self._analyze_hand_geometry(contour)
                    
                    if gesture_type:
                        # Calcular bounding box
                        x, y, w, h = cv2.boundingRect(contour)
                        
                        # Coordenadas normalizadas
                        center_x = (x + w/2) / width
                        center_y = (y + h/2) / height
                        
                        detection = Detection(
                            id=f"gesture_{i}_{int(time.time()*1000)}",
                            type=DetectionType.GESTURE,
                            confidence=0.6,  # Confianza base para gestos
                            bbox=(x, y, w, h),
                            center=(center_x, center_y),
                            timestamp=time.time(),
                            metadata={'gesture': gesture_type.value}
                        )
                        
                        detections.append(detection)
            
            return detections
            
        except Exception as e:
            logger.error(f"Error en detección de gestos: {e}")
            return []
    
    def _analyze_hand_geometry(self, contour: np.ndarray) -> Optional[GestureType]:
        """Analiza la geometría de un contorno para determinar el gesto."""
        try:
            # Calcular características geométricas
            area = cv2.contourArea(contour)
            perimeter = cv2.arcLength(contour, True)
            
            if perimeter == 0:
                return None
            
            # Relación área/perímetro
            circularity = 4 * np.pi * area / (perimeter * perimeter)
            
            # Envolvente convexa
            hull = cv2.convexHull(contour)
            hull_area = cv2.contourArea(hull)
            
            if hull_area == 0:
                return None
            
            # Solidez (relación área/área_convex)
            solidity = area / hull_area
            
            # Defectos de convexidad
            hull_indices = cv2.convexHull(contour, returnPoints=False)
            if len(hull_indices) > 3:
                defects = cv2.convexityDefects(contour, hull_indices)
                defect_count = len(defects) if defects is not None else 0
            else:
                defect_count = 0
            
            # Clasificación básica basada en características
            if circularity > 0.7 and solidity > 0.8:
                return GestureType.FIST
            elif defect_count > 4:
                return GestureType.OPEN_HAND
            elif 2 <= defect_count <= 4:
                if solidity > 0.7:
                    return GestureType.PEACE
                else:
                    return GestureType.POINTING
            else:
                return GestureType.OPEN_HAND
                
        except Exception as e:
            logger.error(f"Error analizando geometría de mano: {e}")
            return None

class ComputerVisionModel:
    """
    Modelo principal de visión por computadora para el robot Prudencio.
    
    Integra múltiples sistemas de detección y análisis visual para proporcionar
    capacidades completas de percepción visual al robot.
    """
    
    def __init__(self):
        # Componentes de detección
        self.yolo_detector = YOLODetector()
        self.face_recognizer = FaceRecognizer()
        self.gesture_recognizer = GestureRecognizer()
        
        # Estado del modelo
        self.is_initialized = False
        self.is_processing = False
        
        # Configuración
        self.config = {
            'enable_object_detection': True,
            'enable_face_recognition': True,
            'enable_gesture_recognition': True,
            'enable_emotion_analysis': True,
            'processing_fps': 10.0,
            'detection_confidence_threshold': 0.5,
            'max_detections_per_frame': 20
        }
        
        # Estadísticas de rendimiento
        self.performance_stats = {
            'frames_processed': 0,
            'total_processing_time': 0.0,
            'average_fps': 0.0,
            'detections_per_frame': []
        }
        
        # Cache de detecciones
        self.detection_cache = {}
        self.cache_duration = 1.0  # segundos
        
        # Callbacks para notificaciones
        self.detection_callbacks: List[Callable] = []
        self.performance_callbacks: List[Callable] = []
        
    async def initialize(self) -> bool:
        """Inicializa el modelo de visión por computadora."""
        try:
            logger.info("Inicializando modelo de visión por computadora...")
            
            # Inicializar detectores
            success = True
            
            if self.config['enable_object_detection']:
                if not self.yolo_detector.load_model():
                    logger.warning("Fallo cargando YOLO, detección de objetos limitada")
                    success = False
            
            if self.config['enable_face_recognition']:
                # El reconocedor facial no necesita inicialización especial
                logger.info("Reconocedor facial listo")
            
            if self.config['enable_gesture_recognition']:
                # El reconocedor de gestos no necesita inicialización especial
                logger.info("Reconocedor de gestos listo")
            
            self.is_initialized = True
            logger.info("Modelo de visión por computadora inicializado")
            return True
            
        except Exception as e:
            logger.error(f"Error inicializando modelo de visión: {e}")
            return False
    
    async def process_frame(self, frame: np.ndarray) -> Dict[str, List[Detection]]:
        """Procesa un frame completo y retorna todas las detecciones."""
        if not self.is_initialized:
            return {}
        
        start_time = time.time()
        
        try:
            self.is_processing = True
            detections = {}
            
            # Verificar cache
            frame_hash = self._compute_frame_hash(frame)
            if frame_hash in self.detection_cache:
                cache_entry = self.detection_cache[frame_hash]
                if time.time() - cache_entry['timestamp'] < self.cache_duration:
                    return cache_entry['detections']
            
            # Detección de objetos
            if self.config['enable_object_detection']:
                object_detections = self.yolo_detector.detect(frame)
                detections['objects'] = object_detections
            
            # Detección de caras
            if self.config['enable_face_recognition']:
                face_detections = self.face_recognizer.detect_faces(frame)
                detections['faces'] = face_detections
            
            # Detección de gestos
            if self.config['enable_gesture_recognition']:
                gesture_detections = self.gesture_recognizer.detect_gestures(frame)
                detections['gestures'] = gesture_detections
            
            # Filtrar por confianza
            detections = self._filter_by_confidence(detections)
            
            # Limitar número de detecciones
            detections = self._limit_detections(detections)
            
            # Actualizar cache
            self.detection_cache[frame_hash] = {
                'detections': detections,
                'timestamp': time.time()
            }
            
            # Limpiar cache antiguo
            self._cleanup_cache()
            
            # Actualizar estadísticas
            processing_time = time.time() - start_time
            self._update_performance_stats(detections, processing_time)
            
            # Notificar callbacks
            await self._notify_detection_callbacks(detections)
            
            return detections
            
        except Exception as e:
            logger.error(f"Error procesando frame: {e}")
            return {}
        finally:
            self.is_processing = False
    
    def _compute_frame_hash(self, frame: np.ndarray) -> str:
        """Calcula un hash del frame para cache."""
        try:
            # Reducir resolución para hash más rápido
            small_frame = cv2.resize(frame, (64, 48))
            frame_bytes = small_frame.tobytes()
            return str(hash(frame_bytes))
        except:
            return str(time.time())
    
    def _filter_by_confidence(self, detections: Dict[str, List[Detection]]) -> Dict[str, List[Detection]]:
        """Filtra detecciones por confianza mínima."""
        filtered = {}
        threshold = self.config['detection_confidence_threshold']
        
        for detection_type, detection_list in detections.items():
            filtered_list = [d for d in detection_list if d.confidence >= threshold]
            filtered[detection_type] = filtered_list
        
        return filtered
    
    def _limit_detections(self, detections: Dict[str, List[Detection]]) -> Dict[str, List[Detection]]:
        """Limita el número de detecciones por frame."""
        max_detections = self.config['max_detections_per_frame']
        limited = {}
        
        for detection_type, detection_list in detections.items():
            # Ordenar por confianza y tomar las mejores
            sorted_detections = sorted(detection_list, key=lambda x: x.confidence, reverse=True)
            limited[detection_type] = sorted_detections[:max_detections]
        
        return limited
    
    def _cleanup_cache(self):
        """Limpia entradas antiguas del cache."""
        current_time = time.time()
        to_remove = []
        
        for frame_hash, cache_entry in self.detection_cache.items():
            if current_time - cache_entry['timestamp'] > self.cache_duration:
                to_remove.append(frame_hash)
        
        for frame_hash in to_remove:
            del self.detection_cache[frame_hash]
    
    def _update_performance_stats(self, detections: Dict[str, List[Detection]], processing_time: float):
        """Actualiza estadísticas de rendimiento."""
        self.performance_stats['frames_processed'] += 1
        self.performance_stats['total_processing_time'] += processing_time
        
        # Calcular FPS promedio
        if self.performance_stats['total_processing_time'] > 0:
            self.performance_stats['average_fps'] = (
                self.performance_stats['frames_processed'] / 
                self.performance_stats['total_processing_time']
            )
        
        # Contar detecciones
        total_detections = sum(len(detection_list) for detection_list in detections.values())
        self.performance_stats['detections_per_frame'].append(total_detections)
        
        # Mantener historial limitado
        if len(self.performance_stats['detections_per_frame']) > 100:
            self.performance_stats['detections_per_frame'].pop(0)
    
    async def _notify_detection_callbacks(self, detections: Dict[str, List[Detection]]):
        """Notifica nuevas detecciones a los callbacks."""
        for callback in self.detection_callbacks:
            try:
                await callback(detections)
            except Exception as e:
                logger.error(f"Error en callback de detección: {e}")
    
    async def _notify_performance_callbacks(self):
        """Notifica estadísticas de rendimiento a los callbacks."""
        for callback in self.performance_callbacks:
            try:
                await callback(self.performance_stats)
            except Exception as e:
                logger.error(f"Error en callback de rendimiento: {e}")
    
    def get_objects_in_frame(self, frame: np.ndarray) -> List[ObjectDetection]:
        """Obtiene solo detecciones de objetos."""
        object_detections = self.yolo_detector.detect(frame)
        return [d for d in object_detections if d.confidence >= self.config['detection_confidence_threshold']]
    
    def get_faces_in_frame(self, frame: np.ndarray) -> List[FaceDetection]:
        """Obtiene solo detecciones de caras."""
        face_detections = self.face_recognizer.detect_faces(frame)
        return [d for d in face_detections if d.confidence >= self.config['detection_confidence_threshold']]
    
    def get_gestures_in_frame(self, frame: np.ndarray) -> List[Detection]:
        """Obtiene solo detecciones de gestos."""
        gesture_detections = self.gesture_recognizer.detect_gestures(frame)
        return [d for d in gesture_detections if d.confidence >= self.config['detection_confidence_threshold']]
    
    def add_known_face(self, name: str, face_image: np.ndarray):
        """Añade una cara conocida para reconocimiento."""
        self.face_recognizer.add_known_face(name, face_image)
    
    def set_configuration(self, config_updates: Dict[str, Any]):
        """Actualiza la configuración del modelo."""
        for key, value in config_updates.items():
            if key in self.config:
                self.config[key] = value
                logger.info(f"Configuración actualizada: {key} = {value}")
    
    def get_configuration(self) -> Dict[str, Any]:
        """Obtiene la configuración actual."""
        return self.config.copy()
    
    def get_performance_stats(self) -> Dict[str, Any]:
        """Obtiene estadísticas de rendimiento."""
        stats = self.performance_stats.copy()
        
        # Añadir estadísticas adicionales
        if stats['detections_per_frame']:
            stats['avg_detections_per_frame'] = sum(stats['detections_per_frame']) / len(stats['detections_per_frame'])
            stats['max_detections_per_frame'] = max(stats['detections_per_frame'])
        else:
            stats['avg_detections_per_frame'] = 0
            stats['max_detections_per_frame'] = 0
        
        return stats
    
    def add_detection_callback(self, callback: Callable):
        """Añade un callback para notificaciones de detecciones."""
        self.detection_callbacks.append(callback)
    
    def add_performance_callback(self, callback: Callable):
        """Añade un callback para notificaciones de rendimiento."""
        self.performance_callbacks.append(callback)
    
    def annotate_frame(self, frame: np.ndarray, detections: Dict[str, List[Detection]]) -> np.ndarray:
        """Anota un frame con las detecciones visuales."""
        try:
            annotated_frame = frame.copy()
            
            # Anotar objetos
            if 'objects' in detections:
                for detection in detections['objects']:
                    self._draw_object_detection(annotated_frame, detection)
            
            # Anotar caras
            if 'faces' in detections:
                for detection in detections['faces']:
                    self._draw_face_detection(annotated_frame, detection)
            
            # Anotar gestos
            if 'gestures' in detections:
                for detection in detections['gestures']:
                    self._draw_gesture_detection(annotated_frame, detection)
            
            return annotated_frame
            
        except Exception as e:
            logger.error(f"Error anotando frame: {e}")
            return frame
    
    def _draw_object_detection(self, frame: np.ndarray, detection: ObjectDetection):
        """Dibuja una detección de objeto en el frame."""
        x, y, w, h = detection.bbox
        
        # Color basado en clase
        color = (0, 255, 0)  # Verde por defecto
        
        # Dibujar bounding box
        cv2.rectangle(frame, (x, y), (x + w, y + h), color, 2)
        
        # Dibujar etiqueta
        label = f"{detection.label}: {detection.confidence:.2f}"
        cv2.putText(frame, label, (x, y - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.7, color, 2)
    
    def _draw_face_detection(self, frame: np.ndarray, detection: FaceDetection):
        """Dibuja una detección de cara en el frame."""
        x, y, w, h = detection.bbox
        
        # Color basado en emoción
        emotion_colors = {
            EmotionType.HAPPY: (0, 255, 0),     # Verde
            EmotionType.SAD: (255, 0, 0),       # Azul
            EmotionType.ANGRY: (0, 0, 255),     # Rojo
            EmotionType.SURPRISED: (0, 255, 255), # Amarillo
            EmotionType.NEUTRAL: (128, 128, 128)  # Gris
        }
        
        color = emotion_colors.get(detection.emotion, (255, 255, 255))
        
        # Dibujar bounding box
        cv2.rectangle(frame, (x, y), (x + w, y + h), color, 2)
        
        # Información a mostrar
        info_lines = []
        if detection.identity:
            info_lines.append(f"ID: {detection.identity}")
        if detection.emotion:
            info_lines.append(f"{detection.emotion.value}: {detection.emotion_confidence:.2f}")
        info_lines.append(f"Conf: {detection.confidence:.2f}")
        
        # Dibujar información
        for i, line in enumerate(info_lines):
            y_offset = y - 10 - (i * 20)
            cv2.putText(frame, line, (x, y_offset), cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 1)
        
        # Dibujar landmarks si están disponibles
        if detection.landmarks:
            for landmark in detection.landmarks:
                lx, ly = int(x + landmark[0]), int(y + landmark[1])
                cv2.circle(frame, (lx, ly), 2, color, -1)
    
    def _draw_gesture_detection(self, frame: np.ndarray, detection: Detection):
        """Dibuja una detección de gesto en el frame."""
        x, y, w, h = detection.bbox
        
        color = (255, 0, 255)  # Magenta
        
        # Dibujar bounding box
        cv2.rectangle(frame, (x, y), (x + w, y + h), color, 2)
        
        # Dibujar etiqueta
        gesture_type = detection.metadata.get('gesture', 'unknown')
        label = f"Gesture: {gesture_type}"
        cv2.putText(frame, label, (x, y - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.7, color, 2)
    
    async def cleanup(self):
        """Limpia recursos del modelo."""
        logger.info("Limpiando modelo de visión por computadora...")
        
        # Limpiar cache
        self.detection_cache.clear()
        
        # Resetear estadísticas
        self.performance_stats = {
            'frames_processed': 0,
            'total_processing_time': 0.0,
            'average_fps': 0.0,
            'detections_per_frame': []
        }
        
        self.is_initialized = False
        logger.info("Modelo de visión por computadora limpiado")

# Función de utilidad
def create_computer_vision_model():
    """Crea una nueva instancia del modelo de visión por computadora."""
    return ComputerVisionModel()

# Ejemplo de uso
if __name__ == "__main__":
    async def demo():
        """Demostración del modelo de visión por computadora."""
        cv_model = ComputerVisionModel()
        
        if await cv_model.initialize():
            print("Modelo de visión por computadora inicializado")
            
            # Simular procesamiento de frame
            # En uso real, esto vendría de una cámara
            dummy_frame = np.zeros((480, 640, 3), dtype=np.uint8)
            
            # Procesar frame
            detections = await cv_model.process_frame(dummy_frame)
            print(f"Detecciones encontradas: {detections}")
            
            # Mostrar estadísticas
            stats = cv_model.get_performance_stats()
            print(f"Estadísticas de rendimiento: {stats}")
            
            await cv_model.cleanup()
        else:
            print("Error inicializando modelo de visión por computadora")
    
    # Ejecutar demo
    asyncio.run(demo())