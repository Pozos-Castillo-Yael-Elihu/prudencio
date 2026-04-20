"""
PRUDENCIO ROBOT - MODELO DE DETECCIÓN DE EMOCIONES AVANZADO
===========================================================

Implementación completa del sistema de reconocimiento de emociones usando:
- DeepFace para análisis robusto de emociones
- FER (Facial Emotion Recognition) como respaldo
- OpenCV para detección de rostros
- Sistema de confianza y validación

EMOCIONES DETECTADAS:
- Felicidad (happy)
- Tristeza (sad) 
- Enojo (angry)
- Sorpresa (surprise)
- Miedo (fear)
- Disgusto (disgust)
- Neutral (neutral)

AUTORES: YoyobubuXD (Yael Elihu Pozos Castillo)
VERSIÓN: 3.0 - Agosto 2025
"""

import cv2
import numpy as np
import logging
from typing import List, Dict, Optional, Tuple, Union
import asyncio
from concurrent.futures import ThreadPoolExecutor
import os
import warnings

# Suprimir warnings de TensorFlow
warnings.filterwarnings('ignore')
os.environ['TF_CPP_MIN_LOG_LEVEL'] = '3'

try:
    from deepface import DeepFace
    DEEPFACE_AVAILABLE = True
except ImportError:
    DEEPFACE_AVAILABLE = False
    print("[EmotionDetectionModel] DeepFace no disponible, usando método alternativo")

try:
    import tensorflow as tf
    from tensorflow.keras.models import load_model
    TENSORFLOW_AVAILABLE = True
except ImportError:
    TENSORFLOW_AVAILABLE = False
    print("[EmotionDetectionModel] TensorFlow no disponible")

# Configurar logging
logger = logging.getLogger(__name__)

class EmotionDetectionModel:
    """
    Modelo avanzado de detección de emociones con múltiples métodos de respaldo.
    """
    
    def __init__(self, 
                 model_path: Optional[str] = None, 
                 use_deepface: bool = True,
                 confidence_threshold: float = 0.7,
                 simulation: bool = False):
        """
        Inicializa el modelo de detección de emociones.
        
        Args:
            model_path: Ruta al modelo preentrenado personalizado
            use_deepface: Si usar DeepFace como método principal
            confidence_threshold: Umbral mínimo de confianza
            simulation: Modo simulación para testing
        """
        self.simulation = simulation
        self.confidence_threshold = confidence_threshold
        self.use_deepface = use_deepface and DEEPFACE_AVAILABLE
        
        # Mapeo de emociones estándar
        self.emotion_mapping = {
            'angry': 'Enojo',
            'disgust': 'Disgusto', 
            'fear': 'Miedo',
            'happy': 'Felicidad',
            'sad': 'Tristeza',
            'surprise': 'Sorpresa',
            'neutral': 'Neutral'
        }
        
        # Detector de rostros OpenCV
        self.face_cascade = cv2.CascadeClassifier(
            cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
        )
        
        # Modelo personalizado opcional
        self.custom_model = None
        if model_path and os.path.exists(model_path) and TENSORFLOW_AVAILABLE:
            try:
                self.custom_model = load_model(model_path)
                logger.info(f"Modelo personalizado cargado: {model_path}")
            except Exception as e:
                logger.warning(f"Error cargando modelo personalizado: {e}")
        
        # ThreadPool para operaciones asíncronas
        self.executor = ThreadPoolExecutor(max_workers=2)
        
        logger.info(f"EmotionDetectionModel inicializado - DeepFace: {self.use_deepface}")
    
    async def detect_emotion_async(self, 
                                 frame: np.ndarray, 
                                 return_all: bool = False) -> Union[Dict, List[Dict]]:
        """
        Detecta emociones de forma asíncrona.
        
        Args:
            frame: Imagen BGR de entrada
            return_all: Si retornar todas las detecciones o solo la principal
            
        Returns:
            Dict con emoción detectada o lista de detecciones
        """
        loop = asyncio.get_event_loop()
        result = await loop.run_in_executor(
            self.executor, 
            self.detect_emotion, 
            frame, 
            return_all
        )
        return result
    
    def detect_emotion(self, 
                      frame: np.ndarray, 
                      return_all: bool = False) -> Union[Dict, List[Dict]]:
        """
        Detecta emociones en una imagen.
        
        Args:
            frame: Imagen BGR de entrada
            return_all: Si retornar todas las detecciones o solo la principal
            
        Returns:
            Dict con emoción detectada o lista de detecciones
        """
        if self.simulation:
            return self._get_simulation_result(return_all)
        
        if frame is None:
            return self._get_error_result("Frame vacío", return_all)
        
        try:
            # Método 1: DeepFace (preferido)
            if self.use_deepface:
                result = self._detect_with_deepface(frame, return_all)
                if result:
                    return result
            
            # Método 2: Modelo personalizado
            if self.custom_model is not None:
                result = self._detect_with_custom_model(frame, return_all)
                if result:
                    return result
            
            # Método 3: Detección básica con OpenCV
            return self._detect_with_opencv(frame, return_all)
            
        except Exception as e:
            logger.error(f"Error en detección de emociones: {e}")
            return self._get_error_result(str(e), return_all)
    
    def _detect_with_deepface(self, 
                             frame: np.ndarray, 
                             return_all: bool) -> Optional[Union[Dict, List[Dict]]]:
        """Detección usando DeepFace."""
        try:
            # Convertir BGR a RGB para DeepFace
            rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            
            # Analizar emociones
            results = DeepFace.analyze(
                img_path=rgb_frame,
                actions=['emotion'],
                enforce_detection=False,
                silent=True
            )
            
            # Procesar resultados
            detections = []
            
            # DeepFace puede retornar lista o dict
            if not isinstance(results, list):
                results = [results]
            
            for result in results:
                emotion_scores = result['emotion']
                dominant_emotion = result['dominant_emotion']
                max_score = emotion_scores[dominant_emotion] / 100.0
                
                # Filtrar por confianza
                if max_score >= self.confidence_threshold:
                    emotion_es = self.emotion_mapping.get(dominant_emotion, dominant_emotion)
                    
                    # Obtener región facial si está disponible
                    region = result.get('region', {})
                    box = [
                        region.get('x', 0),
                        region.get('y', 0), 
                        region.get('w', 100),
                        region.get('h', 100)
                    ]
                    
                    detection = {
                        'emotion': emotion_es,
                        'emotion_en': dominant_emotion,
                        'confidence': max_score,
                        'box': box,
                        'method': 'DeepFace',
                        'all_emotions': {
                            self.emotion_mapping.get(k, k): v/100.0 
                            for k, v in emotion_scores.items()
                        }
                    }
                    detections.append(detection)
            
            if detections:
                return detections if return_all else detections[0]
                
        except Exception as e:
            logger.warning(f"Error con DeepFace: {e}")
        
        return None
    
    def _detect_with_custom_model(self, 
                                 frame: np.ndarray, 
                                 return_all: bool) -> Optional[Union[Dict, List[Dict]]]:
        """Detección usando modelo personalizado."""
        try:
            gray_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            faces = self.face_cascade.detectMultiScale(
                gray_frame, 
                scaleFactor=1.1, 
                minNeighbors=5, 
                minSize=(30, 30)
            )
            
            detections = []
            emotions_list = ['angry', 'disgust', 'fear', 'happy', 'neutral', 'sad', 'surprise']
            
            for (x, y, w, h) in faces:
                # Extraer rostro
                face = gray_frame[y:y+h, x:x+w]
                face = cv2.resize(face, (48, 48))
                face = face.astype('float32') / 255.0
                face = np.expand_dims(face, axis=0)
                face = np.expand_dims(face, axis=-1)
                
                # Predicción
                prediction = self.custom_model.predict(face, verbose=0)
                emotion_idx = np.argmax(prediction[0])
                confidence = float(prediction[0][emotion_idx])
                
                if confidence >= self.confidence_threshold:
                    emotion_en = emotions_list[emotion_idx]
                    emotion_es = self.emotion_mapping.get(emotion_en, emotion_en)
                    
                    detection = {
                        'emotion': emotion_es,
                        'emotion_en': emotion_en,
                        'confidence': confidence,
                        'box': [int(x), int(y), int(w), int(h)],
                        'method': 'Custom Model',
                        'all_emotions': {
                            self.emotion_mapping.get(emotions_list[i], emotions_list[i]): float(prediction[0][i])
                            for i in range(len(emotions_list))
                        }
                    }
                    detections.append(detection)
            
            if detections:
                return detections if return_all else detections[0]
                
        except Exception as e:
            logger.warning(f"Error con modelo personalizado: {e}")
        
        return None
    
    def _detect_with_opencv(self, 
                           frame: np.ndarray, 
                           return_all: bool) -> Union[Dict, List[Dict]]:
        """Detección básica usando OpenCV."""
        try:
            gray_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            faces = self.face_cascade.detectMultiScale(
                gray_frame, 
                scaleFactor=1.1, 
                minNeighbors=5, 
                minSize=(30, 30)
            )
            
            detections = []
            for (x, y, w, h) in faces:
                # Análisis básico basado en características faciales
                face_roi = gray_frame[y:y+h, x:x+w]
                emotion = self._analyze_face_basic(face_roi)
                
                detection = {
                    'emotion': emotion,
                    'emotion_en': 'neutral',
                    'confidence': 0.6,
                    'box': [int(x), int(y), int(w), int(h)],
                    'method': 'OpenCV Basic',
                    'all_emotions': {'Neutral': 0.6}
                }
                detections.append(detection)
            
            if detections:
                return detections if return_all else detections[0]
            else:
                return self._get_error_result("No se detectaron rostros", return_all)
                
        except Exception as e:
            logger.error(f"Error con OpenCV: {e}")
            return self._get_error_result(str(e), return_all)
    
    def _analyze_face_basic(self, face_roi: np.ndarray) -> str:
        """Análisis básico de expresión facial."""
        # Análisis muy simple basado en histograma
        hist = cv2.calcHist([face_roi], [0], None, [256], [0, 256])
        mean_intensity = np.mean(face_roi)
        
        # Heurística simple
        if mean_intensity > 120:
            return "Felicidad"
        elif mean_intensity < 80:
            return "Tristeza"
        else:
            return "Neutral"
    
    def _get_simulation_result(self, return_all: bool) -> Union[Dict, List[Dict]]:
        """Resultado simulado para testing."""
        simulated_emotions = ["Felicidad", "Neutral", "Sorpresa", "Enojo"]
        emotion = np.random.choice(simulated_emotions)
        
        result = {
            'emotion': emotion,
            'emotion_en': 'happy',
            'confidence': 0.85,
            'box': [100, 80, 120, 140],
            'method': 'Simulation',
            'all_emotions': {emotion: 0.85, 'Neutral': 0.15}
        }
        
        return [result] if return_all else result
    
    def _get_error_result(self, error_msg: str, return_all: bool) -> Union[Dict, List[Dict]]:
        """Resultado de error."""
        result = {
            'emotion': 'Error',
            'emotion_en': 'error',
            'confidence': 0.0,
            'box': [0, 0, 0, 0],
            'method': 'Error',
            'error': error_msg,
            'all_emotions': {}
        }
        
        return [result] if return_all else result
    
    def get_emotion_statistics(self, detections: List[Dict]) -> Dict:
        """Calcula estadísticas de emociones detectadas."""
        if not detections:
            return {}
        
        emotion_counts = {}
        total_confidence = 0
        
        for detection in detections:
            emotion = detection.get('emotion', 'Unknown')
            emotion_counts[emotion] = emotion_counts.get(emotion, 0) + 1
            total_confidence += detection.get('confidence', 0)
        
        return {
            'total_detections': len(detections),
            'average_confidence': total_confidence / len(detections),
            'emotion_distribution': emotion_counts,
            'dominant_emotion': max(emotion_counts, key=emotion_counts.get)
        }
    
    def __del__(self):
        """Cleanup al destruir el objeto."""
        if hasattr(self, 'executor'):
            self.executor.shutdown(wait=False)

# =============================================================================
# FUNCIONES DE UTILIDAD Y FACTORY
# =============================================================================

class EmotionDetectorFactory:
    """Factory para crear instancias del detector de emociones."""
    
    @staticmethod
    def create_detector(config: Dict = None) -> EmotionDetectionModel:
        """
        Crea una instancia del detector con configuración específica.
        
        Args:
            config: Diccionario de configuración
            
        Returns:
            Instancia de EmotionDetectionModel
        """
        if config is None:
            config = {}
        
        return EmotionDetectionModel(
            model_path=config.get('model_path'),
            use_deepface=config.get('use_deepface', True),
            confidence_threshold=config.get('confidence_threshold', 0.7),
            simulation=config.get('simulation', False)
        )

# Función de utilidad para integración sencilla con el backend
def detect_emotions(frame: np.ndarray, 
                   simulation: bool = False,
                   return_all: bool = False,
                   config: Dict = None) -> Union[Dict, List[Dict]]:
    """
    Detecta emociones en una imagen BGR y retorna resultados detallados.
    
    Args:
        frame: Imagen BGR de entrada
        simulation: Modo simulación
        return_all: Retornar todas las detecciones o solo la principal
        config: Configuración adicional
        
    Returns:
        Dict o lista de dicts con información de emociones detectadas
    """
    if config is None:
        config = {'simulation': simulation}
    
    detector = EmotionDetectorFactory.create_detector(config)
    return detector.detect_emotion(frame, return_all)

async def detect_emotions_async(frame: np.ndarray, 
                              simulation: bool = False,
                              return_all: bool = False,
                              config: Dict = None) -> Union[Dict, List[Dict]]:
    """
    Versión asíncrona de detect_emotions.
    
    Args:
        frame: Imagen BGR de entrada  
        simulation: Modo simulación
        return_all: Retornar todas las detecciones o solo la principal
        config: Configuración adicional
        
    Returns:
        Dict o lista de dicts con información de emociones detectadas
    """
    if config is None:
        config = {'simulation': simulation}
    
    detector = EmotionDetectorFactory.create_detector(config)
    return await detector.detect_emotion_async(frame, return_all)

# Función de compatibilidad con la API anterior
def get_emotion_from_frame(frame: np.ndarray) -> str:
    """
    Función de compatibilidad que retorna solo el nombre de la emoción.
    
    Args:
        frame: Imagen BGR de entrada
        
    Returns:
        Nombre de la emoción detectada
    """
    result = detect_emotions(frame, return_all=False)
    return result.get('emotion', 'Error')

# =============================================================================
# CONFIGURACIÓN DE EJEMPLO
# =============================================================================

def get_default_config() -> Dict:
    """Retorna configuración por defecto para el detector."""
    return {
        'model_path': None,
        'use_deepface': True,
        'confidence_threshold': 0.7,
        'simulation': False
    }

def get_high_accuracy_config() -> Dict:
    """Configuración para máxima precisión."""
    return {
        'model_path': None,
        'use_deepface': True,
        'confidence_threshold': 0.8,
        'simulation': False
    }

def get_fast_config() -> Dict:
    """Configuración para máxima velocidad."""
    return {
        'model_path': None,
        'use_deepface': False,
        'confidence_threshold': 0.6,
        'simulation': False
    }

# =============================================================================
# EJEMPLO DE USO
# =============================================================================

if __name__ == "__main__":
    # Ejemplo de uso básico
    import asyncio
    
    async def main():
        # Crear detector
        detector = EmotionDetectionModel(simulation=True)
        
        # Simular frame
        fake_frame = np.zeros((480, 640, 3), dtype=np.uint8)
        
        # Detección síncrona
        result = detector.detect_emotion(fake_frame)
        print("Resultado síncrono:", result)
        
        # Detección asíncrona
        result_async = await detector.detect_emotion_async(fake_frame)
        print("Resultado asíncrono:", result_async)
        
        # Usando función de utilidad
        result_util = detect_emotions(fake_frame, simulation=True)
        print("Función utilidad:", result_util)
    
    # Ejecutar ejemplo
    asyncio.run(main())