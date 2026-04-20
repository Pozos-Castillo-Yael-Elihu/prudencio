"""
PRUDENCIO ROBOT - MODELO DE RECONOCIMIENTO DE VOZ AVANZADO
==========================================================

Implementación completa del sistema de reconocimiento de voz usando:
- Vosk para reconocimiento offline robusto
- SpeechRecognition con múltiples engines
- Google Speech API como respaldo cloud
- Whisper de OpenAI para máxima precisión
- Sistema de comandos de voz específicos para el robot

CARACTERÍSTICAS:
- Reconocimiento en tiempo real
- Múltiples idiomas (español, inglés, etc.)
- Comandos de robot predefinidos
- Modo offline y online
- Filtrado de ruido y mejora de audio
- Sistema de confianza y validación

COMANDOS SOPORTADOS:
- Movimiento: "adelante", "atrás", "izquierda", "derecha", "parar"
- Velocidad: "rápido", "lento", "normal"
- Funciones: "tomar foto", "grabar video", "encender luz"
- Control: "iniciar", "pausar", "reiniciar", "apagar"

AUTORES: YoyobubuXD (Yael Elihu Pozos Castillo)
VERSIÓN: 3.0 - Agosto 2025
"""

import json
import logging
import asyncio
import threading
import queue
import time
import re
import os
from typing import List, Dict, Optional, Tuple, Union, Callable
from concurrent.futures import ThreadPoolExecutor
import numpy as np
import warnings

# Suprimir warnings
warnings.filterwarnings('ignore')

try:
    import vosk
    VOSK_AVAILABLE = True
except ImportError:
    VOSK_AVAILABLE = False
    print("[VoiceRecognitionModel] Vosk no disponible")

try:
    import pyaudio
    PYAUDIO_AVAILABLE = True
except ImportError:
    PYAUDIO_AVAILABLE = False
    print("[VoiceRecognitionModel] PyAudio no disponible")

try:
    import speech_recognition as sr
    SPEECH_RECOGNITION_AVAILABLE = True
except ImportError:
    SPEECH_RECOGNITION_AVAILABLE = False
    print("[VoiceRecognitionModel] SpeechRecognition no disponible")

try:
    import whisper
    WHISPER_AVAILABLE = True
except ImportError:
    WHISPER_AVAILABLE = False
    print("[VoiceRecognitionModel] Whisper no disponible")

# Configurar logging
logger = logging.getLogger(__name__)

class RobotCommands:
    """Definición de comandos específicos del robot."""
    
    # Comandos de movimiento
    MOVEMENT_COMMANDS = {
        'forward': ['adelante', 'avanza', 'forward', 'muévete hacia adelante', 've hacia adelante'],
        'backward': ['atrás', 'retrocede', 'backward', 'muévete hacia atrás', 've hacia atrás'],
        'left': ['izquierda', 'gira izquierda', 'left', 'turn left', 'hacia la izquierda'],
        'right': ['derecha', 'gira derecha', 'right', 'turn right', 'hacia la derecha'],
        'stop': ['parar', 'stop', 'detente', 'alto', 'detener', 'para']
    }
    
    # Comandos de velocidad
    SPEED_COMMANDS = {
        'fast': ['rápido', 'fast', 'veloz', 'rápidamente', 'más rápido'],
        'slow': ['lento', 'slow', 'despacio', 'lentamente', 'más lento'],
        'normal': ['normal', 'medium', 'moderado', 'velocidad normal']
    }
    
    # Comandos de funciones
    FUNCTION_COMMANDS = {
        'photo': ['foto', 'photo', 'tomar foto', 'take photo', 'captura'],
        'video': ['video', 'grabar', 'record', 'grabar video', 'filmación'],
        'light': ['luz', 'light', 'encender luz', 'turn on light', 'iluminar'],
        'scan': ['escanear', 'scan', 'revisar', 'inspeccionar', 'buscar']
    }
    
    # Comandos de control del sistema
    SYSTEM_COMMANDS = {
        'start': ['iniciar', 'start', 'comenzar', 'empezar', 'activar'],
        'pause': ['pausar', 'pause', 'esperar', 'detener temporalmente'],
        'restart': ['reiniciar', 'restart', 'volver a empezar', 'reset'],
        'shutdown': ['apagar', 'shutdown', 'terminar', 'desactivar', 'finalizar']
    }
    
    @classmethod
    def get_all_commands(cls) -> Dict[str, List[str]]:
        """Retorna todos los comandos disponibles."""
        all_commands = {}
        all_commands.update(cls.MOVEMENT_COMMANDS)
        all_commands.update(cls.SPEED_COMMANDS)
        all_commands.update(cls.FUNCTION_COMMANDS)
        all_commands.update(cls.SYSTEM_COMMANDS)
        return all_commands
    
    @classmethod
    def parse_command(cls, text: str) -> Dict[str, any]:
        """
        Analiza texto y extrae comandos del robot.
        
        Args:
            text: Texto a analizar
            
        Returns:
            Dict con comando interpretado
        """
        if not text:
            return {'action': None, 'category': None, 'confidence': 0.0}
        
        text_lower = text.lower().strip()
        all_commands = cls.get_all_commands()
        
        best_match = None
        best_confidence = 0.0
        best_category = None
        
        # Buscar coincidencias exactas o parciales
        for action, phrases in all_commands.items():
            for phrase in phrases:
                phrase_lower = phrase.lower()
                
                # Coincidencia exacta
                if phrase_lower == text_lower:
                    return {
                        'action': action,
                        'category': cls._get_category(action),
                        'confidence': 1.0,
                        'matched_phrase': phrase,
                        'original_text': text
                    }
                
                # Coincidencia parcial
                if phrase_lower in text_lower or text_lower in phrase_lower:
                    confidence = len(phrase_lower) / max(len(text_lower), len(phrase_lower))
                    if confidence > best_confidence:
                        best_match = action
                        best_confidence = confidence
                        best_category = cls._get_category(action)
        
        return {
            'action': best_match,
            'category': best_category,
            'confidence': best_confidence,
            'matched_phrase': text if best_match else None,
            'original_text': text
        }
    
    @classmethod
    def _get_category(cls, action: str) -> str:
        """Determina la categoría de un comando."""
        if action in cls.MOVEMENT_COMMANDS:
            return 'movement'
        elif action in cls.SPEED_COMMANDS:
            return 'speed'
        elif action in cls.FUNCTION_COMMANDS:
            return 'function'
        elif action in cls.SYSTEM_COMMANDS:
            return 'system'
        return 'unknown'

class AudioProcessor:
    """Procesamiento de audio para mejorar reconocimiento."""
    
    @staticmethod
    def enhance_audio(audio_data: np.ndarray, 
                     sample_rate: int = 16000) -> np.ndarray:
        """
        Mejora la calidad del audio para mejor reconocimiento.
        
        Args:
            audio_data: Datos de audio como array numpy
            sample_rate: Frecuencia de muestreo
            
        Returns:
            Audio mejorado
        """
        try:
            # Normalización
            audio_data = audio_data.astype(np.float32)
            audio_data = audio_data / np.max(np.abs(audio_data))
            
            # Filtro simple de ruido (muy básico)
            # En una implementación real usarías librerías como librosa
            mean_val = np.mean(np.abs(audio_data))
            audio_data[np.abs(audio_data) < mean_val * 0.1] = 0
            
            return audio_data
            
        except Exception as e:
            logger.warning(f"Error mejorando audio: {e}")
            return audio_data
    
    @staticmethod
    def detect_speech_activity(audio_data: np.ndarray,
                              threshold: float = 0.02) -> bool:
        """
        Detecta si hay actividad de voz en el audio.
        
        Args:
            audio_data: Datos de audio
            threshold: Umbral de energía para detectar voz
            
        Returns:
            True si se detecta actividad de voz
        """
        try:
            energy = np.mean(np.abs(audio_data))
            return energy > threshold
        except:
            return False

class VoiceRecognitionModel:
    """Modelo avanzado de reconocimiento de voz."""
    
    def __init__(self,
                 model_path: Optional[str] = None,
                 language: str = "es",
                 use_cloud: bool = True,
                 confidence_threshold: float = 0.7,
                 simulation: bool = False):
        """
        Inicializa el modelo de reconocimiento de voz.
        
        Args:
            model_path: Ruta al modelo Vosk
            language: Idioma principal ("es", "en")
            use_cloud: Si usar servicios cloud como respaldo
            confidence_threshold: Umbral mínimo de confianza
            simulation: Modo simulación
        """
        self.simulation = simulation
        self.language = language
        self.use_cloud = use_cloud
        self.confidence_threshold = confidence_threshold
        self.is_listening = False
        
        # Cola para comunicación entre hilos
        self.audio_queue = queue.Queue()
        self.result_queue = queue.Queue()
        
        # Modelos y reconocedores
        self.vosk_model = None
        self.vosk_recognizer = None
        self.sr_recognizer = None
        self.whisper_model = None
        
        # Audio
        self.audio_interface = None
        self.audio_stream = None
        self.audio_thread = None
        
        # Estadísticas
        self.recognition_stats = {
            'total_recognitions': 0,
            'successful_recognitions': 0,
            'commands_recognized': 0,
            'average_confidence': 0.0
        }
        
        # ThreadPool para operaciones asíncronas
        self.executor = ThreadPoolExecutor(max_workers=2)
        
        # Inicializar componentes
        if not self.simulation:
            self._initialize_components(model_path)
        
        logger.info(f"VoiceRecognitionModel inicializado - Idioma: {language}, Simulación: {simulation}")
    
    def _initialize_components(self, model_path: Optional[str]):
        """Inicializa los componentes de reconocimiento."""
        try:
            # Inicializar Vosk
            if VOSK_AVAILABLE and model_path and os.path.exists(model_path):
                self._initialize_vosk(model_path)
            
            # Inicializar SpeechRecognition
            if SPEECH_RECOGNITION_AVAILABLE:
                self._initialize_speech_recognition()
            
            # Inicializar PyAudio
            if PYAUDIO_AVAILABLE:
                self._initialize_audio()
            
            # Inicializar Whisper (opcional, consume memoria)
            # if WHISPER_AVAILABLE:
            #     self._initialize_whisper()
                
        except Exception as e:
            logger.error(f"Error inicializando componentes: {e}")
    
    def _initialize_vosk(self, model_path: str):
        """Inicializa el modelo Vosk."""
        try:
            self.vosk_model = vosk.Model(model_path)
            self.vosk_recognizer = vosk.KaldiRecognizer(self.vosk_model, 16000)
            logger.info(f"Vosk inicializado con modelo: {model_path}")
        except Exception as e:
            logger.error(f"Error inicializando Vosk: {e}")
    
    def _initialize_speech_recognition(self):
        """Inicializa SpeechRecognition."""
        try:
            self.sr_recognizer = sr.Recognizer()
            # Ajustar parámetros para mejor reconocimiento
            self.sr_recognizer.energy_threshold = 300
            self.sr_recognizer.dynamic_energy_threshold = True
            self.sr_recognizer.pause_threshold = 0.8
            logger.info("SpeechRecognition inicializado")
        except Exception as e:
            logger.error(f"Error inicializando SpeechRecognition: {e}")
    
    def _initialize_audio(self):
        """Inicializa la interfaz de audio."""
        try:
            self.audio_interface = pyaudio.PyAudio()
            logger.info("PyAudio inicializado")
        except Exception as e:
            logger.error(f"Error inicializando PyAudio: {e}")
    
    def _initialize_whisper(self):
        """Inicializa Whisper (opcional)."""
        try:
            self.whisper_model = whisper.load_model("base")
            logger.info("Whisper inicializado")
        except Exception as e:
            logger.error(f"Error inicializando Whisper: {e}")
    
    def start_listening(self, 
                       callback: Optional[Callable] = None,
                       continuous: bool = True):
        """
        Inicia la escucha continua de audio.
        
        Args:
            callback: Función a llamar cuando se reconoce texto
            continuous: Si mantener escucha continua
        """
        if self.simulation:
            logger.info("Modo simulación: escucha simulada iniciada")
            return
        
        if self.is_listening:
            logger.warning("Ya se está escuchando")
            return
        
        if not self.audio_interface:
            logger.error("Audio no inicializado")
            return
        
        try:
            # Configurar stream de audio
            self.audio_stream = self.audio_interface.open(
                format=pyaudio.paInt16,
                channels=1,
                rate=16000,
                input=True,
                frames_per_buffer=8192,
                stream_callback=self._audio_callback if continuous else None
            )
            
            self.is_listening = True
            
            if continuous:
                # Iniciar hilo de procesamiento
                self.audio_thread = threading.Thread(
                    target=self._continuous_recognition_loop,
                    args=(callback,),
                    daemon=True
                )
                self.audio_thread.start()
                self.audio_stream.start_stream()
            
            logger.info("Escucha iniciada")
            
        except Exception as e:
            logger.error(f"Error iniciando escucha: {e}")
            self.is_listening = False
    
    def stop_listening(self):
        """Detiene la escucha de audio."""
        self.is_listening = False
        
        try:
            if self.audio_stream:
                self.audio_stream.stop_stream()
                self.audio_stream.close()
                self.audio_stream = None
            
            if self.audio_thread:
                self.audio_thread.join(timeout=2)
            
            logger.info("Escucha detenida")
            
        except Exception as e:
            logger.error(f"Error deteniendo escucha: {e}")
    
    def _audio_callback(self, in_data, frame_count, time_info, status):
        """Callback para el stream de audio."""
        try:
            self.audio_queue.put(in_data)
        except:
            pass
        return (None, pyaudio.paContinue)
    
    def _continuous_recognition_loop(self, callback: Optional[Callable]):
        """Loop principal de reconocimiento continuo."""
        while self.is_listening:
            try:
                # Obtener datos de audio
                if not self.audio_queue.empty():
                    audio_data = self.audio_queue.get()
                    
                    # Procesar con Vosk si está disponible
                    if self.vosk_recognizer:
                        result = self._process_with_vosk(audio_data)
                        if result and callback:
                            callback(result)
                
                time.sleep(0.1)  # Pequeña pausa para no sobrecargar CPU
                
            except Exception as e:
                logger.error(f"Error en loop de reconocimiento: {e}")
                time.sleep(1)
    
    def recognize_once(self, 
                      timeout: float = 5.0,
                      phrase_time_limit: Optional[float] = None) -> Dict:
        """
        Reconoce una frase una sola vez.
        
        Args:
            timeout: Tiempo máximo de espera
            phrase_time_limit: Límite de tiempo por frase
            
        Returns:
            Dict con resultado de reconocimiento
        """
        if self.simulation:
            return self._get_simulation_result()
        
        if not self.sr_recognizer:
            return {'text': '', 'confidence': 0.0, 'method': 'error', 'error': 'No recognizer available'}
        
        try:
            with sr.Microphone() as source:
                # Ajustar al ruido ambiente
                self.sr_recognizer.adjust_for_ambient_noise(source, duration=0.5)
                
                # Escuchar audio
                logger.info("Escuchando...")
                audio = self.sr_recognizer.listen(
                    source, 
                    timeout=timeout,
                    phrase_time_limit=phrase_time_limit
                )
                
                # Intentar reconocimiento con diferentes métodos
                return self._recognize_audio_multiple_methods(audio)
                
        except sr.WaitTimeoutError:
            return {'text': '', 'confidence': 0.0, 'method': 'timeout', 'error': 'Timeout'}
        except Exception as e:
            logger.error(f"Error en reconocimiento único: {e}")
            return {'text': '', 'confidence': 0.0, 'method': 'error', 'error': str(e)}
    
    async def recognize_once_async(self, 
                                  timeout: float = 5.0) -> Dict:
        """Versión asíncrona de recognize_once."""
        loop = asyncio.get_event_loop()
        result = await loop.run_in_executor(
            self.executor,
            self.recognize_once,
            timeout
        )
        return result
    
    def _recognize_audio_multiple_methods(self, audio) -> Dict:
        """Intenta reconocimiento con múltiples métodos en orden de preferencia."""
        methods = []
        
        # Método 1: Google Speech (cloud, alta precisión)
        if self.use_cloud:
            methods.append(('google', self._recognize_with_google))
        
        # Método 2: Sphinx (offline, rápido)
        methods.append(('sphinx', self._recognize_with_sphinx))
        
        # Método 3: Whisper (offline, muy preciso pero lento)
        if self.whisper_model:
            methods.append(('whisper', self._recognize_with_whisper))
        
        # Intentar cada método
        for method_name, method_func in methods:
            try:
                result = method_func(audio)
                if result['text'] and result['confidence'] >= self.confidence_threshold:
                    # Analizar comandos de robot
                    command_info = RobotCommands.parse_command(result['text'])
                    result.update(command_info)
                    
                    self._update_stats(result)
                    return result
            except Exception as e:
                logger.warning(f"Error con método {method_name}: {e}")
                continue
        
        # Si ningún método funcionó
        return {'text': '', 'confidence': 0.0, 'method': 'failed', 'error': 'All methods failed'}
    
    def _recognize_with_google(self, audio) -> Dict:
        """Reconocimiento con Google Speech API."""
        try:
            text = self.sr_recognizer.recognize_google(
                audio, 
                language=f"{self.language}-{self.language.upper()}"
            )
            return {'text': text, 'confidence': 0.9, 'method': 'google'}
        except Exception as e:
            raise Exception(f"Google recognition failed: {e}")
    
    def _recognize_with_sphinx(self, audio) -> Dict:
        """Reconocimiento con CMU Sphinx (offline)."""
        try:
            text = self.sr_recognizer.recognize_sphinx(audio)
            return {'text': text, 'confidence': 0.7, 'method': 'sphinx'}
        except Exception as e:
            raise Exception(f"Sphinx recognition failed: {e}")
    
    def _recognize_with_whisper(self, audio) -> Dict:
        """Reconocimiento con Whisper (offline, alta precisión)."""
        try:
            # Convertir audio a formato requerido por Whisper
            audio_data = np.frombuffer(audio.get_raw_data(), dtype=np.int16).astype(np.float32) / 32768.0
            
            result = self.whisper_model.transcribe(audio_data, language=self.language)
            text = result['text'].strip()
            
            # Whisper no proporciona confidence directamente, estimamos basado en longitud
            confidence = min(0.95, 0.6 + len(text) * 0.01)
            
            return {'text': text, 'confidence': confidence, 'method': 'whisper'}
        except Exception as e:
            raise Exception(f"Whisper recognition failed: {e}")
    
    def _process_with_vosk(self, audio_data) -> Optional[Dict]:
        """Procesa audio con Vosk."""
        try:
            if self.vosk_recognizer.AcceptWaveform(audio_data):
                result = json.loads(self.vosk_recognizer.Result())
                text = result.get("text", "").strip()
                
                if text:
                    # Analizar comando
                    command_info = RobotCommands.parse_command(text)
                    
                    return {
                        'text': text,
                        'confidence': 0.8,  # Vosk no proporciona confidence
                        'method': 'vosk',
                        **command_info
                    }
            
        except Exception as e:
            logger.error(f"Error procesando con Vosk: {e}")
        
        return None
    
    def _get_simulation_result(self) -> Dict:
        """Genera resultado simulado para testing."""
        import random
        
        simulated_commands = [
            "adelante", "atrás", "izquierda", "derecha", "parar",
            "tomar foto", "iniciar", "pausar", "luz"
        ]
        
        text = random.choice(simulated_commands)
        command_info = RobotCommands.parse_command(text)
        
        return {
            'text': text,
            'confidence': 0.85,
            'method': 'simulation',
            **command_info
        }
    
    def _update_stats(self, result: Dict):
        """Actualiza estadísticas de reconocimiento."""
        self.recognition_stats['total_recognitions'] += 1
        
        if result.get('text'):
            self.recognition_stats['successful_recognitions'] += 1
        
        if result.get('action'):
            self.recognition_stats['commands_recognized'] += 1
        
        # Actualizar confianza promedio
        conf = result.get('confidence', 0.0)
        total = self.recognition_stats['total_recognitions']
        prev_avg = self.recognition_stats['average_confidence']
        self.recognition_stats['average_confidence'] = (
            (prev_avg * (total - 1) + conf) / total
        )
    
    def get_recognition_stats(self) -> Dict:
        """Obtiene estadísticas de reconocimiento."""
        stats = self.recognition_stats.copy()
        
        if stats['total_recognitions'] > 0:
            stats['success_rate'] = (
                stats['successful_recognitions'] / stats['total_recognitions']
            )
            stats['command_rate'] = (
                stats['commands_recognized'] / stats['total_recognitions']
            )
        
        return stats
    
    def test_microphone(self) -> Dict:
        """Prueba el micrófono y retorna información del sistema de audio."""
        if self.simulation:
            return {
                'microphone_working': True,
                'audio_devices': ['Simulation Device'],
                'default_device': 'Simulation Device',
                'test_result': 'Simulation mode - microphone test passed'
            }
        
        try:
            if not self.audio_interface:
                return {'microphone_working': False, 'error': 'Audio interface not initialized'}
            
            # Listar dispositivos de audio
            devices = []
            default_device = None
            
            for i in range(self.audio_interface.get_device_count()):
                device_info = self.audio_interface.get_device_info_by_index(i)
                if device_info['maxInputChannels'] > 0:
                    devices.append(device_info['name'])
                    if i == self.audio_interface.get_default_input_device_info()['index']:
                        default_device = device_info['name']
            
            # Prueba básica de grabación
            try:
                test_stream = self.audio_interface.open(
                    format=pyaudio.paInt16,
                    channels=1,
                    rate=16000,
                    input=True,
                    frames_per_buffer=1024
                )
                
                # Grabar brevemente
                data = test_stream.read(1024)
                test_stream.close()
                
                # Verificar que hay datos
                has_signal = len(data) > 0 and max(data) > 0
                
                return {
                    'microphone_working': has_signal,
                    'audio_devices': devices,
                    'default_device': default_device,
                    'test_result': 'Microphone test passed' if has_signal else 'No audio signal detected'
                }
                
            except Exception as e:
                return {
                    'microphone_working': False,
                    'audio_devices': devices,
                    'default_device': default_device,
                    'test_result': f'Microphone test failed: {e}'
                }
                
        except Exception as e:
            return {
                'microphone_working': False,
                'error': f'Error testing microphone: {e}'
            }
    
    def __del__(self):
        """Cleanup al destruir el objeto."""
        self.stop_listening()
        
        if hasattr(self, 'audio_interface') and self.audio_interface:
            try:
                self.audio_interface.terminate()
            except:
                pass
        
        if hasattr(self, 'executor'):
            self.executor.shutdown(wait=False)
# =============================================================================
# CLASES DE COMPATIBILIDAD Y FACTORY
# =============================================================================

class VoiceRecognizer:
    """Clase de compatibilidad con la interfaz anterior."""
    
    def __init__(self, 
                 model_path: Optional[str] = None,
                 simulation: bool = False):
        """
        Inicializa el reconocedor de voz.
        
        Args:
            model_path: Ruta al modelo Vosk (opcional)
            simulation: Modo simulación
        """
        self.simulation = simulation
        self.model = VoiceRecognitionModel(
            model_path=model_path,
            simulation=simulation
        )
    
    def listen(self, partial: bool = False) -> Optional[str]:
        """
        Escucha y reconoce comandos de voz (método de compatibilidad).
        
        Args:
            partial: Si retornar resultados parciales
            
        Returns:
            Texto reconocido o None
        """
        if self.simulation:
            import random
            commands = ["adelante", "atrás", "parar", "foto", None]
            return random.choice(commands)
        
        try:
            result = self.model.recognize_once(timeout=2.0)
            return result.get('text') if result.get('text') else None
        except:
            return None
    
    def close(self):
        """Libera recursos."""
        if hasattr(self.model, 'stop_listening'):
            self.model.stop_listening()

class VoiceRecognitionFactory:
    """Factory para crear instancias del reconocedor de voz."""
    
    @staticmethod
    def create_recognizer(config: Dict = None) -> VoiceRecognitionModel:
        """
        Crea una instancia del reconocedor con configuración específica.
        
        Args:
            config: Diccionario de configuración
            
        Returns:
            Instancia de VoiceRecognitionModel
        """
        if config is None:
            config = {}
        
        return VoiceRecognitionModel(
            model_path=config.get('model_path'),
            language=config.get('language', 'es'),
            use_cloud=config.get('use_cloud', True),
            confidence_threshold=config.get('confidence_threshold', 0.7),
            simulation=config.get('simulation', False)
        )

# =============================================================================
# FUNCIONES DE UTILIDAD
# =============================================================================

def recognize_voice_command(timeout: float = 5.0,
                           language: str = "es",
                           simulation: bool = False,
                           config: Dict = None) -> Dict:
    """
    Reconoce un comando de voz y lo analiza.
    
    Args:
        timeout: Tiempo máximo de espera
        language: Idioma a usar
        simulation: Modo simulación
        config: Configuración adicional
        
    Returns:
        Dict con comando reconocido y analizado
    """
    if config is None:
        config = {
            'language': language,
            'simulation': simulation
        }
    
    recognizer = VoiceRecognitionFactory.create_recognizer(config)
    result = recognizer.recognize_once(timeout=timeout)
    
    return result

async def recognize_voice_command_async(timeout: float = 5.0,
                                       language: str = "es",
                                       simulation: bool = False,
                                       config: Dict = None) -> Dict:
    """
    Versión asíncrona de recognize_voice_command.
    
    Args:
        timeout: Tiempo máximo de espera
        language: Idioma a usar
        simulation: Modo simulación
        config: Configuración adicional
        
    Returns:
        Dict con comando reconocido y analizado
    """
    if config is None:
        config = {
            'language': language,
            'simulation': simulation
        }
    
    recognizer = VoiceRecognitionFactory.create_recognizer(config)
    result = await recognizer.recognize_once_async(timeout=timeout)
    
    return result

def start_continuous_listening(callback: Callable[[Dict], None],
                              language: str = "es",
                              simulation: bool = False,
                              config: Dict = None) -> VoiceRecognitionModel:
    """
    Inicia escucha continua con callback.
    
    Args:
        callback: Función a llamar con cada reconocimiento
        language: Idioma a usar
        simulation: Modo simulación
        config: Configuración adicional
        
    Returns:
        Instancia del reconocedor (para poder detenerlo)
    """
    if config is None:
        config = {
            'language': language,
            'simulation': simulation
        }
    
    recognizer = VoiceRecognitionFactory.create_recognizer(config)
    
    def enhanced_callback(result):
        """Callback mejorado que analiza comandos."""
        if result and result.get('text'):
            command_info = RobotCommands.parse_command(result['text'])
            result.update(command_info)
            callback(result)
    
    recognizer.start_listening(callback=enhanced_callback, continuous=True)
    return recognizer

# =============================================================================
# UTILIDADES DE COMANDOS
# =============================================================================

def parse_robot_command(text: str) -> Dict:
    """
    Analiza texto y extrae comandos del robot.
    
    Args:
        text: Texto a analizar
        
    Returns:
        Dict con comando interpretado
    """
    return RobotCommands.parse_command(text)

def get_available_commands() -> Dict[str, List[str]]:
    """
    Obtiene todos los comandos disponibles.
    
    Returns:
        Dict con todos los comandos organizados por categoría
    """
    return RobotCommands.get_all_commands()

def validate_command(command: Dict, 
                    required_confidence: float = 0.7) -> bool:
    """
    Valida si un comando es suficientemente confiable.
    
    Args:
        command: Dict con información del comando
        required_confidence: Confianza mínima requerida
        
    Returns:
        True si el comando es válido
    """
    return (
        command.get('action') is not None and
        command.get('confidence', 0.0) >= required_confidence
    )

# =============================================================================
# CONFIGURACIONES PREDEFINIDAS
# =============================================================================

def get_default_config() -> Dict:
    """Configuración por defecto."""
    return {
        'model_path': None,
        'language': 'es',
        'use_cloud': True,
        'confidence_threshold': 0.7,
        'simulation': False
    }

def get_offline_config() -> Dict:
    """Configuración para funcionamiento offline."""
    return {
        'model_path': 'models/vosk-model-es',
        'language': 'es',
        'use_cloud': False,
        'confidence_threshold': 0.6,
        'simulation': False
    }

def get_high_accuracy_config() -> Dict:
    """Configuración para máxima precisión."""
    return {
        'model_path': 'models/vosk-model-es',
        'language': 'es',
        'use_cloud': True,
        'confidence_threshold': 0.8,
        'simulation': False
    }

def get_robot_control_config() -> Dict:
    """Configuración específica para control del robot."""
    return {
        'model_path': 'models/vosk-model-es',
        'language': 'es',
        'use_cloud': True,
        'confidence_threshold': 0.75,
        'simulation': False
    }

# =============================================================================
# UTILIDADES DE TESTING
# =============================================================================

def test_voice_recognition(duration: int = 10,
                          language: str = "es") -> Dict:
    """
    Prueba el sistema de reconocimiento de voz.
    
    Args:
        duration: Duración de la prueba en segundos
        language: Idioma a usar
        
    Returns:
        Reporte de la prueba
    """
    print(f"Iniciando prueba de reconocimiento de voz por {duration} segundos...")
    
    recognizer = VoiceRecognitionModel(language=language, simulation=False)
    
    # Probar micrófono
    mic_test = recognizer.test_microphone()
    print(f"Prueba de micrófono: {mic_test}")
    
    if not mic_test.get('microphone_working'):
        return {
            'success': False,
            'error': 'Micrófono no funciona correctamente',
            'details': mic_test
        }
    
    # Realizar reconocimientos de prueba
    results = []
    
    for i in range(3):
        print(f"Prueba {i+1}/3: Diga un comando...")
        try:
            result = recognizer.recognize_once(timeout=duration/3)
            results.append(result)
            print(f"Reconocido: {result}")
        except Exception as e:
            print(f"Error en prueba {i+1}: {e}")
            results.append({'error': str(e)})
    
    # Análisis de resultados
    successful_tests = len([r for r in results if r.get('text')])
    command_tests = len([r for r in results if r.get('action')])
    
    return {
        'success': successful_tests > 0,
        'total_tests': len(results),
        'successful_recognitions': successful_tests,
        'recognized_commands': command_tests,
        'results': results,
        'microphone_test': mic_test,
        'stats': recognizer.get_recognition_stats()
    }

# =============================================================================
# EJEMPLO DE USO
# =============================================================================

if __name__ == "__main__":
    # Ejemplo de uso completo
    import asyncio
    import time
    
    def command_callback(result):
        """Callback para procesar comandos reconocidos."""
        print(f"Comando reconocido: {result}")
        
        if result.get('action'):
            print(f"Acción: {result['action']} (Categoría: {result['category']})")
            print(f"Confianza: {result['confidence']:.2f}")
    
    async def main():
        print("=== DEMO DEL SISTEMA DE RECONOCIMIENTO DE VOZ ===")
        
        # Crear reconocedor
        recognizer = VoiceRecognitionModel(simulation=True)
        
        # Prueba de reconocimiento único
        print("\n1. Reconocimiento único simulado:")
        result = await recognizer.recognize_once_async()
        print(f"Resultado: {result}")
        
        # Mostrar comandos disponibles
        print("\n2. Comandos disponibles:")
        commands = get_available_commands()
        for category, cmd_list in commands.items():
            print(f"  {category}: {', '.join(cmd_list[:3])}...")
        
        # Estadísticas
        print("\n3. Estadísticas:")
        stats = recognizer.get_recognition_stats()
        print(f"  Total reconocimientos: {stats['total_recognitions']}")
        print(f"  Comandos reconocidos: {stats['commands_recognized']}")
        
        # Función de utilidad
        print("\n4. Función de utilidad:")
        util_result = await recognize_voice_command_async(simulation=True)
        print(f"  Resultado: {util_result}")
        
        print("\n=== FIN DEL DEMO ===")
    
    # Ejecutar ejemplo
    asyncio.run(main())