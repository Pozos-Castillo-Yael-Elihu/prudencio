import cv2
import numpy as np
import logging
import os

logger = logging.getLogger("PrudencioIA.FaceRecognizer")

class FaceRecognizer:
    """
    MODELO DE RECONOCIMIENTO FACIAL
    ===============================
    
    Implementa la detección y reconocimiento de rostros utilizando
    la librería `face_recognition` (basada en dlib) o Haar Cascades
    como fallback.
    """
    
    def __init__(self, simulation=False, known_faces_dir="data/faces"):
        self.simulation = simulation
        self.known_face_encodings = []
        self.known_face_names = []
        self._library_available = False
        
        self.face_recognition = None
        
        # Intentar cargar face_recognition (dlib)
        try:
            import face_recognition
            self.face_recognition = face_recognition
            self._library_available = True
            logger.info("Librería face_recognition cargada correctamente")
            
            # Cargar caras conocidas si existen
            if not simulation and os.path.exists(known_faces_dir):
                self._load_known_faces(known_faces_dir)
                
        except ImportError:
            logger.warning("Librería face_recognition no encontrada. Usando modo degradado (solo detección OpenCV).")
            # Cargar Haar Cascade para detección básica
            self.face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')

    def _load_known_faces(self, dirname):
        """Carga imágenes de referencias para reconocimiento."""
        logger.info(f"Cargando referencias faciales desde {dirname}")
        # Implementación simplificada
        # En producción, esto iteraría sobre archivos .jpg
        pass

    def detect(self, frame):
        """
        Detecta y reconoce caras en el frame.
        
        Returns:
            List[Dict]: Lista de caras {'box': [top, right, bottom, left], 'name': str, 'confidence': float}
        """
        results = []
        
        if frame is None:
            return results

        # 1. MODO SIMULACIÓN o FALLBACK SIN LIBRERÍA
        if self.simulation or not self._library_available:
            return self._detect_opencv(frame)

        # 2. MODO REAL CON FACE_RECOGNITION
        try:
            # Convertir BGR (OpenCV) a RGB (face_recognition)
            rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            
            # Detectar caras (bounding boxes)
            # model="hog" es más rápido en CPU, "cnn" es mejor con GPU
            face_locations = self.face_recognition.face_locations(rgb_frame, model="hog")
            
            if not face_locations:
                return []

            # Si hay caras conocidas cargadas, intentar reconocer
            if self.known_face_encodings:
                face_encodings = self.face_recognition.face_encodings(rgb_frame, face_locations)
                
                for (top, right, bottom, left), face_encoding in zip(face_locations, face_encodings):
                    matches = self.face_recognition.compare_faces(self.known_face_encodings, face_encoding)
                    name = "Unknown"
                    distance = 1.0

                    if True in matches:
                        first_match_index = matches.index(True)
                        name = self.known_face_names[first_match_index]
                        # Calcular confianza basada en distancia euclidiana
                        face_distances = self.face_recognition.face_distance(self.known_face_encodings, face_encoding)
                        distance = face_distances[first_match_index]
                    
                    results.append({
                        "box": [top, right, bottom, left],
                        "name": name,
                        "confidence": 1.0 - distance
                    })
            else:
                # Solo detección
                for (top, right, bottom, left) in face_locations:
                    results.append({
                        "box": [top, right, bottom, left],
                        "name": "Unknown",
                        "confidence": 1.0
                    })
                    
        except Exception as e:
            logger.error(f"Error procesando frame en face_recognition: {e}")
            
        return results

    def _detect_opencv(self, frame):
        """Fallback usando Haar Cascades de OpenCV."""
        results = []
        try:
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            # Detectar caras
            faces = self.face_cascade.detectMultiScale(
                gray, 
                scaleFactor=1.1, 
                minNeighbors=5, 
                minSize=(30, 30)
            )
            
            for (x, y, w, h) in faces:
                # Convertir formato [x, y, w, h] a [top, right, bottom, left]
                results.append({
                    "box": [y, x + w, y + h, x],
                    "name": "Simulated/Detected",
                    "confidence": 0.8
                })
        except Exception:
            pass
            
        return results
