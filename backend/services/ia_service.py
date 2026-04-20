"""
Servicio de Inteligencia Artificial para Prudencio.

Este módulo orquesta todos los servicios de IA:
- Detección de objetos
- Reconocimiento facial
- Análisis de emociones
- Procesamiento de video
"""

import asyncio
import logging
import time
from datetime import datetime
from typing import Dict, Any, List, Optional, Tuple
import cv2
import numpy as np

from backend.ia_module import PrudencioIA
import os
from backend.utils.logger import get_logger
from backend.config import get_config

logger = get_logger(__name__)


class IAService:
    """Servicio principal de IA para el sistema Prudencio."""
    
    def __init__(self, ia_module: Optional[PrudencioIA] = None):
        """Inicializa el servicio de IA.
        Opcionalmente permite inyectar una instancia existente de PrudencioIA
        para unificar el origen de cámara entre rutas v1/v2 y GUI.
        """
        self.ia_module = ia_module
        self.is_initialized = False
        self.last_detection = None
        self.detection_cache = {}
        self.performance_stats = {
            "total_detections": 0,
            "avg_processing_time": 0.0,
            "last_update": None
        }
        # Si no se inyecta módulo IA, inicializar uno nuevo
        if self.ia_module is None:
            self._initialize()
        else:
            self.is_initialized = True
            logger.info("Servicio de IA inicializado con instancia inyectada")
    
    def _initialize(self):
        """Inicializa el módulo de IA."""
        try:
            config = get_config()
            # Determinar modo simulación: prioriza ENV PRUDENCIO_SIM; fallback a config si existiera
            simulation_mode = os.environ.get("PRUDENCIO_SIM", "false").lower() == "true"
            
            self.ia_module = PrudencioIA(
                camera_index=0,
                simulation=simulation_mode,
                device="cpu"  # Cambiar a "cuda" si tienes GPU
            )
            
            self.is_initialized = True
            logger.info("Servicio de IA inicializado correctamente")
            
        except Exception as e:
            logger.error(f"Error inicializando servicio de IA: {e}")
            self.is_initialized = False
    
    async def get_status(self) -> Dict[str, Any]:
        """Obtiene el estado del servicio de IA."""
        try:
            status = {
                "initialized": self.is_initialized,
                "module_available": self.ia_module is not None,
                "last_detection": self.last_detection,
                "performance": self.performance_stats,
                "capabilities": {
                    "face_recognition": True,
                    "object_detection": True,
                    "emotion_recognition": True,
                    "video_streaming": True
                }
            }
            
            if self.ia_module:
                status.update({
                    "camera_status": "connected" if hasattr(self.ia_module, 'cam') and self.ia_module.cam else "disconnected",
                    "simulation_mode": self.ia_module.simulation
                })
            
            return status
            
        except Exception as e:
            logger.error(f"Error obteniendo estado de IA: {e}")
            return {
                "initialized": False,
                "error": str(e),
                "last_update": datetime.now().isoformat()
            }
    
    async def detect_all(self) -> Dict[str, Any]:
        """Realiza detección completa: objetos, caras y emociones."""
        if not self.is_initialized or not self.ia_module:
            raise Exception("Servicio de IA no inicializado")
        
        start_time = time.time()
        
        try:
            # Capturar frame
            frame = await self._capture_frame()
            if frame is None:
                raise Exception("No se pudo capturar frame de video")
            
            # Ejecutar detecciones en paralelo
            results = await asyncio.gather(
                self._detect_faces(frame),
                self._detect_objects(frame),
                self._detect_emotions(frame),
                return_exceptions=True
            )
            
            faces, objects, emotions = results
            
            # Manejar excepciones en resultados
            if isinstance(faces, Exception):
                logger.warning(f"Error en detección facial: {faces}")
                faces = []
            
            if isinstance(objects, Exception):
                logger.warning(f"Error en detección de objetos: {objects}")
                objects = []
            
            if isinstance(emotions, Exception):
                logger.warning(f"Error en detección de emociones: {emotions}")
                emotions = []
            
            # Compilar resultados
            detection_results = {
                "timestamp": datetime.now().isoformat(),
                "frame_shape": frame.shape if frame is not None else None,
                "detections": {
                    "faces": faces,
                    "objects": objects,
                    "emotions": emotions
                },
                "processing_time": time.time() - start_time
            }
            
            # Actualizar estadísticas
            self._update_performance_stats(detection_results["processing_time"])
            self.last_detection = detection_results["timestamp"]
            
            return detection_results
            
        except Exception as e:
            logger.error(f"Error en detección completa: {e}")
            raise
    
    async def _capture_frame(self) -> Optional[np.ndarray]:
        """Captura un frame de la cámara."""
        try:
            # En simulación, PrudencioIA expone self.cam con get_frame(); en real, usa self.cap
            if not self.ia_module:
                return None
            if getattr(self.ia_module, 'simulation', False):
                # Modo simulación
                if hasattr(self.ia_module, 'capture_frame'):
                    return await asyncio.to_thread(self.ia_module.capture_frame)
                if hasattr(self.ia_module, 'cam') and self.ia_module.cam:
                    return self.ia_module.get_frame()
                return None
            else:
                # Modo real
                if hasattr(self.ia_module, 'get_frame'):
                    return await asyncio.to_thread(self.ia_module.get_frame)
                return None
            
        except Exception as e:
            logger.error(f"Error capturando frame: {e}")
            return None

    async def get_frame(self) -> Optional[np.ndarray]:
        """Método público para obtener un frame actual."""
        return await self._capture_frame()

    @staticmethod
    def draw_overlays(
        frame: np.ndarray,
        faces: List[Dict[str, Any]],
        objects: List[Dict[str, Any]],
        emotions: List[Dict[str, Any]],
    ) -> np.ndarray:
        """Dibuja overlays (caras/objetos/emociones) sobre el frame."""
        if frame is None:
            return frame
        img = frame.copy()
        # Caras
        for face in faces or []:
            x, y, w, h = [int(face.get(k, 0)) for k in ("x", "y", "w", "h")]
            cv2.rectangle(img, (x, y), (x + w, y + h), (0, 255, 0), 2)
            name = face.get("name") or face.get("label") or "face"
            cv2.putText(img, str(name), (x, max(15, y - 5)), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 1)
        # Objetos
        for obj in objects or []:
            x1, y1, x2, y2 = [int(obj.get(k, 0)) for k in ("x1", "y1", "x2", "y2")]
            if x2 == 0 and y2 == 0 and "w" in obj and "h" in obj:  # soporte bbox (x,y,w,h)
                x1, y1 = int(obj.get("x", 0)), int(obj.get("y", 0))
                x2, y2 = x1 + int(obj.get("w", 0)), y1 + int(obj.get("h", 0))
            cv2.rectangle(img, (x1, y1), (x2, y2), (255, 0, 0), 2)
            label = obj.get("class") or obj.get("label") or "obj"
            cv2.putText(img, str(label), (x1, max(15, y1 - 5)), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 0, 0), 1)
        # Emociones (si vienen con cara, se escribe cerca)
        for emo in emotions or []:
            ex, ey = int(emo.get("x", 0)), int(emo.get("y", 0))
            label = emo.get("emotion") or "emotion"
            if ex > 0 or ey > 0:
                cv2.putText(img, str(label), (ex, ey), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2)
        return img
    
    async def _detect_faces(self, frame: np.ndarray) -> List[Dict[str, Any]]:
        """Detecta caras en el frame."""
        try:
            if hasattr(self.ia_module, 'face_recognizer') and self.ia_module.face_recognizer:
                faces = await asyncio.to_thread(
                    self.ia_module.face_recognizer.detect, frame
                )
                return faces or []
            return []
            
        except Exception as e:
            logger.error(f"Error en detección facial: {e}")
            return []
    
    async def _detect_objects(self, frame: np.ndarray) -> List[Dict[str, Any]]:
        """Detecta objetos en el frame."""
        try:
            if hasattr(self.ia_module, 'object_detector') and self.ia_module.object_detector:
                objects = await asyncio.to_thread(
                    self.ia_module.object_detector.detect, frame
                )
                return objects or []
            return []
            
        except Exception as e:
            logger.error(f"Error en detección de objetos: {e}")
            return []
    
    async def _detect_emotions(self, frame: np.ndarray) -> List[Dict[str, Any]]:
        """Detecta emociones en el frame."""
        try:
            if hasattr(self.ia_module, 'emotion_recognizer') and self.ia_module.emotion_recognizer:
                emotions = await asyncio.to_thread(
                    self.ia_module.emotion_recognizer.detect, frame
                )
                return emotions or []
            return []
            
        except Exception as e:
            logger.error(f"Error en detección de emociones: {e}")
            return []
    
    def _update_performance_stats(self, processing_time: float):
        """Actualiza las estadísticas de rendimiento."""
        self.performance_stats["total_detections"] += 1
        
        # Calcular promedio móvil simple
        total = self.performance_stats["total_detections"]
        current_avg = self.performance_stats["avg_processing_time"]
        
        self.performance_stats["avg_processing_time"] = (
            (current_avg * (total - 1) + processing_time) / total
        )
        
        self.performance_stats["last_update"] = datetime.now().isoformat()
    
    async def start_video_stream(self):
        """Inicia el stream de video con detecciones."""
        if not self.is_initialized:
            raise Exception("Servicio de IA no inicializado")
        
        logger.info("Iniciando stream de video")
        # Implementar lógica de streaming
        
    async def stop_video_stream(self):
        """Detiene el stream de video."""
        logger.info("Deteniendo stream de video")
        # Implementar lógica para detener streaming

    async def detect_on_frame(self, frame: np.ndarray) -> Dict[str, Any]:
        """Ejecuta detecciones sobre un frame dado y retorna resultados."""
        if not self.is_initialized or frame is None:
            raise Exception("Servicio de IA no inicializado o frame inválido")
        start_time = time.time()
        try:
            faces, objects, emotions = await asyncio.gather(
                self._detect_faces(frame),
                self._detect_objects(frame),
                self._detect_emotions(frame),
                return_exceptions=True
            )
            if isinstance(faces, Exception):
                logger.warning(f"Error en detección facial: {faces}")
                faces = []
            if isinstance(objects, Exception):
                logger.warning(f"Error en detección de objetos: {objects}")
                objects = []
            if isinstance(emotions, Exception):
                logger.warning(f"Error en detección de emociones: {emotions}")
                emotions = []
            detection_results = {
                "timestamp": datetime.now().isoformat(),
                "frame_shape": frame.shape if frame is not None else None,
                "detections": {
                    "faces": faces,
                    "objects": objects,
                    "emotions": emotions
                },
                "processing_time": time.time() - start_time
            }
            self._update_performance_stats(detection_results["processing_time"])
            self.last_detection = detection_results["timestamp"]
            return detection_results
        except Exception as e:
            logger.error(f"Error en detect_on_frame: {e}")
            raise
    
    async def analyze_scene(self) -> Dict[str, Any]:
        """Análisis completo de la escena actual."""
        try:
            detections = await self.detect_all()
            
            # Análisis de contexto
            scene_analysis = {
                "timestamp": datetime.now().isoformat(),
                "object_count": len(detections["detections"]["objects"]),
                "face_count": len(detections["detections"]["faces"]),
                "emotion_summary": self._summarize_emotions(
                    detections["detections"]["emotions"]
                ),
                "scene_description": self._generate_scene_description(detections),
                "confidence_score": self._calculate_confidence(detections)
            }
            
            return scene_analysis
            
        except Exception as e:
            logger.error(f"Error en análisis de escena: {e}")
            raise
    
    def _summarize_emotions(self, emotions: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Genera un resumen de las emociones detectadas."""
        if not emotions:
            return {"dominant_emotion": "neutral", "emotion_count": 0}
        
        emotion_counts = {}
        for emotion_data in emotions:
            emotion = emotion_data.get("emotion", "unknown")
            emotion_counts[emotion] = emotion_counts.get(emotion, 0) + 1
        
        dominant_emotion = max(emotion_counts, key=emotion_counts.get) if emotion_counts else "neutral"
        
        return {
            "dominant_emotion": dominant_emotion,
            "emotion_count": len(emotions),
            "emotion_distribution": emotion_counts
        }
    
    def _generate_scene_description(self, detections: Dict[str, Any]) -> str:
        """Genera una descripción textual de la escena."""
        objects = detections["detections"]["objects"]
        faces = detections["detections"]["faces"]
        emotions = detections["detections"]["emotions"]
        
        description_parts = []
        
        if faces:
            face_count = len(faces)
            description_parts.append(f"{face_count} persona{'s' if face_count > 1 else ''}")
        
        if objects:
            object_types = set(obj.get("class", "objeto") for obj in objects)
            if object_types:
                description_parts.append(f"objetos detectados: {', '.join(list(object_types)[:3])}")
        
        if emotions:
            emotion_summary = self._summarize_emotions(emotions)
            dominant = emotion_summary.get("dominant_emotion")
            if dominant != "neutral":
                description_parts.append(f"emoción predominante: {dominant}")
        
        if description_parts:
            return "Escena: " + ", ".join(description_parts)
        else:
            return "Escena: sin detecciones significativas"
    
    def _calculate_confidence(self, detections: Dict[str, Any]) -> float:
        """Calcula un score de confianza general."""
        all_detections = (
            detections["detections"]["faces"] +
            detections["detections"]["objects"] +
            detections["detections"]["emotions"]
        )
        
        if not all_detections:
            return 0.0
        
        confidences = [
            detection.get("confidence", 0.0) 
            for detection in all_detections 
            if "confidence" in detection
        ]
        
        return sum(confidences) / len(confidences) if confidences else 0.0
    
    async def cleanup(self):
        """Limpia recursos del servicio."""
        try:
            if self.ia_module:
                # Implementar cleanup específico del módulo IA
                pass
            
            logger.info("Servicio de IA limpiado correctamente")
            
        except Exception as e:
            logger.error(f"Error en cleanup de IA: {e}")


# Instancia global del servicio (singleton)
_ia_service_instance = None

def get_ia_service() -> IAService:
    """Obtiene la instancia singleton del servicio de IA."""
    global _ia_service_instance
    if _ia_service_instance is None:
        _ia_service_instance = IAService()
    return _ia_service_instance

def set_ia_service_instance(instance: IAService) -> None:
    """Permite fijar explícitamente el singleton del servicio IA."""
    global _ia_service_instance
    _ia_service_instance = instance
