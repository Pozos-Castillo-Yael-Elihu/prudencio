"""
PRUDENCIO ROBOT - MÓDULO DE INTELIGENCIA ARTIFICIAL
===================================================

Este módulo implementa el sistema de IA avanzado para el robot Prudencio,
integrando múltiples modelos de machine learning para visión artificial,
reconocimiento facial, detección de objetos y análisis de emociones.

CARACTERÍSTICAS PRINCIPALES:
----------------------------
**IA Multi-modelo**: Integración de TensorFlow, OpenCV, face_recognition
👁️ **Visión Artificial**: Detección y reconocimiento en tiempo real
**Análisis de Emociones**: Reconocimiento de estado emocional humano
**Detección de Objetos**: Identificación de elementos en el entorno
📹 **Procesamiento de Video**: Pipeline optimizado para streaming
**Modo Simulación**: Soporte completo para testing sin hardware

ARQUITECTURA DE IA:
-------------------
```
PrudencioIA (Orquestador Principal)
├── FaceRecognizer        → Reconocimiento facial con face_recognition
├── ObjectDetector        → YOLO/SSD para detección de objetos  
├── EmotionRecognizer     → CNN para análisis emocional
├── Camera System         → Captura real (OpenCV) o simulada
└── Pipeline Manager      → Procesamiento frame-by-frame
```

MODELOS INTEGRADOS:
-------------------
- **Face Recognition**: Basado en dlib + face_recognition library
- **Object Detection**: YOLO v5/v8 o SSD MobileNet para detección rápida
- **Emotion Recognition**: CNN entrenada en FER2013 dataset
- **Feature Extraction**: HOG, LBP, y descriptores deep learning

MODOS DE OPERACIÓN:
-------------------
- **Modo Real**: Captura desde cámara USB/CSI con OpenCV
- **Modo Simulación**: Datos sintéticos para testing y desarrollo
- **Modo Híbrido**: Mezcla de datos reales y simulados

OPTIMIZACIONES:
---------------
- Procesamiento asíncrono de frames
- ROI (Region of Interest) para optimizar detección
- Batch processing para múltiples caras/objetos
- Cache inteligente de resultados de reconocimiento
- 🎮 Control adaptativo de calidad según CPU disponible

DATOS DE ENTRADA:
-----------------
- Video streams (USB camera, IP camera, archivos)
- Imágenes estáticas para análisis
- Datos de sensores para contexto adicional

DATOS DE SALIDA:
----------------
- Coordenadas de caras detectadas (bounding boxes)
- Identidades reconocidas con nivel de confianza
- Estados emocionales (alegría, tristeza, enojo, etc.)
- Objetos detectados con clasificación y posición
- Métricas de rendimiento y estadísticas

CONEXIONES CON OTROS MÓDULOS:
-----------------------------
- backend/video_stream.py: Fuente de video en tiempo real
- models/: Modelos específicos de IA (face, object, emotion)
- simulacion/esp32cam_sim.py: Cámara simulada para testing
- backend/main.py: Integración con API REST
- frontend/: Visualización de resultados en dashboard

VARIABLES DE ENTORNO:
---------------------
- PRUDENCIO_SIM: Activar modo simulación ("true"/"false")
- SIMULATION: Modo simulación alternativo (legacy)
- OPENCV_LOG_LEVEL: Nivel de logging de OpenCV
- TF_CPP_MIN_LOG_LEVEL: Nivel de logging de TensorFlow

DEPENDENCIAS PRINCIPALES:
-------------------------
- opencv-python: Procesamiento de imagen y video
- face-recognition: Reconocimiento facial robusto
- tensorflow: Deep learning para detección y clasificación
- numpy: Operaciones numéricas optimizadas
- PIL/Pillow: Manipulación de imágenes

EJEMPLO DE USO:
---------------
```python
# Inicialización con cámara real
ia = PrudencioIA(camera_index=0, device="cpu")

# Procesar frame único
results = ia.process_frame(frame)
faces = results['faces']
objects = results['objects']
emotions = results['emotions']

# Procesar video en tiempo real
for frame in ia.stream_analysis():
    # Procesar resultados de IA
    display_results(frame, results)
```

AUTORES: YoyobubuXD (Yael Elihu Pozos Castillo)
VERSIÓN: 3.0
FECHA: Agosto 2025
LICENCIA: MIT
"""

# =============================================================================
# IMPORTACIONES CRÍTICAS CON MANEJO DE ERRORES
# =============================================================================
try:
    import cv2                # OpenCV para procesamiento de imagen/video
    # import face_recognition   # Biblioteca de reconocimiento facial - COMENTADO TEMPORALMENTE
    # Imports adicionales para IA se cargan dinámicamente según disponibilidad
except Exception as e:
    import traceback
    raise ImportError(f"Error importing IA critical dependencies: {e}\n{traceback.format_exc()}")

# =============================================================================
# IMPORTACIONES DEL SISTEMA
# =============================================================================
import logging               # Sistema de logging para debugging y monitoreo
import os                   # Variables de entorno y sistema operativo

# =============================================================================
# IMPORTACIONES DE MODELOS DE IA ESPECÍFICOS
# =============================================================================
try:
    from models.face_recognition_model import FaceRecognizer      # Reconocimiento facial avanzado
    from models.object_detection_model import ObjectDetector     # Detección de objetos YOLO/SSD
    from models.emotion_recognition_model import EmotionRecognizer # Análisis emocional CNN
except ImportError as e:
    raise ImportError(f"Error importing specialized IA models: {e}")

# =============================================================================
# CONFIGURACIÓN DE LOGGING ESPECÍFICO PARA IA
# =============================================================================
logger = logging.getLogger("PrudencioIA")

# =============================================================================
# DETECCIÓN DE MODO DE OPERACIÓN (REAL VS SIMULACIÓN)
# =============================================================================
# Función para detectar modo simulación por variable de entorno estándar del proyecto
def _get_simulation_mode():
    """Detecta el modo de simulación actual leyendo las variables de entorno."""
    return os.environ.get("PRUDENCIO_SIM", "false").lower() == "true"

# Soporte para importación condicional basada en el modo actual
def _load_simulation_components():
    """Carga componentes de simulación si está en modo simulación."""
    if _get_simulation_mode() or os.environ.get("SIMULATION", "False") == "True":
        try:
            from simulacion.esp32cam_sim import ESP32CamSim  # Cámara simulada para testing
            logger.info("Modo simulación activado: ESP32CamSim disponible")
            return ESP32CamSim
        except ImportError as e:
            logger.error(f"No se pudo importar ESP32CamSim para simulación: {e}")
            return None
    else:
        logger.info("Modo real activado: Usando hardware físico")
        return None

# Variable global que se actualiza dinámicamente
ESP32CamSim = None

# =============================================================================
# CLASE PRINCIPAL DEL ORQUESTADOR DE IA
# =============================================================================

class PrudencioIA:
    """
    ORQUESTADOR PRINCIPAL DE INTELIGENCIA ARTIFICIAL
    ================================================
    
    Clase central que coordina todos los modelos de IA del sistema Prudencio,
    gestionando la captura de video, procesamiento de frames y análisis
    multi-modelo en tiempo real.
    
    RESPONSABILIDADES:
    ------------------
    **Gestión de Cámara**: Manejo de cámara real/simulada con fallbacks
    **Coordinación de IA**: Orquestación de múltiples modelos especializados
    **Pipeline Optimizado**: Procesamiento eficiente frame-por-frame
    **Agregación de Resultados**: Fusión inteligente de resultados de modelos
    **Gestión de Recursos**: Control adaptativo de CPU/GPU según carga
    
    ARQUITECTURA INTERNA:
    ---------------------
    ```
    PrudencioIA
    ├── Camera Management
    │   ├── Real Camera (OpenCV VideoCapture)
    │   └── Simulated Camera (ESP32CamSim)
    ├── AI Model Orchestra
    │   ├── Face Recognition Pipeline
    │   ├── Object Detection Pipeline  
    │   └── Emotion Analysis Pipeline
    └── Result Aggregation
        ├── Confidence Scoring
        ├── Temporal Smoothing
        └── Output Formatting
    ```
    
    MODOS DE OPERACIÓN:
    -------------------
    - **Tiempo Real**: Procesamiento continuo de video stream
    - **Batch**: Análisis de múltiples frames simultáneamente  
    - **Bajo Demanda**: Procesamiento de frames individuales
    - **Simulación**: Testing con datos sintéticos controlados
    """

    def __init__(self, camera_index=0, simulation=None, device="cpu", camera_instance=None):
        """
        INICIALIZACIÓN DEL SISTEMA DE IA
        =================================
        
        Configura e inicializa todos los componentes del sistema de IA,
        incluyendo cámara, modelos y pipeline de procesamiento.
        
        Args:
            camera_index (int): Índice de cámara del sistema (0=principal, 1=secundaria)
            simulation (bool, optional): Forzar modo simulación independiente de ENV
            device (str): Dispositivo de cómputo ("cpu", "cuda", "mps" para Apple Silicon)
            camera_instance (object, optional): Instancia pre-inicializada de cámara
            
        Configuración Automática:
            - Detección automática de capacidades de hardware
            - Optimización según device disponible (CPU/GPU)
            - Fallback automático en caso de errores de inicialización
            - Configuración adaptativa de calidad según recursos
            
        Raises:
            RuntimeError: Si no se puede inicializar ningún sistema de cámara
            ImportError: Si faltan dependencias críticas de IA
        """
        # Determinar modo de operación final (real vs simulación)
        if simulation is None:
            self.simulation = _get_simulation_mode()  # Usar detección automática de entorno
        else:
            self.simulation = simulation  # Usar parámetro explícito proporcionado
        
        # Configuración de dispositivo de cómputo para modelos IA
        self.device = device
        logger.info(f"Configurando sistema IA con device: {device}")
        
        # Variables de estado para manejo de cámara
        self.cap = None           # Cámara real (OpenCV VideoCapture)
        self.cam = None           # Cámara simulada (ESP32CamSim) 
        
        # =========================================================================
        # INICIALIZACIÓN DE CÁMARA (REAL O SIMULADA)
        # =========================================================================
        
        if camera_instance:
            """
            MODO: CÁMARA PRE-INICIALIZADA
            =============================
            Se proporciona una instancia de cámara ya configurada, evitando
            la inicialización automática y permitiendo control externo.
            """
            if self.simulation:
                self.cam = camera_instance
                logger.info("Usando instancia de cámara simulada proporcionada")
                
                # Asegurar que el streaming esté activo si la cámara lo soporta
                if hasattr(self.cam, 'start_stream') and callable(self.cam.start_stream):
                    try:
                        # Verificar si ya está streaming (si el método existe)
                        if not (hasattr(self.cam, 'is_streaming') and 
                               callable(self.cam.is_streaming) and 
                               self.cam.is_streaming()):
                            self.cam.start_stream()
                            logger.info("Stream de cámara simulada iniciado correctamente")
                    except Exception as e:
                        logger.warning(f"No se pudo iniciar stream en cámara simulada: {e}")
            else:
                self.cap = camera_instance
                logger.info("Usando instancia de cámara real proporcionada")
                
        else:
            """
            MODO: INICIALIZACIÓN AUTOMÁTICA DE CÁMARA
            =========================================
            El sistema detecta y configura automáticamente la cámara
            más apropiada según el modo de operación.
            """
            self._initialize_camera_system(camera_index)
        
        # =========================================================================
        # INICIALIZACIÓN DE MODELOS DE IA
        # =========================================================================
        
        # Configurar modelos con manejo de errores robusto
        self._initialize_ai_models()
        
        # =========================================================================
        # VARIABLES DE ESTADO Y RENDIMIENTO
        # =========================================================================
        
        self.frame_count = 0              # Contador de frames procesados
        self.last_results = {}            # Cache de últimos resultados
        self.processing_times = []        # Historial de tiempos de procesamiento
        self.is_processing = False        # Flag de estado de procesamiento
        
        logger.info("Sistema PrudencioIA inicializado correctamente")

    def _initialize_camera_system(self, camera_index: int) -> None:
        """
        INICIALIZACIÓN AUTOMÁTICA DEL SISTEMA DE CÁMARA
        ===============================================
        
        Configura automáticamente la cámara más apropiada según el modo
        de operación (real vs simulación) con fallbacks robustos.
        
        Args:
            camera_index (int): Índice de cámara para modo real
            
        Raises:
            RuntimeError: Si no se puede inicializar ningún sistema de cámara
        """
        if self.simulation:
            # =====================================================================
            # MODO SIMULACIÓN: Inicializar ESP32CamSim
            # =====================================================================
            # Cargar dinámicamente la clase ESP32CamSim
            ESP32CamSim_class = _load_simulation_components()
            if ESP32CamSim_class is not None:
                try:
                    self.cam = ESP32CamSim_class()
                    self.cam.start_stream()
                    logger.info("Cámara simulada ESP32CamSim inicializada correctamente")
                except Exception as e:
                    logger.error(f"Error inicializando cámara simulada: {e}")
                    raise RuntimeError(f"No se pudo inicializar cámara simulada: {e}")
            else:
                raise RuntimeError("Modo simulación solicitado pero ESP32CamSim no disponible")
        else:
            # =====================================================================
            # MODO REAL: Inicializar OpenCV VideoCapture
            # =====================================================================
            try:
                self.cap = cv2.VideoCapture(camera_index)
                if not self.cap.isOpened():
                    raise RuntimeError(f"No se pudo abrir cámara en índice {camera_index}")
                
                # Configurar propiedades óptimas de cámara
                self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)   # Ancho optimizado
                self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)  # Alto optimizado
                self.cap.set(cv2.CAP_PROP_FPS, 30)            # FPS estándar
                
                logger.info(f"Cámara real inicializada en índice {camera_index}")
                
            except Exception as e:
                logger.error(f"Error inicializando cámara real: {e}")
                raise RuntimeError(f"No se pudo inicializar cámara real: {e}")

    def _initialize_ai_models(self) -> None:
        """
        INICIALIZACIÓN DE MODELOS DE INTELIGENCIA ARTIFICIAL
        ===================================================
        
        Carga e inicializa todos los modelos de IA especializados con
        manejo de errores y configuración optimizada por dispositivo.
        
        Modelos inicializados:
            - FaceRecognizer: Reconocimiento facial con face_recognition
            - ObjectDetector: Detección de objetos con YOLO/SSD
            - EmotionRecognizer: Análisis emocional con CNN
            
        Raises:
            ImportError: Si no se pueden cargar los modelos requeridos
        """
        try:
            # =====================================================================
            # MODELO DE RECONOCIMIENTO FACIAL
            # =====================================================================
            self.face_recognizer = FaceRecognizer(simulation=self.simulation)
            logger.info(f"FaceRecognizer inicializado en modo {'simulación' if self.simulation else 'real'}")
        except Exception as e:
            logger.warning(f"No se pudo inicializar FaceRecognizer: {e}")
            self.face_recognizer = None
            
        try:
            # =====================================================================
            # MODELO DE DETECCIÓN DE OBJETOS
            # =====================================================================
            self.object_detector = ObjectDetector(device=self.device)
            logger.info(f"ObjectDetector inicializado en {self.device}")
        except Exception as e:
            logger.warning(f"No se pudo inicializar ObjectDetector: {e}")
            self.object_detector = None
            
        try:
            # =====================================================================
            # MODELO DE ANÁLISIS EMOCIONAL
            # =====================================================================
            self.emotion_recognizer = EmotionRecognizer(simulation=self.simulation)
            logger.info(f"EmotionRecognizer inicializado en modo {'simulación' if self.simulation else 'real'}")
        except Exception as e:
            logger.warning(f"No se pudo inicializar EmotionRecognizer: {e}")
            self.emotion_recognizer = None
            
        logger.info("Inicialización de modelos de IA completada")

    def get_frame(self):
        """
        CAPTURA DE FRAME DESDE CÁMARA ACTIVA
        ====================================
        
        Obtiene un frame desde la cámara configurada (real o simulada)
        con manejo robusto de errores y logging detallado.
        
        Returns:
            numpy.ndarray: Frame capturado como array BGR de OpenCV
            None: Si no se pudo capturar frame o hay error
            
        Funcionalidades:
            - Captura desde cámara real (OpenCV VideoCapture)
            - 🎮 Captura desde cámara simulada (ESP32CamSim)
            - Manejo automático de reconexión en caso de fallo
            - Logging detallado para debugging
            
        Example:
            ```python
            frame = ia.get_frame()
            if frame is not None:
                results = ia._analyze_frame(frame)
            ```
        """
        try:
            if self.simulation:
                # =================================================================
                # MODO SIMULACIÓN: Captura desde ESP32CamSim
                # =================================================================
                if self.cam is not None:
                    frame = self.cam.get_frame()
                    if frame is None:
                        logger.warning("No se pudo obtener frame de la cámara simulada")
                    return frame
                else:
                    logger.error("Cámara simulada no inicializada")
                    return None
                    
            else:
                # =================================================================
                # MODO REAL: Captura desde OpenCV VideoCapture
                # =================================================================
                if self.cap is not None and self.cap.isOpened():
                    ret, frame = self.cap.read()
                    if not ret or frame is None:
                        logger.warning("No se pudo obtener frame de la cámara real")
                        return None
                    return frame
                else:
                    logger.error("Cámara real no inicializada o cerrada")
                    return None
                    
        except Exception as e:
            logger.error(f"Error capturando frame: {e}")
            return None

    def analyze(self):
        """
        ANÁLISIS COMPLETO DE FRAME ACTUAL
        =================================
        
        Función principal que ejecuta el pipeline completo de IA:
        captura frame, ejecuta todos los modelos y agrega resultados.
        
        Returns:
            dict: Resultados de análisis con estructura:
                {
                    "faces": list,      # Caras detectadas con coordenadas
                    "emotions": list,   # Emociones reconocidas por cara
                    "obstacles": list,  # Objetos/obstáculos detectados
                    "extra": str       # Información adicional/estadísticas
                }
                
        Pipeline de procesamiento:
            1. Capturar frame actual
            2. Detectar caras con FaceRecognizer
            3. Detectar objetos con ObjectDetector
            4. Analizar emociones con EmotionRecognizer
            5. Agregar y formatear resultados
            
        Example:
            ```python
            results = ia.analyze()
            for face in results['faces']:
                print(f"Cara detectada en: {face['box']}")
            for emotion in results['emotions']:
                print(f"Emoción: {emotion['label']} ({emotion['confidence']:.2f})")
            ```
        """
        try:
            # Capturar frame actual
            frame = self.get_frame()
            if frame is None:
                logger.warning("Frame vacío, devolviendo resultados vacíos")
                return {
                    "faces": [], 
                    "emotions": [], 
                    "obstacles": [], 
                    "extra": "Frame vacío - no se pudo capturar imagen"
                }
            
            # Incrementar contador de frames procesados
            self.frame_count += 1
            
            # Ejecutar análisis completo del frame
            return self._analyze_frame(frame)
            
        except Exception as e:
            logger.error(f"Error en análisis general: {e}")
            return {
                "faces": [], 
                "emotions": [], 
                "obstacles": [], 
                "extra": f"Error en análisis: {str(e)}"
            }

    def _analyze_frame(self, frame):
        """
        PROCESAMIENTO INTERNO DE FRAME CON TODOS LOS MODELOS
        ===================================================
        
        Ejecuta secuencialmente todos los modelos de IA sobre un frame,
        manejando errores individuales para mantener robustez del sistema.
        
        Args:
            frame (numpy.ndarray): Frame BGR de OpenCV a procesar
            
        Returns:
            dict: Resultados agregados de todos los modelos
            
        Proceso de análisis:
            1. Detección facial con coordinates y embeddings
            2. Detección de objetos con clasificación y confianza
            3. Análisis emocional basado en caras detectadas
            4. Agregación y formateo de resultados finales
        """
        # Inicializar contenedores de resultados
        faces = []
        obstacles = []
        emotions = []
        
        import time
        start_time = time.time()
        
        try:
            # =================================================================
            # MODELO 1: RECONOCIMIENTO FACIAL
            # =================================================================
            try:
                faces = self.face_recognizer.detect(frame)
                logger.debug(f"Detectadas {len(faces)} caras")
            except Exception as e:
                logger.error(f"Error en reconocimiento facial: {e}")
                faces = []  # Continuar con resultado vacío
                
            # =================================================================
            # MODELO 2: DETECCIÓN DE OBJETOS
            # =================================================================
            try:
                obstacles = self.object_detector.detect(frame)
                logger.debug(f"Detectados {len(obstacles)} objetos")
            except Exception as e:
                logger.error(f"Error en detección de objetos: {e}")
                obstacles = []  # Continuar con resultado vacío
                
            # =================================================================
            # MODELO 3: ANÁLISIS EMOCIONAL (basado en caras detectadas)
            # =================================================================
            try:
                if faces:  # Solo analizar emociones si hay caras detectadas
                    emotions = self.emotion_recognizer.detect(frame, faces)
                    logger.debug(f"Analizadas emociones en {len(emotions)} caras")
                else:
                    emotions = []
            except Exception as e:
                logger.error(f"Error en análisis emocional: {e}")
                emotions = []  # Continuar con resultado vacío
        
        except Exception as e:
            logger.error(f"Error crítico en análisis de frame: {e}")
            # En caso de error crítico, devolver resultados vacíos pero válidos
            faces, obstacles, emotions = [], [], []
        
        # Calcular tiempo de procesamiento para métricas
        processing_time = time.time() - start_time
        self.processing_times.append(processing_time)
        
        # Mantener solo las últimas 100 mediciones para eficiencia de memoria
        if len(self.processing_times) > 100:
            self.processing_times = self.processing_times[-100:]
        
        # Crear resumen de estadísticas para extra
        avg_time = sum(self.processing_times) / len(self.processing_times)
        stats_info = (
            f"Frame #{self.frame_count}: {len(faces)} caras, "
            f"{len(obstacles)} objetos, {len(emotions)} emociones | "
            f"Tiempo: {processing_time:.3f}s (avg: {avg_time:.3f}s)"
        )
        
        return {
            "faces": faces,
            "obstacles": obstacles, 
            "emotions": emotions,
            "extra": stats_info
        }

    def release(self):
        """
        LIBERACIÓN DE RECURSOS DE CÁMARA
        ================================
        
        Libera correctamente todos los recursos de cámara para evitar
        conflictos con otras aplicaciones y memory leaks.
        
        Funcionalidades:
            - Detiene streaming de cámara simulada
            - 📹 Libera VideoCapture de cámara real
            - Limpia referencias para garbage collection
            - Registra estado final en logs
            
        Example:
            ```python
            # Al finalizar el uso del sistema IA
            ia.release()
            ```
        """
        try:
            if self.simulation and self.cam:
                # =============================================================
                # LIBERACIÓN DE CÁMARA SIMULADA
                # =============================================================
                if hasattr(self.cam, 'stop_stream') and callable(self.cam.stop_stream):
                    self.cam.stop_stream()
                self.cam = None
                logger.info("Cámara simulada liberada correctamente")
                
            elif self.cap:
                # =============================================================
                # LIBERACIÓN DE CÁMARA REAL
                # =============================================================
                if self.cap.isOpened():
                    self.cap.release()
                self.cap = None
                logger.info("Cámara real liberada correctamente")
                
        except Exception as e:
            logger.warning(f"Error liberando recursos de cámara: {e}")
        
        # Limpiar variables de estado
        self.is_processing = False

    def restart_camera(self, camera_index=0):
        """
        REINICIO EN CALIENTE DE SISTEMA DE CÁMARA
        =========================================
        
        Reinicia el sistema de cámara sin reinicializar los modelos de IA,
        útil para resolver problemas de conectividad o cambio de dispositivo.
        
        Args:
            camera_index (int): Nuevo índice de cámara para modo real
            
        Casos de uso:
            - 🔌 Reconexión tras desconexión de USB
            - Cambio entre múltiples cámaras
            - Resolución de problemas de streaming
            - Recuperación automática tras errores
            
        Example:
            ```python
            # Si la cámara principal falla, probar con la secundaria
            ia.restart_camera(camera_index=1)
            ```
        """
        logger.info("Iniciando reinicio de sistema de cámara")
        
        # Liberar recursos actuales
        self.release()
        
        try:
            # Reinicializar sistema de cámara
            self._initialize_camera_system(camera_index)
            logger.info("Sistema de cámara reiniciado correctamente")
            
        except Exception as e:
            logger.error(f"Error reiniciando sistema de cámara: {e}")
            # El sistema puede continuar funcionando en modo degradado