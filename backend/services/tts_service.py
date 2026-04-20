"""
Servicio de Text-to-Speech (TTS) para Prudencio.

Este módulo maneja:
- Conversión de texto a voz
- Múltiples idiomas
- Control de velocidad y volumen
- Queue de mensajes
- Estado del sistema de audio
"""

import asyncio
import logging
import threading
import time
from datetime import datetime
from typing import Dict, Any, List, Optional, Union
from enum import Enum
import queue

try:
    import pyttsx3
    TTS_AVAILABLE = True
except ImportError:
    TTS_AVAILABLE = False
    logging.warning("pyttsx3 no disponible, usando modo simulación")

from backend.utils.logger import get_logger
from backend.config import get_config

logger = get_logger(__name__)


class TTSStatus(Enum):
    """Estados del servicio TTS."""
    IDLE = "idle"
    SPEAKING = "speaking"
    PAUSED = "paused"
    ERROR = "error"
    INITIALIZING = "initializing"


class TTSMessage:
    """Representa un mensaje TTS en la cola."""
    
    def __init__(self, text: str, language: str = "es", speed: float = 1.0, 
                 volume: float = 0.8, priority: int = 1):
        self.text = text
        self.language = language
        self.speed = speed
        self.volume = volume
        self.priority = priority
        self.created_at = datetime.now()
        self.id = f"tts_{int(time.time() * 1000)}"


class TTSService:
    """Servicio principal de Text-to-Speech."""
    
    def __init__(self):
        """Inicializa el servicio TTS."""
        self.engine = None
        self.status = TTSStatus.INITIALIZING
        self.message_queue = queue.PriorityQueue()
        self.current_message = None
        self.is_running = True
        self.worker_thread = None
        
        # Configuración
        self.default_language = "es"
        self.default_speed = 1.0
        self.default_volume = 0.8
        
        # Estadísticas
        self.stats = {
            "messages_processed": 0,
            "total_characters": 0,
            "avg_processing_time": 0.0,
            "last_activity": None,
            "errors": 0
        }
        
        # Idiomas soportados
        self.supported_languages = {
            "es": "Spanish",
            "en": "English",
            "fr": "French",
            "de": "German",
            "it": "Italian",
            "pt": "Portuguese"
        }
        
        self._initialize()
    
    def _initialize(self):
        """Inicializa el motor TTS."""
        try:
            if not TTS_AVAILABLE:
                logger.warning("TTS en modo simulación - pyttsx3 no disponible")
                self.status = TTSStatus.IDLE
                return
            
            self.engine = pyttsx3.init()
            
            # Configurar propiedades básicas
            self._configure_engine()
            
            # Iniciar worker thread
            self.worker_thread = threading.Thread(target=self._worker, daemon=True)
            self.worker_thread.start()
            
            self.status = TTSStatus.IDLE
            logger.info("Servicio TTS inicializado correctamente")
            
        except Exception as e:
            logger.error(f"Error inicializando TTS: {e}")
            self.status = TTSStatus.ERROR
    
    def _configure_engine(self):
        """Configura las propiedades del motor TTS."""
        if not self.engine:
            return
        
        try:
            # Configurar velocidad
            self.engine.setProperty('rate', int(200 * self.default_speed))
            
            # Configurar volumen
            self.engine.setProperty('volume', self.default_volume)
            
            # Intentar configurar voz en español
            voices = self.engine.getProperty('voices')
            spanish_voice = None
            
            for voice in voices:
                if 'spanish' in voice.name.lower() or 'es' in voice.id.lower():
                    spanish_voice = voice
                    break
            
            if spanish_voice:
                self.engine.setProperty('voice', spanish_voice.id)
                logger.info(f"Voz configurada: {spanish_voice.name}")
            else:
                logger.warning("No se encontró voz en español, usando voz por defecto")
                
        except Exception as e:
            logger.error(f"Error configurando motor TTS: {e}")
    
    def _worker(self):
        """Worker thread que procesa la cola de mensajes TTS."""
        logger.info("Worker TTS iniciado")
        
        while self.is_running:
            try:
                # Obtener mensaje de la cola (timeout de 1 segundo)
                try:
                    priority, message = self.message_queue.get(timeout=1.0)
                except queue.Empty:
                    continue
                
                self.current_message = message
                self.status = TTSStatus.SPEAKING
                
                start_time = time.time()
                
                # Procesar mensaje de forma síncrona en el worker thread
                self._process_message_sync(message)
                
                # Actualizar estadísticas
                processing_time = time.time() - start_time
                self._update_stats(message, processing_time)
                
                self.current_message = None
                self.status = TTSStatus.IDLE
                
                # Marcar tarea como completada
                self.message_queue.task_done()
                
            except Exception as e:
                logger.error(f"Error en worker TTS: {e}")
                self.status = TTSStatus.ERROR
                self.stats["errors"] += 1
                
                # Pausa antes de continuar en caso de error
                time.sleep(1)
    
    def _process_message_sync(self, message: TTSMessage):
        """Procesa un mensaje TTS de forma síncrona (para el worker thread)."""
        try:
            if not TTS_AVAILABLE or not self.engine:
                # Modo simulación
                logger.info(f"[TTS Simulado] Reproduciendo: '{message.text[:50]}...'")
                # Simular tiempo de reproducción basado en longitud del texto
                duration = len(message.text) * 0.1  # ~100ms por carácter
                time.sleep(min(duration, 10))  # Máximo 10 segundos
                return
            
            # Configurar propiedades específicas del mensaje
            self.engine.setProperty('rate', int(200 * message.speed))
            self.engine.setProperty('volume', message.volume)
            
            # Reproducir texto
            logger.info(f"Reproduciendo TTS: '{message.text[:50]}...'")
            
            # Ejecutar TTS de forma síncrona
            self._speak_text(message.text)
            
        except Exception as e:
            logger.error(f"Error procesando mensaje TTS: {e}")
            raise

    async def _process_message(self, message: TTSMessage):
        """Procesa un mensaje TTS individual (versión asíncrona para uso directo)."""
        try:
            if not TTS_AVAILABLE or not self.engine:
                # Modo simulación
                logger.info(f"[TTS Simulado] Reproduciendo: '{message.text[:50]}...'")
                # Simular tiempo de reproducción basado en longitud del texto
                duration = len(message.text) * 0.1  # ~100ms por carácter
                await asyncio.sleep(min(duration, 10))  # Máximo 10 segundos
                return
            
            # Configurar propiedades específicas del mensaje
            self.engine.setProperty('rate', int(200 * message.speed))
            self.engine.setProperty('volume', message.volume)
            
            # Reproducir texto
            logger.info(f"Reproduciendo TTS: '{message.text[:50]}...'")
            
            # Usar runAndWait de forma asíncrona
            loop = asyncio.get_event_loop()
            await loop.run_in_executor(None, self._speak_text, message.text)
            
        except Exception as e:
            logger.error(f"Error procesando mensaje TTS: {e}")
            raise
    
    def _speak_text(self, text: str):
        """Ejecuta el TTS de forma síncrona."""
        try:
            self.engine.say(text)
            self.engine.runAndWait()
        except Exception as e:
            logger.error(f"Error en reproducción TTS: {e}")
            raise
    
    def _update_stats(self, message: TTSMessage, processing_time: float):
        """Actualiza las estadísticas del servicio."""
        self.stats["messages_processed"] += 1
        self.stats["total_characters"] += len(message.text)
        self.stats["last_activity"] = datetime.now().isoformat()
        
        # Calcular promedio móvil del tiempo de procesamiento
        total = self.stats["messages_processed"]
        current_avg = self.stats["avg_processing_time"]
        self.stats["avg_processing_time"] = (
            (current_avg * (total - 1) + processing_time) / total
        )
    
    async def speak(self, text: str, language: str = None, speed: float = None, 
                   volume: float = None, priority: int = 1) -> str:
        """
        Añade un mensaje a la cola de TTS.
        
        Args:
            text: Texto a reproducir
            language: Código de idioma (opcional)
            speed: Velocidad de reproducción (opcional)
            volume: Volumen (opcional)
            priority: Prioridad del mensaje (menor número = mayor prioridad)
            
        Returns:
            ID del mensaje añadido a la cola
        """
        if not text or not text.strip():
            raise ValueError("El texto no puede estar vacío")
        
        # Usar valores por defecto si no se especifican
        language = language or self.default_language
        speed = speed or self.default_speed
        volume = volume or self.default_volume
        
        # Validar idioma
        if language not in self.supported_languages:
            logger.warning(f"Idioma {language} no soportado, usando {self.default_language}")
            language = self.default_language
        
        # Crear mensaje
        message = TTSMessage(
            text=text.strip(),
            language=language,
            speed=speed,
            volume=volume,
            priority=priority
        )
        
        # Añadir a la cola (menor número = mayor prioridad)
        self.message_queue.put((priority, message))
        
        logger.info(f"Mensaje TTS añadido a cola: {message.id}")
        return message.id
    
    async def speak_immediate(self, text: str, **kwargs) -> str:
        """Habla inmediatamente con prioridad alta."""
        return await self.speak(text, priority=0, **kwargs)
    
    async def clear_queue(self):
        """Limpia la cola de mensajes pendientes."""
        try:
            # Crear una nueva cola vacía
            with self.message_queue.mutex:
                self.message_queue.queue.clear()
            
            logger.info("Cola de TTS limpiada")
            
        except Exception as e:
            logger.error(f"Error limpiando cola TTS: {e}")
    
    async def pause(self):
        """Pausa la reproducción TTS."""
        try:
            if self.status == TTSStatus.SPEAKING:
                self.status = TTSStatus.PAUSED
                if self.engine and TTS_AVAILABLE:
                    # Intentar pausar el motor si es posible
                    try:
                        # pyttsx3 no tiene pausa nativa, así que paramos y guardaremos el estado
                        self.engine.stop()
                    except:
                        pass
                logger.info("TTS pausado")
        except Exception as e:
            logger.error(f"Error pausando TTS: {e}")

    async def resume(self):
        """Reanuda la reproducción TTS."""
        try:
            if self.status == TTSStatus.PAUSED:
                self.status = TTSStatus.IDLE  # Volverá a procesarse desde la cola
                logger.info("TTS reanudado")
        except Exception as e:
            logger.error(f"Error reanudando TTS: {e}")
    
    async def stop(self):
        """Detiene la reproducción actual y limpia la cola."""
        try:
            await self.clear_queue()
            
            if self.engine and TTS_AVAILABLE:
                # Intentar detener el motor
                try:
                    self.engine.stop()
                except:
                    pass
            
            self.status = TTSStatus.IDLE
            self.current_message = None
            
            logger.info("TTS detenido")
            
        except Exception as e:
            logger.error(f"Error deteniendo TTS: {e}")
    
    async def get_status(self) -> Dict[str, Any]:
        """Obtiene el estado actual del servicio TTS."""
        try:
            # Obtener tamaño de cola de forma segura
            try:
                queue_size = self.message_queue.qsize()
            except Exception:
                queue_size = 0
            
            # Información del mensaje actual
            current_msg_info = None
            if self.current_message:
                text_preview = self.current_message.text
                if len(text_preview) > 50:
                    text_preview = text_preview[:50] + "..."
                
                current_msg_info = {
                    "id": self.current_message.id,
                    "text_preview": text_preview,
                    "language": self.current_message.language
                }
            
            status_info = {
                "status": self.status.value,
                "available": TTS_AVAILABLE,
                "engine_initialized": self.engine is not None,
                "worker_running": self.worker_thread is not None and self.worker_thread.is_alive(),
                "queue_size": queue_size,
                "current_message": current_msg_info,
                "configuration": {
                    "default_language": self.default_language,
                    "default_speed": self.default_speed,
                    "default_volume": self.default_volume,
                    "supported_languages": list(self.supported_languages.keys())
                },
                "statistics": self.stats.copy(),
                "last_update": datetime.now().isoformat()
            }
            
            return status_info
            
        except Exception as e:
            logger.error(f"Error obteniendo estado TTS: {e}")
            return {
                "status": "error",
                "error": str(e),
                "available": TTS_AVAILABLE,
                "last_update": datetime.now().isoformat()
            }
    
    async def get_voices(self) -> List[Dict[str, Any]]:
        """Obtiene la lista de voces disponibles."""
        if not self.engine or not TTS_AVAILABLE:
            return []
        
        try:
            voices = self.engine.getProperty('voices')
            voice_list = []
            
            for voice in voices:
                voice_info = {
                    "id": voice.id,
                    "name": voice.name,
                    "languages": getattr(voice, 'languages', []),
                    "gender": getattr(voice, 'gender', 'unknown'),
                    "age": getattr(voice, 'age', 'unknown')
                }
                voice_list.append(voice_info)
            
            return voice_list
            
        except Exception as e:
            logger.error(f"Error obteniendo voces: {e}")
            return []
    
    async def set_voice(self, voice_id: str) -> bool:
        """Establece la voz a usar."""
        if not self.engine or not TTS_AVAILABLE:
            return False
        
        try:
            voices = self.engine.getProperty('voices')
            for voice in voices:
                if voice.id == voice_id:
                    self.engine.setProperty('voice', voice_id)
                    logger.info(f"Voz cambiada a: {voice.name}")
                    return True
            
            logger.warning(f"Voz {voice_id} no encontrada")
            return False
            
        except Exception as e:
            logger.error(f"Error estableciendo voz: {e}")
            return False
    
    async def cleanup(self):
        """Limpia recursos del servicio."""
        try:
            logger.info("Iniciando limpieza del servicio TTS...")
            self.is_running = False
            
            # Limpiar la cola
            await self.clear_queue()
            
            # Esperar a que termine el worker thread
            if self.worker_thread and self.worker_thread.is_alive():
                self.worker_thread.join(timeout=5)
                if self.worker_thread.is_alive():
                    logger.warning("Worker thread no terminó en el tiempo esperado")
            
            # Detener el motor TTS
            if self.engine and TTS_AVAILABLE:
                try:
                    self.engine.stop()
                except Exception as e:
                    logger.warning(f"Error deteniendo motor TTS: {e}")
            
            self.status = TTSStatus.IDLE
            logger.info("Servicio TTS limpiado correctamente")
            
        except Exception as e:
            logger.error(f"Error en cleanup TTS: {e}")

    def __del__(self):
        """Destructor para asegurar limpieza de recursos."""
        try:
            if hasattr(self, 'is_running'):
                self.is_running = False
            if hasattr(self, 'engine') and self.engine and TTS_AVAILABLE:
                try:
                    self.engine.stop()
                except:
                    pass
        except:
            pass


# Instancia global del servicio (singleton)
_tts_service_instance = None

def get_tts_service() -> TTSService:
    """Obtiene la instancia singleton del servicio TTS."""
    global _tts_service_instance
    if _tts_service_instance is None:
        _tts_service_instance = TTSService()
    return _tts_service_instance
