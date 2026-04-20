import cv2
import numpy as np
import logging
import os

logger = logging.getLogger("PrudencioIA.ObjectDetector")

class ObjectDetector:
    """
    MODELO DE DETECCIÓN DE OBJETOS
    ==============================
    
    Implementa la detección de objetos utilizando OpenCV DNN module.
    Soporta modelos MobileNet SSD y YOLO (si están configurados).
    Diseñado para funcionar en CPU de manera eficiente.
    """
    
    def __init__(self, device="cpu", model_path="models/data"):
        self.net = None
        self.classes = []
        self.confidence_threshold = 0.5
        
        # Lista de clases COCO estándar para MobileNet SSD
        self.classes = [ "background", "aeroplane", "bicycle", "bird", "boat",
                        "bottle", "bus", "car", "cat", "chair", "cow", "diningtable",
                        "dog", "horse", "motorbike", "person", "pottedplant",
                        "sheep", "sofa", "train", "tvmonitor" ]
        
        # Intentar buscar archivos de modelo por defecto (MobileNet SSD)
        # Rutas comunes donde podrían estar los pesos
        prototxt = os.path.join(model_path, "MobileNetSSD_deploy.prototxt")
        model = os.path.join(model_path, "MobileNetSSD_deploy.caffemodel")
        
        # Si no existen en ruta relativa, intentar rutas de sistema o placeholders
        if not os.path.exists(prototxt) or not os.path.exists(model):
            logger.warning(f"Archivos de modelo DNN no encontrados en {model_path}. Detección de objetos deshabilitada.")
            self.net = None
        else:
            try:
                self.net = cv2.dnn.readNetFromCaffe(prototxt, model)
                logger.info("Modelo MobileNet SSD cargado correctamente")
                
                if device == "cuda":
                    self.net.setPreferableBackend(cv2.dnn.DNN_BACKEND_CUDA)
                    self.net.setPreferableTarget(cv2.dnn.DNN_TARGET_CUDA)
                else:
                    self.net.setPreferableBackend(cv2.dnn.DNN_BACKEND_OPENCV)
                    self.net.setPreferableTarget(cv2.dnn.DNN_TARGET_CPU)
                    
            except Exception as e:
                logger.error(f"Error cargando red neuronal: {e}")
                self.net = None

    def detect(self, frame):
        """
        Detecta objetos en el frame.
        
        Returns:
            List[Dict]: {'label': str, 'box': [x, y, w, h], 'confidence': float}
        """
        results = []
        
        if self.net is None or frame is None:
            return results
            
        try:
            (h, w) = frame.shape[:2]
            # Preprocesamiento para MobileNet SSD (300x300, normalización media)
            blob = cv2.dnn.blobFromImage(cv2.resize(frame, (300, 300)), 0.007843, (300, 300), 127.5)
            
            self.net.setInput(blob)
            detections = self.net.forward()
            
            # Loop sobre detecciones
            for i in range(detections.shape[2]):
                confidence = detections[0, 0, i, 2]
                
                if confidence > self.confidence_threshold:
                    idx = int(detections[0, 0, i, 1])
                    
                    if idx < len(self.classes):
                        label = self.classes[idx]
                        
                        # Coordenadas normalizadas [0,1] -> píxeles
                        box = detections[0, 0, i, 3:7] * np.array([w, h, w, h])
                        (startX, startY, endX, endY) = box.astype("int")
                        
                        # Validar límites
                        startX = max(0, startX)
                        startY = max(0, startY)
                        endX = min(w, endX)
                        endY = min(h, endY)
                        
                        results.append({
                            "label": label,
                            "box": [startX, startY, endX - startX, endY - startY], # x, y, w, h
                            "confidence": float(confidence)
                        })
                        
        except Exception as e:
            logger.error(f"Error durante inferencia de objetos: {e}")
            
        return results
