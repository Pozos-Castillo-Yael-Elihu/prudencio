import logging
import cv2
import numpy as np

logger = logging.getLogger("PrudencioIA.EmotionRecognizer")

class EmotionRecognizer:
    """
    MODELO DE RECONOCIMIENTO DE EMOCIONES
    =====================================
    
    Implementa análisis de expresiones faciales.
    Utiliza una arquitectura 'fer' (Facial Expression Recognition) si está disponible,
    o heurísticas básicas para simulación.
    """
    
    def __init__(self, simulation=False):
        self.simulation = simulation
        self.detector = None
        self.emotions_map = {0: 'Angry', 1: 'Disgust', 2: 'Fear', 3: 'Happy', 4: 'Sad', 5: 'Surprise', 6: 'Neutral'}
        
        try:
            from fer import FER
            self.detector = FER(mtcnn=True) # Usar MTCNN es más preciso pero lento. 
            # Si se quiere velocidad, mtcnn=False usa Haar Cascades.
            logger.info("Librería FER cargada correctamente")
        except ImportError:
            logger.warning("Librería FER no encontrada. Análisis emocional desactivado.")
            self.detector = None

    def detect(self, frame, faces_data):
        """
        Analiza emociones en las caras detectadas.
        
        Args:
            frame: Imagen completa BGR
            faces_data: Lista de caras detectadas por FaceRecognizer (para optimización)
                        [{'box': [top, right, bottom, left], ...}]
        
        Returns:
            List[Dict]: [{'label': 'happy', 'confidence': 0.9, 'box': [...]}]
        """
        results = []
        
        if frame is None:
            return results
            
        # Si estamos en simulación, devolvemos emociones aleatorias para testing
        if self.simulation:
            import random
            for face in faces_data:
                results.append({
                    "label": random.choice(list(self.emotions_map.values())),
                    "confidence": random.uniform(0.6, 0.99),
                    "box": face.get('box', [])
                })
            return results

        if self.detector is None:
            return []
            
        try:
            # FER espera RGB
            rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            
            # Usar el detector FER
            # detect_emotions devuelve una lista de dicts: [{'box': (x, y, w, h), 'emotions': {'angry': 0.1, ...}}]
            analysis = self.detector.detect_emotions(rgb_frame)
            
            for face in analysis:
                # Obtener emoción dominante
                emotions = face['emotions']
                dominant_emotion = max(emotions, key=emotions.get)
                score = emotions[dominant_emotion]
                
                # Convertir box (x,y,w,h) a formato deseado si es necesario, 
                # o mantener compatibilidad. FaceRecognizer usa [top, right, bottom, left].
                # Aquí FER devuelve (x, y, w, h). 
                (x, y, w, h) = face['box']
                
                # Transformar a [top, right, bottom, left] para consistencia con face_rec
                box_trbl = [y, x + w, y + h, x]
                
                results.append({
                    "label": dominant_emotion,
                    "confidence": score,
                    "box": box_trbl
                })
                
        except Exception as e:
            logger.error(f"Error en análisis emocional: {e}")
            
        return results
