"""
PRUDENCIO ROBOT - MODELO DE RECONOCIMIENTO FACIAL AVANZADO
==========================================================

Implementación completa del sistema de reconocimiento facial usando:
- face_recognition library (basada en dlib)
- OpenCV para procesamiento de imágenes
- Sistema de gestión de identidades conocidas
- Algoritmos de matching y verificación
- Persistencia de encodings faciales

CARACTERÍSTICAS:
- Reconocimiento facial en tiempo real
- Gestión de base de datos de caras conocidas
- Múltiples algoritmos de matching
- Métricas de confianza avanzadas
- Modo simulación para testing

AUTORES: YoyobubuXD (Yael Elihu Pozos Castillo)
VERSIÓN: 3.0 - Agosto 2025
"""

import cv2
import numpy as np
import os
import pickle
import logging
from typing import List, Dict, Optional, Tuple, Union
import asyncio
from concurrent.futures import ThreadPoolExecutor
import json
from datetime import datetime
import warnings

# Suprimir warnings
warnings.filterwarnings('ignore')

try:
    import face_recognition
    FACE_RECOGNITION_AVAILABLE = True
except ImportError:
    FACE_RECOGNITION_AVAILABLE = False
    print("[FaceRecognitionModel] face_recognition no disponible")

try:
    import dlib
    DLIB_AVAILABLE = True
except ImportError:
    DLIB_AVAILABLE = False
    print("[FaceRecognitionModel] dlib no disponible")

# Configurar logging
logger = logging.getLogger(__name__)

class FaceDatabase:
    """Gestión de base de datos de caras conocidas."""
    
    def __init__(self, db_path: str = "models/face_database.pkl"):
        self.db_path = db_path
        self.known_faces = []
        self.known_names = []
        self.face_metadata = {}
        self.load_database()
    
    def add_person(self, 
                   image_path: str, 
                   name: str, 
                   metadata: Dict = None) -> bool:
        """
        Añade una nueva persona a la base de datos.
        
        Args:
            image_path: Ruta a la imagen de la persona
            name: Nombre de la persona
            metadata: Información adicional (edad, fecha_registro, etc.)
            
        Returns:
            True si se añadió exitosamente
        """
        try:
            if not FACE_RECOGNITION_AVAILABLE:
                logger.error("face_recognition no está disponible")
                return False
                
            # Cargar imagen
            image = face_recognition.load_image_file(image_path)
            encodings = face_recognition.face_encodings(image)
            
            if not encodings:
                logger.warning(f"No se detectó rostro en {image_path}")
                return False
            
            # Usar el primer encoding encontrado
            encoding = encodings[0]
            
            # Verificar si ya existe
            if name in self.known_names:
                logger.warning(f"Persona {name} ya existe en la base de datos")
                return False
            
            # Añadir a la base de datos
            self.known_faces.append(encoding)
            self.known_names.append(name)
            
            # Metadata
            if metadata is None:
                metadata = {}
            metadata.update({
                'image_path': image_path,
                'date_added': datetime.now().isoformat(),
                'encoding_method': 'face_recognition'
            })
            self.face_metadata[name] = metadata
            
            # Guardar base de datos
            self.save_database()
            logger.info(f"Persona {name} añadida exitosamente")
            return True
            
        except Exception as e:
            logger.error(f"Error añadiendo persona {name}: {e}")
            return False
    
    def remove_person(self, name: str) -> bool:
        """Elimina una persona de la base de datos."""
        try:
            if name not in self.known_names:
                logger.warning(f"Persona {name} no encontrada")
                return False
            
            # Encontrar índice
            index = self.known_names.index(name)
            
            # Eliminar
            del self.known_faces[index]
            del self.known_names[index]
            if name in self.face_metadata:
                del self.face_metadata[name]
            
            # Guardar
            self.save_database()
            logger.info(f"Persona {name} eliminada")
            return True
            
        except Exception as e:
            logger.error(f"Error eliminando persona {name}: {e}")
            return False
    
    def save_database(self):
        """Guarda la base de datos en disco."""
        try:
            os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
            
            data = {
                'known_faces': self.known_faces,
                'known_names': self.known_names,
                'face_metadata': self.face_metadata,
                'version': '3.0',
                'save_date': datetime.now().isoformat()
            }
            
            with open(self.db_path, 'wb') as f:
                pickle.dump(data, f)
                
            logger.info(f"Base de datos guardada: {self.db_path}")
            
        except Exception as e:
            logger.error(f"Error guardando base de datos: {e}")
    
    def load_database(self):
        """Carga la base de datos desde disco."""
        try:
            if not os.path.exists(self.db_path):
                logger.info("Base de datos no existe, creando nueva")
                return
            
            with open(self.db_path, 'rb') as f:
                data = pickle.load(f)
            
            self.known_faces = data.get('known_faces', [])
            self.known_names = data.get('known_names', [])
            self.face_metadata = data.get('face_metadata', {})
            
            logger.info(f"Base de datos cargada: {len(self.known_names)} personas")
            
        except Exception as e:
            logger.error(f"Error cargando base de datos: {e}")
            # Resetear en caso de error
            self.known_faces = []
            self.known_names = []
            self.face_metadata = {}
    
    def get_person_info(self, name: str) -> Optional[Dict]:
        """Obtiene información de una persona."""
        return self.face_metadata.get(name)
    
    def list_persons(self) -> List[str]:
        """Lista todas las personas en la base de datos."""
        return self.known_names.copy()

class FaceRecognitionModel:
    """Modelo avanzado de reconocimiento facial."""
    
    def __init__(self, 
                 db_path: str = "models/face_database.pkl",
                 tolerance: float = 0.6,
                 model: str = "hog",
                 simulation: bool = False):
        """
        Inicializa el modelo de reconocimiento facial.
        
        Args:
            db_path: Ruta a la base de datos de caras
            tolerance: Tolerancia para matching (menor = más estricto)
            model: Modelo a usar ("hog" o "cnn")
            simulation: Modo simulación
        """
        self.simulation = simulation
        self.tolerance = tolerance
        self.model = model
        self.face_database = FaceDatabase(db_path)
        
        # Estadísticas
        self.recognition_stats = {
            'total_recognitions': 0,
            'successful_matches': 0,
            'unknown_faces': 0
        }
        
        # ThreadPool para operaciones asíncronas
        self.executor = ThreadPoolExecutor(max_workers=2)
        
        logger.info(f"FaceRecognitionModel inicializado - {len(self.face_database.known_names)} personas")
    
    async def recognize_faces_async(self, 
                                  frame: np.ndarray) -> List[Dict]:
        """
        Reconoce caras de forma asíncrona.
        
        Args:
            frame: Imagen BGR de entrada
            
        Returns:
            Lista de detecciones con información de reconocimiento
        """
        loop = asyncio.get_event_loop()
        result = await loop.run_in_executor(
            self.executor,
            self.recognize_faces,
            frame
        )
        return result
    
    def recognize_faces(self, frame: np.ndarray) -> List[Dict]:
        """
        Reconoce caras en una imagen.
        
        Args:
            frame: Imagen BGR de entrada
            
        Returns:
            Lista de detecciones con información de reconocimiento
        """
        if self.simulation:
            return self._get_simulation_results()
        
        if frame is None:
            logger.warning("Frame vacío recibido")
            return []
        
        if not FACE_RECOGNITION_AVAILABLE:
            logger.error("face_recognition no disponible")
            return []
        
        try:
            # Convertir BGR a RGB
            rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            
            # Detectar ubicaciones de caras
            face_locations = face_recognition.face_locations(
                rgb_frame, 
                model=self.model
            )
            
            if not face_locations:
                return []
            
            # Obtener encodings
            face_encodings = face_recognition.face_encodings(
                rgb_frame, 
                face_locations
            )
            
            results = []
            
            for encoding, location in zip(face_encodings, face_locations):
                # Comparar con caras conocidas
                matches = face_recognition.compare_faces(
                    self.face_database.known_faces,
                    encoding,
                    tolerance=self.tolerance
                )
                
                # Calcular distancias
                distances = face_recognition.face_distance(
                    self.face_database.known_faces,
                    encoding
                )
                
                name = "Desconocido"
                confidence = 0.0
                person_info = {}
                
                if True in matches:
                    # Encontrar mejor match
                    best_match_index = np.argmin(distances)
                    if matches[best_match_index]:
                        name = self.face_database.known_names[best_match_index]
                        # Convertir distancia a confianza (0-1)
                        distance = distances[best_match_index]
                        confidence = max(0, 1 - (distance / self.tolerance))
                        person_info = self.face_database.get_person_info(name) or {}
                        
                        self.recognition_stats['successful_matches'] += 1
                else:
                    self.recognition_stats['unknown_faces'] += 1
                
                # Convertir ubicación de face_recognition a formato OpenCV
                top, right, bottom, left = location
                box = [left, top, right - left, bottom - top]
                
                result = {
                    'name': name,
                    'confidence': confidence,
                    'box': box,
                    'face_location': location,
                    'is_known': name != "Desconocido",
                    'person_info': person_info,
                    'distance': float(distances[best_match_index]) if True in matches else 1.0,
                    'method': f'face_recognition_{self.model}',
                    'timestamp': datetime.now().isoformat()
                }
                
                results.append(result)
                self.recognition_stats['total_recognitions'] += 1
            
            return results
            
        except Exception as e:
            logger.error(f"Error en reconocimiento facial: {e}")
            return []
    
    def _get_simulation_results(self) -> List[Dict]:
        """Genera resultados simulados para testing."""
        simulated_names = ["Juan Pérez", "María García", "Desconocido", "Ana López"]
        
        # Simular 1-3 caras detectadas
        num_faces = np.random.randint(1, 4)
        results = []
        
        for i in range(num_faces):
            name = np.random.choice(simulated_names)
            confidence = np.random.uniform(0.7, 0.95) if name != "Desconocido" else 0.0
            
            # Simular ubicación de cara
            x = np.random.randint(50, 300)
            y = np.random.randint(50, 200) 
            w = np.random.randint(80, 150)
            h = np.random.randint(80, 150)
            
            result = {
                'name': name,
                'confidence': confidence,
                'box': [x, y, w, h],
                'face_location': (y, x + w, y + h, x),
                'is_known': name != "Desconocido",
                'person_info': {'age': 25, 'department': 'IT'} if name != "Desconocido" else {},
                'distance': 1.0 - confidence,
                'method': 'simulation',
                'timestamp': datetime.now().isoformat()
            }
            results.append(result)
        
        return results
    
    def add_person_from_frame(self, 
                             frame: np.ndarray,
                             name: str,
                             metadata: Dict = None) -> bool:
        """
        Añade una persona directamente desde un frame.
        
        Args:
            frame: Imagen BGR con la cara de la persona
            name: Nombre de la persona
            metadata: Información adicional
            
        Returns:
            True si se añadió exitosamente
        """
        try:
            if not FACE_RECOGNITION_AVAILABLE:
                return False
            
            # Convertir a RGB
            rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            
            # Obtener encodings
            encodings = face_recognition.face_encodings(rgb_frame)
            
            if not encodings:
                logger.warning("No se detectó rostro en el frame")
                return False
            
            # Usar el primer encoding
            encoding = encodings[0]
            
            # Verificar si ya existe
            if name in self.face_database.known_names:
                logger.warning(f"Persona {name} ya existe")
                return False
            
            # Añadir
            self.face_database.known_faces.append(encoding)
            self.face_database.known_names.append(name)
            
            # Metadata
            if metadata is None:
                metadata = {}
            metadata.update({
                'source': 'frame',
                'date_added': datetime.now().isoformat(),
                'encoding_method': 'face_recognition'
            })
            self.face_database.face_metadata[name] = metadata
            
            # Guardar
            self.face_database.save_database()
            logger.info(f"Persona {name} añadida desde frame")
            return True
            
        except Exception as e:
            logger.error(f"Error añadiendo persona desde frame: {e}")
            return False
    
    def get_recognition_stats(self) -> Dict:
        """Obtiene estadísticas de reconocimiento."""
        stats = self.recognition_stats.copy()
        stats['known_persons'] = len(self.face_database.known_names)
        stats['success_rate'] = (
            stats['successful_matches'] / max(1, stats['total_recognitions'])
        )
        return stats
    
    def reset_stats(self):
        """Resetea las estadísticas."""
        self.recognition_stats = {
            'total_recognitions': 0,
            'successful_matches': 0,
            'unknown_faces': 0
        }
    
    def __del__(self):
        """Cleanup al destruir el objeto."""
        if hasattr(self, 'executor'):
            self.executor.shutdown(wait=False)

# =============================================================================
# CLASES DE COMPATIBILIDAD Y FACTORY
# =============================================================================

class FaceRecognizer:
    """Clase de compatibilidad con la interfaz anterior."""
    
    def __init__(self, simulation: bool = False):
        """
        Inicializa el reconocedor facial.
        
        Args:
            simulation: Modo simulación para testing
        """
        self.simulation = simulation
        self.model = FaceRecognitionModel(simulation=simulation)
    
    def detect(self, frame: np.ndarray) -> List[Dict]:
        """
        Detecta y reconoce caras en un frame.
        
        Args:
            frame: Imagen BGR de entrada
            
        Returns:
            Lista de detecciones en formato compatible
        """
        results = self.model.recognize_faces(frame)
        
        # Convertir al formato anterior para compatibilidad
        compatible_results = []
        for result in results:
            compatible_result = {
                "name": result["name"],
                "box": result["box"],
                "confidence": result.get("confidence", 0.8)
            }
            compatible_results.append(compatible_result)
        
        return compatible_results
    
    def add_known_face(self, image_path: str, name: str) -> bool:
        """
        Añade una cara conocida desde archivo.
        
        Args:
            image_path: Ruta a la imagen
            name: Nombre de la persona
            
        Returns:
            True si se añadió exitosamente
        """
        return self.model.face_database.add_person(image_path, name)

class FaceRecognitionFactory:
    """Factory para crear instancias del reconocedor facial."""
    
    @staticmethod
    def create_recognizer(config: Dict = None) -> FaceRecognitionModel:
        """
        Crea una instancia del reconocedor con configuración específica.
        
        Args:
            config: Diccionario de configuración
            
        Returns:
            Instancia de FaceRecognitionModel
        """
        if config is None:
            config = {}
        
        return FaceRecognitionModel(
            db_path=config.get('db_path', 'models/face_database.pkl'),
            tolerance=config.get('tolerance', 0.6),
            model=config.get('model', 'hog'),
            simulation=config.get('simulation', False)
        )

# =============================================================================
# FUNCIONES DE UTILIDAD
# =============================================================================

def recognize_faces(frame: np.ndarray,
                   simulation: bool = False,
                   config: Dict = None) -> List[Dict]:
    """
    Reconoce caras en una imagen BGR y retorna resultados detallados.
    
    Args:
        frame: Imagen BGR de entrada
        simulation: Modo simulación
        config: Configuración adicional
        
    Returns:
        Lista de dicts con información de reconocimiento
    """
    if config is None:
        config = {'simulation': simulation}
    
    recognizer = FaceRecognitionFactory.create_recognizer(config)
    return recognizer.recognize_faces(frame)

async def recognize_faces_async(frame: np.ndarray,
                              simulation: bool = False,
                              config: Dict = None) -> List[Dict]:
    """
    Versión asíncrona de recognize_faces.
    
    Args:
        frame: Imagen BGR de entrada
        simulation: Modo simulación
        config: Configuración adicional
        
    Returns:
        Lista de dicts con información de reconocimiento
    """
    if config is None:
        config = {'simulation': simulation}
    
    recognizer = FaceRecognitionFactory.create_recognizer(config)
    return await recognizer.recognize_faces_async(frame)

def setup_face_database(image_folder: str, 
                       db_path: str = "models/face_database.pkl") -> bool:
    """
    Configura una base de datos de caras desde una carpeta de imágenes.
    
    Args:
        image_folder: Carpeta con imágenes organizadas por nombre
        db_path: Ruta donde guardar la base de datos
        
    Returns:
        True si se configuró exitosamente
    """
    try:
        recognizer = FaceRecognitionModel(db_path=db_path)
        
        for person_folder in os.listdir(image_folder):
            person_path = os.path.join(image_folder, person_folder)
            
            if os.path.isdir(person_path):
                for image_file in os.listdir(person_path):
                    if image_file.lower().endswith(('.jpg', '.jpeg', '.png')):
                        image_path = os.path.join(person_path, image_file)
                        recognizer.face_database.add_person(image_path, person_folder)
                        break  # Solo usar una imagen por persona
        
        logger.info("Base de datos configurada exitosamente")
        return True
        
    except Exception as e:
        logger.error(f"Error configurando base de datos: {e}")
        return False

# =============================================================================
# CONFIGURACIONES PREDEFINIDAS
# =============================================================================

def get_default_config() -> Dict:
    """Configuración por defecto."""
    return {
        'db_path': 'models/face_database.pkl',
        'tolerance': 0.6,
        'model': 'hog',
        'simulation': False
    }

def get_high_accuracy_config() -> Dict:
    """Configuración para máxima precisión."""
    return {
        'db_path': 'models/face_database.pkl',
        'tolerance': 0.4,
        'model': 'cnn',
        'simulation': False
    }

def get_fast_config() -> Dict:
    """Configuración para máxima velocidad."""
    return {
        'db_path': 'models/face_database.pkl',
        'tolerance': 0.7,
        'model': 'hog',
        'simulation': False
    }

# =============================================================================
# UTILIDADES DE VISUALIZACIÓN
# =============================================================================

def draw_face_recognition_results(frame: np.ndarray, 
                                results: List[Dict]) -> np.ndarray:
    """
    Dibuja los resultados de reconocimiento en un frame.
    
    Args:
        frame: Imagen BGR original
        results: Lista de resultados de reconocimiento
        
    Returns:
        Imagen con anotaciones dibujadas
    """
    annotated_frame = frame.copy()
    
    for result in results:
        # Extraer información
        name = result.get('name', 'Desconocido')
        box = result.get('box', [0, 0, 100, 100])
        confidence = result.get('confidence', 0.0)
        is_known = result.get('is_known', False)
        
        # Coordenadas del rectángulo
        x, y, w, h = box
        
        # Color basado en si es conocido o no
        color = (0, 255, 0) if is_known else (0, 0, 255)  # Verde/Rojo
        
        # Dibujar rectángulo
        cv2.rectangle(annotated_frame, (x, y), (x + w, y + h), color, 2)
        
        # Texto con nombre y confianza
        text = f"{name}"
        if confidence > 0:
            text += f" ({confidence:.2f})"
        
        # Fondo para el texto
        text_size = cv2.getTextSize(text, cv2.FONT_HERSHEY_SIMPLEX, 0.6, 2)[0]
        cv2.rectangle(annotated_frame, (x, y - 25), (x + text_size[0], y), color, -1)
        
        # Texto
        cv2.putText(annotated_frame, text, (x, y - 5), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
    
    return annotated_frame

# =============================================================================
# EJEMPLO DE USO
# =============================================================================

if __name__ == "__main__":
    # Ejemplo de uso completo
    import asyncio
    
    async def main():
        # Crear reconocedor
        recognizer = FaceRecognitionModel(simulation=True)
        
        # Simular frame
        fake_frame = np.zeros((480, 640, 3), dtype=np.uint8)
        
        # Reconocimiento síncrono
        results = recognizer.recognize_faces(fake_frame)
        print("Resultados síncronos:", results)
        
        # Reconocimiento asíncrono
        results_async = await recognizer.recognize_faces_async(fake_frame)
        print("Resultados asíncronos:", results_async)
        
        # Estadísticas
        stats = recognizer.get_recognition_stats()
        print("Estadísticas:", stats)
        
        # Función de utilidad
        results_util = recognize_faces(fake_frame, simulation=True)
        print("Función utilidad:", results_util)
    
    # Ejecutar ejemplo
    asyncio.run(main())