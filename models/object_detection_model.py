"""
PRUDENCIO ROBOT - MODELO DE DETECCIÓN DE OBJETOS AVANZADO
=========================================================

Implementación completa del sistema de detección de objetos usando:
- YOLOv5/YOLOv8 para detección en tiempo real
- TensorFlow/TensorFlow Lite para modelos optimizados
- OpenCV para procesamiento de imágenes
- Sistema de filtrado y clasificación avanzado

OBJETOS DETECTABLES:
- Personas y animales
- Vehículos (coche, camión, bicicleta, motocicleta)
- Objetos comunes (silla, mesa, teléfono, laptop)
- Obstáculos y señalizaciones
- Objetos personalizados entrenados

CARACTERÍSTICAS:
- Detección multi-clase en tiempo real
- Filtrado por confianza y área
- Tracking de objetos entre frames
- Métricas de rendimiento
- Modo simulación para testing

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
from collections import defaultdict
import time

# Suprimir warnings
warnings.filterwarnings('ignore')
os.environ['TF_CPP_MIN_LOG_LEVEL'] = '3'

try:
    import tensorflow as tf
    TENSORFLOW_AVAILABLE = True
except ImportError:
    TENSORFLOW_AVAILABLE = False
    print("[ObjectDetectionModel] TensorFlow no disponible")

try:
    import torch
    import torchvision
    TORCH_AVAILABLE = True
except ImportError:
    TORCH_AVAILABLE = False
    print("[ObjectDetectionModel] PyTorch no disponible")

try:
    # Intentar importar YOLOv5
    import yolov5
    YOLOV5_AVAILABLE = True
except ImportError:
    YOLOV5_AVAILABLE = False
    print("[ObjectDetectionModel] YOLOv5 no disponible")

# Configurar logging
logger = logging.getLogger(__name__)

class COCOLabels:
    """Etiquetas estándar de COCO dataset."""
    
    LABELS = {
        0: 'person', 1: 'bicycle', 2: 'car', 3: 'motorcycle', 4: 'airplane',
        5: 'bus', 6: 'train', 7: 'truck', 8: 'boat', 9: 'traffic light',
        10: 'fire hydrant', 11: 'stop sign', 12: 'parking meter', 13: 'bench',
        14: 'bird', 15: 'cat', 16: 'dog', 17: 'horse', 18: 'sheep', 19: 'cow',
        20: 'elephant', 21: 'bear', 22: 'zebra', 23: 'giraffe', 24: 'backpack',
        25: 'umbrella', 26: 'handbag', 27: 'tie', 28: 'suitcase', 29: 'frisbee',
        30: 'skis', 31: 'snowboard', 32: 'sports ball', 33: 'kite',
        34: 'baseball bat', 35: 'baseball glove', 36: 'skateboard',
        37: 'surfboard', 38: 'tennis racket', 39: 'bottle', 40: 'wine glass',
        41: 'cup', 42: 'fork', 43: 'knife', 44: 'spoon', 45: 'bowl',
        46: 'banana', 47: 'apple', 48: 'sandwich', 49: 'orange', 50: 'broccoli',
        51: 'carrot', 52: 'hot dog', 53: 'pizza', 54: 'donut', 55: 'cake',
        56: 'chair', 57: 'couch', 58: 'potted plant', 59: 'bed',
        60: 'dining table', 61: 'toilet', 62: 'tv', 63: 'laptop', 64: 'mouse',
        65: 'remote', 66: 'keyboard', 67: 'cell phone', 68: 'microwave',
        69: 'oven', 70: 'toaster', 71: 'sink', 72: 'refrigerator', 73: 'book',
        74: 'clock', 75: 'vase', 76: 'scissors', 77: 'teddy bear',
        78: 'hair drier', 79: 'toothbrush'
    }
    
    # Traducción al español
    LABELS_ES = {
        0: 'persona', 1: 'bicicleta', 2: 'coche', 3: 'motocicleta', 4: 'avión',
        5: 'autobús', 6: 'tren', 7: 'camión', 8: 'barco', 9: 'semáforo',
        10: 'hidrante', 11: 'señal stop', 12: 'parquímetro', 13: 'banco',
        14: 'pájaro', 15: 'gato', 16: 'perro', 17: 'caballo', 18: 'oveja',
        19: 'vaca', 20: 'elefante', 21: 'oso', 22: 'cebra', 23: 'jirafa',
        24: 'mochila', 25: 'paraguas', 26: 'bolso', 27: 'corbata',
        28: 'maleta', 29: 'frisbee', 30: 'esquís', 31: 'snowboard',
        32: 'pelota', 33: 'cometa', 34: 'bate', 35: 'guante', 36: 'patineta',
        37: 'tabla surf', 38: 'raqueta', 39: 'botella', 40: 'copa',
        41: 'taza', 42: 'tenedor', 43: 'cuchillo', 44: 'cuchara', 45: 'bowl',
        46: 'plátano', 47: 'manzana', 48: 'sandwich', 49: 'naranja',
        50: 'brócoli', 51: 'zanahoria', 52: 'hot dog', 53: 'pizza',
        54: 'dona', 55: 'pastel', 56: 'silla', 57: 'sofá', 58: 'planta',
        59: 'cama', 60: 'mesa', 61: 'inodoro', 62: 'tv', 63: 'laptop',
        64: 'ratón', 65: 'control', 66: 'teclado', 67: 'teléfono',
        68: 'microondas', 69: 'horno', 70: 'tostadora', 71: 'lavabo',
        72: 'refrigerador', 73: 'libro', 74: 'reloj', 75: 'florero',
        76: 'tijeras', 77: 'osito', 78: 'secadora', 79: 'cepillo'
    }
    
    # Categorías importantes para navegación del robot
    NAVIGATION_OBJECTS = {
        'obstacles': [0, 56, 57, 58, 59, 60],  # persona, silla, sofá, planta, cama, mesa
        'vehicles': [1, 2, 3, 5, 7],  # bicicleta, coche, motocicleta, autobús, camión
        'signals': [9, 11],  # semáforo, señal stop
        'animals': [14, 15, 16, 17, 18, 19]  # animales diversos
    }

class ObjectTracker:
    """Seguimiento simple de objetos entre frames."""
    
    def __init__(self, max_age: int = 10, min_hits: int = 3):
        self.max_age = max_age
        self.min_hits = min_hits
        self.trackers = {}
        self.next_id = 0
    
    def update(self, detections: List[Dict]) -> List[Dict]:
        """
        Actualiza el tracking con nuevas detecciones.
        
        Args:
            detections: Lista de detecciones actuales
            
        Returns:
            Lista de detecciones con IDs de tracking
        """
        # Implementación simple basada en overlapping de bounding boxes
        tracked_detections = []
        
        for detection in detections:
            best_match_id = None
            best_overlap = 0
            
            # Buscar mejor match con trackers existentes
            for tracker_id, tracker_info in self.trackers.items():
                overlap = self._calculate_overlap(
                    detection['box'], 
                    tracker_info['last_box']
                )
                
                if overlap > best_overlap and overlap > 0.3:
                    best_overlap = overlap
                    best_match_id = tracker_id
            
            if best_match_id:
                # Actualizar tracker existente
                self.trackers[best_match_id]['last_box'] = detection['box']
                self.trackers[best_match_id]['age'] = 0
                self.trackers[best_match_id]['hits'] += 1
                detection['track_id'] = best_match_id
            else:
                # Crear nuevo tracker
                self.trackers[self.next_id] = {
                    'last_box': detection['box'],
                    'age': 0,
                    'hits': 1
                }
                detection['track_id'] = self.next_id
                self.next_id += 1
            
            tracked_detections.append(detection)
        
        # Envejecer trackers no actualizados
        to_remove = []
        for tracker_id, tracker_info in self.trackers.items():
            tracker_info['age'] += 1
            if tracker_info['age'] > self.max_age:
                to_remove.append(tracker_id)
        
        for tracker_id in to_remove:
            del self.trackers[tracker_id]
        
        return tracked_detections
    
    def _calculate_overlap(self, box1: List[int], box2: List[int]) -> float:
        """Calcula overlap entre dos bounding boxes."""
        x1, y1, w1, h1 = box1
        x2, y2, w2, h2 = box2
        
        # Calcular intersección
        x_overlap = max(0, min(x1 + w1, x2 + w2) - max(x1, x2))
        y_overlap = max(0, min(y1 + h1, y2 + h2) - max(y1, y2))
        intersection = x_overlap * y_overlap
        
        # Calcular unión
        area1 = w1 * h1
        area2 = w2 * h2
        union = area1 + area2 - intersection
        
        return intersection / union if union > 0 else 0

class ObjectDetectionModel:
    """Modelo avanzado de detección de objetos."""
    
    def __init__(self,
                 model_type: str = "yolov5",
                 model_path: Optional[str] = None,
                 confidence_threshold: float = 0.5,
                 nms_threshold: float = 0.4,
                 max_detections: int = 100,
                 use_gpu: bool = True,
                 simulation: bool = False):
        """
        Inicializa el modelo de detección de objetos.
        
        Args:
            model_type: Tipo de modelo ("yolov5", "tensorflow", "custom")
            model_path: Ruta al modelo personalizado
            confidence_threshold: Umbral de confianza mínimo
            nms_threshold: Umbral para Non-Maximum Suppression
            max_detections: Máximo número de detecciones por frame
            use_gpu: Si usar GPU para inferencia
            simulation: Modo simulación
        """
        self.simulation = simulation
        self.model_type = model_type
        self.confidence_threshold = confidence_threshold
        self.nms_threshold = nms_threshold
        self.max_detections = max_detections
        
        # Configurar device
        self.device = "cuda" if use_gpu and torch.cuda.is_available() else "cpu"
        if self.simulation:
            self.device = "cpu"
        
        # Labels
        self.labels = COCOLabels.LABELS
        self.labels_es = COCOLabels.LABELS_ES
        
        # Modelo
        self.model = None
        self.interpreter = None
        
        # Tracker
        self.tracker = ObjectTracker()
        
        # Estadísticas
        self.detection_stats = {
            'total_frames': 0,
            'total_detections': 0,
            'objects_by_class': defaultdict(int),
            'average_inference_time': 0.0
        }
        
        # ThreadPool para operaciones asíncronas
        self.executor = ThreadPoolExecutor(max_workers=2)
        
        # Inicializar modelo
        self._initialize_model(model_path)
        
        logger.info(f"ObjectDetectionModel inicializado - Tipo: {model_type}, Device: {self.device}")
    
    def _initialize_model(self, model_path: Optional[str]):
        """Inicializa el modelo según el tipo especificado."""
        try:
            if self.simulation:
                logger.info("Modo simulación activado")
                return
            
            if self.model_type == "yolov5" and TORCH_AVAILABLE:
                self._initialize_yolov5(model_path)
            elif self.model_type == "tensorflow" and TENSORFLOW_AVAILABLE:
                self._initialize_tensorflow(model_path)
            else:
                logger.warning(f"Tipo de modelo {self.model_type} no disponible, usando simulación")
                self.simulation = True
                
        except Exception as e:
            logger.error(f"Error inicializando modelo: {e}")
            self.simulation = True
    
    def _initialize_yolov5(self, model_path: Optional[str]):
        """Inicializa YOLOv5."""
        try:
            if model_path and os.path.exists(model_path):
                # Cargar modelo personalizado
                self.model = torch.hub.load('ultralytics/yolov5', 'custom', path=model_path)
            else:
                # Cargar modelo preentrenado
                self.model = torch.hub.load('ultralytics/yolov5', 'yolov5s', pretrained=True)
            
            self.model.to(self.device)
            self.model.eval()
            
            # Configurar parámetros
            self.model.conf = self.confidence_threshold
            self.model.iou = self.nms_threshold
            self.model.max_det = self.max_detections
            
            logger.info("YOLOv5 inicializado exitosamente")
            
        except Exception as e:
            logger.error(f"Error inicializando YOLOv5: {e}")
            raise
    
    def _initialize_tensorflow(self, model_path: Optional[str]):
        """Inicializa TensorFlow Lite."""
        try:
            if not model_path or not os.path.exists(model_path):
                logger.error("Modelo TensorFlow no encontrado")
                raise FileNotFoundError("Modelo TensorFlow requerido")
            
            self.interpreter = tf.lite.Interpreter(model_path=model_path)
            self.interpreter.allocate_tensors()
            
            logger.info("TensorFlow Lite inicializado exitosamente")
            
        except Exception as e:
            logger.error(f"Error inicializando TensorFlow: {e}")
            raise
    
    async def detect_objects_async(self, frame: np.ndarray) -> List[Dict]:
        """
        Detecta objetos de forma asíncrona.
        
        Args:
            frame: Imagen BGR de entrada
            
        Returns:
            Lista de detecciones
        """
        loop = asyncio.get_event_loop()
        result = await loop.run_in_executor(
            self.executor,
            self.detect_objects,
            frame
        )
        return result
    
    def detect_objects(self, 
                      frame: np.ndarray,
                      track_objects: bool = False,
                      filter_classes: Optional[List[str]] = None) -> List[Dict]:
        """
        Detecta objetos en una imagen.
        
        Args:
            frame: Imagen BGR de entrada
            track_objects: Si activar tracking de objetos
            filter_classes: Lista de clases a filtrar (opcional)
            
        Returns:
            Lista de detecciones con información detallada
        """
        if frame is None:
            logger.warning("Frame vacío recibido")
            return []
        
        start_time = time.time()
        
        try:
            if self.simulation:
                detections = self._get_simulation_detections()
            elif self.model_type == "yolov5" and self.model is not None:
                detections = self._detect_with_yolov5(frame)
            elif self.model_type == "tensorflow" and self.interpreter is not None:
                detections = self._detect_with_tensorflow(frame)
            else:
                logger.warning("No hay modelo disponible, usando simulación")
                detections = self._get_simulation_detections()
            
            # Filtrar por clases si se especifica
            if filter_classes:
                detections = [d for d in detections if d['label'] in filter_classes]
            
            # Tracking si está activado
            if track_objects:
                detections = self.tracker.update(detections)
            
            # Actualizar estadísticas
            self._update_stats(detections, time.time() - start_time)
            
            return detections
            
        except Exception as e:
            logger.error(f"Error en detección de objetos: {e}")
            return []
    
    def _detect_with_yolov5(self, frame: np.ndarray) -> List[Dict]:
        """Detección usando YOLOv5."""
        try:
            # Convertir BGR a RGB
            rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            
            # Inferencia
            results = self.model(rgb_frame)
            
            # Procesar resultados
            detections = []
            
            for *xyxy, conf, cls in results.xyxy[0].cpu().numpy():
                if conf >= self.confidence_threshold:
                    # Coordenadas
                    x1, y1, x2, y2 = map(int, xyxy)
                    w, h = x2 - x1, y2 - y1
                    
                    # Información de la clase
                    class_id = int(cls)
                    label_en = self.model.names[class_id]
                    label_es = self.labels_es.get(class_id, label_en)
                    
                    # Calcular área y centro
                    area = w * h
                    center = (x1 + w // 2, y1 + h // 2)
                    
                    detection = {
                        'label': label_en,
                        'label_es': label_es,
                        'class_id': class_id,
                        'confidence': float(conf),
                        'box': [x1, y1, w, h],
                        'center': center,
                        'area': area,
                        'method': 'YOLOv5',
                        'frame_shape': frame.shape
                    }
                    
                    detections.append(detection)
            
            return detections
            
        except Exception as e:
            logger.error(f"Error con YOLOv5: {e}")
            return []
    
    def _detect_with_tensorflow(self, frame: np.ndarray) -> List[Dict]:
        """Detección usando TensorFlow Lite."""
        try:
            # Obtener detalles del modelo
            input_details = self.interpreter.get_input_details()
            output_details = self.interpreter.get_output_details()
            
            # Preprocesar imagen
            input_shape = input_details[0]['shape']
            height, width = input_shape[1], input_shape[2]
            
            resized_frame = cv2.resize(frame, (width, height))
            input_data = np.expand_dims(resized_frame, axis=0).astype(np.float32)
            
            # Normalizar si es necesario
            if input_details[0]['dtype'] == np.uint8:
                input_data = input_data.astype(np.uint8)
            else:
                input_data = input_data / 255.0
            
            # Inferencia
            self.interpreter.set_tensor(input_details[0]['index'], input_data)
            self.interpreter.invoke()
            
            # Obtener resultados
            boxes = self.interpreter.get_tensor(output_details[0]['index'])[0]
            classes = self.interpreter.get_tensor(output_details[1]['index'])[0]
            scores = self.interpreter.get_tensor(output_details[2]['index'])[0]
            
            # Procesar detecciones
            detections = []
            h, w, _ = frame.shape
            
            for i in range(len(scores)):
                if scores[i] >= self.confidence_threshold:
                    # Convertir coordenadas normalizadas a píxeles
                    ymin, xmin, ymax, xmax = boxes[i]
                    x1 = int(xmin * w)
                    y1 = int(ymin * h)
                    x2 = int(xmax * w)
                    y2 = int(ymax * h)
                    
                    box_w, box_h = x2 - x1, y2 - y1
                    area = box_w * box_h
                    center = (x1 + box_w // 2, y1 + box_h // 2)
                    
                    # Información de clase
                    class_id = int(classes[i])
                    label_en = self.labels.get(class_id, f'class_{class_id}')
                    label_es = self.labels_es.get(class_id, label_en)
                    
                    detection = {
                        'label': label_en,
                        'label_es': label_es,
                        'class_id': class_id,
                        'confidence': float(scores[i]),
                        'box': [x1, y1, box_w, box_h],
                        'center': center,
                        'area': area,
                        'method': 'TensorFlow Lite',
                        'frame_shape': frame.shape
                    }
                    
                    detections.append(detection)
            
            return detections
            
        except Exception as e:
            logger.error(f"Error con TensorFlow: {e}")
            return []
    
    def _get_simulation_detections(self) -> List[Dict]:
        """Genera detecciones simuladas para testing."""
        simulated_objects = [
            {'label': 'person', 'label_es': 'persona', 'class_id': 0},
            {'label': 'car', 'label_es': 'coche', 'class_id': 2},
            {'label': 'chair', 'label_es': 'silla', 'class_id': 56},
            {'label': 'bottle', 'label_es': 'botella', 'class_id': 39}
        ]
        
        num_objects = np.random.randint(1, 4)
        detections = []
        
        for i in range(num_objects):
            obj = np.random.choice(simulated_objects)
            
            # Coordenadas aleatorias
            x = np.random.randint(50, 400)
            y = np.random.randint(50, 300)
            w = np.random.randint(60, 120)
            h = np.random.randint(60, 120)
            
            detection = {
                'label': obj['label'],
                'label_es': obj['label_es'],
                'class_id': obj['class_id'],
                'confidence': np.random.uniform(0.7, 0.95),
                'box': [x, y, w, h],
                'center': (x + w // 2, y + h // 2),
                'area': w * h,
                'method': 'Simulation',
                'frame_shape': (480, 640, 3)
            }
            
            detections.append(detection)
        
        return detections
    
    def _update_stats(self, detections: List[Dict], inference_time: float):
        """Actualiza estadísticas de detección."""
        self.detection_stats['total_frames'] += 1
        self.detection_stats['total_detections'] += len(detections)
        
        # Actualizar tiempo promedio de inferencia
        prev_avg = self.detection_stats['average_inference_time']
        frame_count = self.detection_stats['total_frames']
        self.detection_stats['average_inference_time'] = (
            (prev_avg * (frame_count - 1) + inference_time) / frame_count
        )
        
        # Contar objetos por clase
        for detection in detections:
            label = detection.get('label', 'unknown')
            self.detection_stats['objects_by_class'][label] += 1
    
    def get_detection_stats(self) -> Dict:
        """Obtiene estadísticas de detección."""
        stats = dict(self.detection_stats)
        stats['objects_by_class'] = dict(stats['objects_by_class'])
        
        if stats['total_frames'] > 0:
            stats['average_detections_per_frame'] = (
                stats['total_detections'] / stats['total_frames']
            )
        
        return stats
    
    def filter_navigation_objects(self, detections: List[Dict]) -> Dict[str, List[Dict]]:
        """
        Filtra objetos relevantes para navegación del robot.
        
        Args:
            detections: Lista de detecciones
            
        Returns:
            Dict con objetos categorizados para navegación
        """
        navigation_objects = {
            'obstacles': [],
            'vehicles': [],
            'signals': [],
            'animals': [],
            'other': []
        }
        
        for detection in detections:
            class_id = detection.get('class_id', -1)
            
            # Categorizar según clase
            if class_id in COCOLabels.NAVIGATION_OBJECTS['obstacles']:
                navigation_objects['obstacles'].append(detection)
            elif class_id in COCOLabels.NAVIGATION_OBJECTS['vehicles']:
                navigation_objects['vehicles'].append(detection)
            elif class_id in COCOLabels.NAVIGATION_OBJECTS['signals']:
                navigation_objects['signals'].append(detection)
            elif class_id in COCOLabels.NAVIGATION_OBJECTS['animals']:
                navigation_objects['animals'].append(detection)
            else:
                navigation_objects['other'].append(detection)
        
        return navigation_objects
    
    def reset_stats(self):
        """Resetea las estadísticas."""
        self.detection_stats = {
            'total_frames': 0,
            'total_detections': 0,
            'objects_by_class': defaultdict(int),
            'average_inference_time': 0.0
        }
    
    def __del__(self):
        """Cleanup al destruir el objeto."""
        if hasattr(self, 'executor'):
            self.executor.shutdown(wait=False)

# =============================================================================
# CLASES DE COMPATIBILIDAD Y FACTORY
# =============================================================================

class ObjectDetector:
    """Clase de compatibilidad con la interfaz anterior."""
    
    def __init__(self, 
                 simulation: bool = False, 
                 model_path: Optional[str] = None,
                 label_map: Optional[Dict] = None,
                 device: str = "cpu"):
        """
        Inicializa el detector de objetos.
        
        Args:
            simulation: Modo simulación
            model_path: Ruta al modelo (opcional)
            label_map: Mapeo de etiquetas (opcional)
            device: Dispositivo a usar
        """
        self.simulation = simulation
        
        # Configuración para compatibilidad
        config = {
            'model_type': 'yolov5' if not model_path else 'tensorflow',
            'model_path': model_path,
            'simulation': simulation,
            'use_gpu': device != "cpu"
        }
        
        self.model = ObjectDetectionModel(**config)
    
    def detect(self, frame: np.ndarray) -> List[Dict]:
        """
        Detecta objetos en un frame.
        
        Args:
            frame: Imagen BGR de entrada
            
        Returns:
            Lista de detecciones en formato compatible
        """
        detections = self.model.detect_objects(frame)
        
        # Convertir al formato anterior para compatibilidad
        compatible_results = []
        for detection in detections:
            compatible_result = {
                "box": detection["box"],
                "label": detection["label"],
                "score": detection["confidence"]
            }
            compatible_results.append(compatible_result)
        
        return compatible_results

class ObjectDetectionFactory:
    """Factory para crear instancias del detector de objetos."""
    
    @staticmethod
    def create_detector(config: Dict = None) -> ObjectDetectionModel:
        """
        Crea una instancia del detector con configuración específica.
        
        Args:
            config: Diccionario de configuración
            
        Returns:
            Instancia de ObjectDetectionModel
        """
        if config is None:
            config = {}
        
        return ObjectDetectionModel(
            model_type=config.get('model_type', 'yolov5'),
            model_path=config.get('model_path'),
            confidence_threshold=config.get('confidence_threshold', 0.5),
            nms_threshold=config.get('nms_threshold', 0.4),
            max_detections=config.get('max_detections', 100),
            use_gpu=config.get('use_gpu', True),
            simulation=config.get('simulation', False)
        )

# =============================================================================
# FUNCIONES DE UTILIDAD
# =============================================================================

def detect_objects(frame: np.ndarray,
                   simulation: bool = False,
                   model_path: Optional[str] = None,
                   label_map: Optional[Dict] = None,
                   config: Dict = None) -> List[Dict]:
    """
    Detecta objetos en una imagen BGR y retorna resultados detallados.
    
    Args:
        frame: Imagen BGR de entrada
        simulation: Modo simulación
        model_path: Ruta al modelo (opcional)
        label_map: Mapeo de etiquetas (opcional, para compatibilidad)
        config: Configuración adicional
        
    Returns:
        Lista de dicts con información de detecciones
    """
    if config is None:
        config = {
            'simulation': simulation,
            'model_path': model_path
        }
    
    detector = ObjectDetectionFactory.create_detector(config)
    return detector.detect_objects(frame)

async def detect_objects_async(frame: np.ndarray,
                              simulation: bool = False,
                              model_path: Optional[str] = None,
                              config: Dict = None) -> List[Dict]:
    """
    Versión asíncrona de detect_objects.
    
    Args:
        frame: Imagen BGR de entrada
        simulation: Modo simulación
        model_path: Ruta al modelo (opcional)
        config: Configuración adicional
        
    Returns:
        Lista de dicts con información de detecciones
    """
    if config is None:
        config = {
            'simulation': simulation,
            'model_path': model_path
        }
    
    detector = ObjectDetectionFactory.create_detector(config)
    return await detector.detect_objects_async(frame)

def load_coco_labels(labels_file: str = "data/coco_labels.txt") -> Dict[int, str]:
    """
    Carga etiquetas COCO desde archivo.
    
    Args:
        labels_file: Ruta al archivo de etiquetas
        
    Returns:
        Diccionario con mapeo id -> etiqueta
    """
    labels = {}
    try:
        if os.path.exists(labels_file):
            with open(labels_file, 'r', encoding='utf-8') as f:
                for i, line in enumerate(f.readlines()):
                    labels[i] = line.strip()
        else:
            # Usar etiquetas por defecto
            labels = COCOLabels.LABELS
            
    except Exception as e:
        logger.warning(f"Error cargando etiquetas: {e}, usando por defecto")
        labels = COCOLabels.LABELS
    
    return labels

# =============================================================================
# UTILIDADES DE VISUALIZACIÓN
# =============================================================================

def draw_detection_results(frame: np.ndarray, 
                          detections: List[Dict],
                          show_confidence: bool = True,
                          show_labels: bool = True,
                          color_map: Dict = None) -> np.ndarray:
    """
    Dibuja los resultados de detección en un frame.
    
    Args:
        frame: Imagen BGR original
        detections: Lista de detecciones
        show_confidence: Si mostrar valores de confianza
        show_labels: Si mostrar etiquetas
        color_map: Mapeo personalizado de colores por clase
        
    Returns:
        Imagen con anotaciones dibujadas
    """
    annotated_frame = frame.copy()
    
    # Colores por defecto
    default_colors = {
        'person': (0, 255, 0),      # Verde
        'car': (255, 0, 0),         # Azul  
        'truck': (255, 0, 255),     # Magenta
        'bicycle': (0, 255, 255),   # Amarillo
        'motorcycle': (255, 255, 0), # Cian
        'default': (0, 0, 255)      # Rojo
    }
    
    if color_map is None:
        color_map = default_colors
    
    for detection in detections:
        # Extraer información
        label = detection.get('label', 'unknown')
        box = detection.get('box', [0, 0, 100, 100])
        confidence = detection.get('confidence', 0.0)
        
        # Coordenadas
        x, y, w, h = box
        
        # Color basado en la clase
        color = color_map.get(label, color_map.get('default', (0, 0, 255)))
        
        # Dibujar rectángulo
        cv2.rectangle(annotated_frame, (x, y), (x + w, y + h), color, 2)
        
        # Preparar texto
        text_parts = []
        if show_labels:
            text_parts.append(label)
        if show_confidence:
            text_parts.append(f"{confidence:.2f}")
        
        if text_parts:
            text = " ".join(text_parts)
            
            # Fondo para el texto
            text_size = cv2.getTextSize(text, cv2.FONT_HERSHEY_SIMPLEX, 0.6, 2)[0]
            cv2.rectangle(annotated_frame, (x, y - 25), (x + text_size[0] + 5, y), color, -1)
            
            # Texto
            cv2.putText(annotated_frame, text, (x + 2, y - 5),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
    
    return annotated_frame

def create_detection_summary(detections: List[Dict]) -> Dict:
    """
    Crea un resumen de las detecciones.
    
    Args:
        detections: Lista de detecciones
        
    Returns:
        Diccionario con estadísticas resumidas
    """
    if not detections:
        return {
            'total_objects': 0,
            'objects_by_class': {},
            'average_confidence': 0.0,
            'max_confidence': 0.0,
            'min_confidence': 0.0
        }
    
    # Contar por clase
    objects_by_class = defaultdict(int)
    confidences = []
    
    for detection in detections:
        label = detection.get('label', 'unknown')
        confidence = detection.get('confidence', 0.0)
        
        objects_by_class[label] += 1
        confidences.append(confidence)
    
    return {
        'total_objects': len(detections),
        'objects_by_class': dict(objects_by_class),
        'average_confidence': np.mean(confidences),
        'max_confidence': np.max(confidences),
        'min_confidence': np.min(confidences)
    }

# =============================================================================
# CONFIGURACIONES PREDEFINIDAS
# =============================================================================

def get_default_config() -> Dict:
    """Configuración por defecto."""
    return {
        'model_type': 'yolov5',
        'model_path': None,
        'confidence_threshold': 0.5,
        'nms_threshold': 0.4,
        'max_detections': 100,
        'use_gpu': True,
        'simulation': False
    }

def get_high_accuracy_config() -> Dict:
    """Configuración para máxima precisión."""
    return {
        'model_type': 'yolov5',
        'model_path': None,
        'confidence_threshold': 0.7,
        'nms_threshold': 0.3,
        'max_detections': 50,
        'use_gpu': True,
        'simulation': False
    }

def get_fast_config() -> Dict:
    """Configuración para máxima velocidad."""
    return {
        'model_type': 'yolov5',
        'model_path': None,
        'confidence_threshold': 0.4,
        'nms_threshold': 0.5,
        'max_detections': 20,
        'use_gpu': True,
        'simulation': False
    }

def get_robot_navigation_config() -> Dict:
    """Configuración específica para navegación del robot."""
    return {
        'model_type': 'yolov5',
        'model_path': None,
        'confidence_threshold': 0.6,
        'nms_threshold': 0.4,
        'max_detections': 30,
        'use_gpu': True,
        'simulation': False
    }

# =============================================================================
# EJEMPLO DE USO
# =============================================================================

if __name__ == "__main__":
    # Ejemplo de uso completo
    import asyncio
    
    async def main():
        # Crear detector
        detector = ObjectDetectionModel(simulation=True)
        
        # Simular frame
        fake_frame = np.zeros((480, 640, 3), dtype=np.uint8)
        
        # Detección síncrona
        detections = detector.detect_objects(fake_frame)
        print("Detecciones síncronas:", len(detections))
        
        # Detección asíncrona
        detections_async = await detector.detect_objects_async(fake_frame)
        print("Detecciones asíncronas:", len(detections_async))
        
        # Filtrar objetos para navegación
        nav_objects = detector.filter_navigation_objects(detections)
        print("Objetos navegación:", {k: len(v) for k, v in nav_objects.items()})
        
        # Estadísticas
        stats = detector.get_detection_stats()
        print("Estadísticas:", stats)
        
        # Función de utilidad
        detections_util = detect_objects(fake_frame, simulation=True)
        print("Función utilidad:", len(detections_util))
    
    # Ejecutar ejemplo
    asyncio.run(main())

# =============================================================================
# FUNCIONES DE UTILIDAD ADICIONALES
# =============================================================================

def detect_objects_simple(frame: np.ndarray, 
                         simulation: bool = False,
                         model_path: Optional[str] = None,
                         label_map: Optional[Dict] = None) -> List[Dict]:
    """
    Detecta objetos en una imagen BGR y retorna lista de dicts con label, box y score.
    Usa TFLite si se provee model_path y label_map, si no usa YOLOv5 o modo simulado.
    
    Args:
        frame: Imagen BGR como array numpy
        simulation: Modo simulación
        model_path: Ruta al modelo TFLite (opcional)
        label_map: Mapa de etiquetas (opcional)
        
    Returns:
        Lista de detecciones
    """
    if simulation:
        return [{"box": [200, 250, 80, 40], "label": "obstacle", "score": 0.99}]
    
    if model_path and label_map:
        model = ObjectDetectionModel(model_path, label_map)
        return model.detect_objects(frame)
    else:
        detector = ObjectDetector(simulation=simulation)
        return detector.detect(frame)