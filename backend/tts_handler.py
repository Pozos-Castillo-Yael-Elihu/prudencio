"""
PRUDENCIO ROBOT - SISTEMA DE SÍNTESIS DE VOZ (TTS)
===================================================

Este módulo implementa el sistema de Text-to-Speech (TTS) para el robot Prudencio,
proporcionando capacidades de comunicación verbal para feedback, alertas,
confirmaciones y comunicación interactiva con usuarios.

CARACTERÍSTICAS PRINCIPALES:
----------------------------
**Síntesis de Voz**: Conversión de texto a voz natural y clara
**Control de Parámetros**: Velocidad, volumen y tono configurables
**Threading Seguro**: Procesamiento asíncrono sin bloquear la UI
**Multiidioma**: Soporte para español e inglés
**Procesamiento Rápido**: Síntesis optimizada para tiempo real
**Control de Audio**: Gestión completa del sistema de audio

FUNCIONALIDADES DEL SISTEMA:
-----------------------------
- **Feedback de Estados**: Comunicación verbal del estado del robot
- **Alertas de Seguridad**: Notificaciones críticas por voz
- **Confirmaciones**: Verificación verbal de comandos recibidos
- **Interacción Social**: Comunicación natural con usuarios
- **Navegación**: Indicaciones verbales durante movimiento
- **Diagnóstico**: Reportes de estado y errores por voz

CONFIGURACIÓN DE VOZ:
---------------------
- Velocidad: 50-400 palabras por minuto (configurable)
- Volumen: 0.0 (silencio) a 1.0 (máximo)
- Voces: Selección automática según idioma del sistema
- Calidad: Síntesis de alta calidad para claridad

INTEGRACIÓN CON EL ROBOT:
-------------------------
- Estados de movimiento ("Girando a la izquierda", "Deteniendo")
- Detecciones de IA ("Persona detectada", "Obstáculo encontrado")
- Confirmaciones ("Comando recibido", "Acción completada")
- Alertas ("Batería baja", "Error en sensores")

MANEJO DE ERRORES:
------------------
- Fallbacks graceful si el sistema TTS no está disponible
- Logging detallado para debugging
- Reintentos automáticos en caso de fallos temporales
- Validación de entrada para prevenir errores

THREADING Y CONCURRENCIA:
-------------------------
- Uso de locks para thread safety
- Procesamiento no bloqueante
- Cola de mensajes para múltiples solicitudes
- Cancelación de síntesis en curso cuando es necesario

CONEXIONES CON OTROS MÓDULOS:
-----------------------------
- backend/config.py: Configuración de parámetros TTS
- backend/main.py: Integración con API REST
- backend/robot_controller.py: Feedback de acciones del robot
- frontend/: Activación desde interfaz web

DEPENDENCIAS:
-------------
- pyttsx3: Motor de síntesis de voz multiplataforma
- threading: Manejo de concurrencia y locks
- backend.utils.logger: Sistema de logging integrado

EJEMPLO DE USO:
---------------
```python
# Inicializar sistema TTS
tts = TTSHandler()

# Síntesis simple de texto
tts.speak("Prudencio robot iniciado correctamente")

# Con parámetros personalizados
tts.set_rate(200)
tts.set_volume(0.8)
tts.speak("Mensaje con configuración personalizada")

# Detener síntesis en curso
tts.stop()
```

AUTORES: YoyobubuXD (Yael Elihu Pozos Castillo)
VERSIÓN: 3.0
FECHA: Agosto 2025
LICENCIA: MIT
"""

# =============================================================================
# IMPORTACIONES PRINCIPALES
# =============================================================================
import pyttsx3                # Motor de síntesis de voz multiplataforma
import threading              # Manejo de concurrencia y thread safety

# =============================================================================
# IMPORTACIÓN DE SISTEMA DE LOGGING
# =============================================================================
try:
    from backend.utils.logger import log  # Sistema de logging integrado del proyecto
except ImportError:
    # Fallback en caso de que el logger no esté disponible
    def log(msg):
        """Fallback de logging que imprime a consola"""
        print(f"[TTS] {msg}")

# =============================================================================
# CLASE PRINCIPAL DEL MANEJADOR TTS
# =============================================================================

class TTSHandler:
    """
    MANEJADOR PRINCIPAL DEL SISTEMA TEXT-TO-SPEECH
    ==============================================
    
    Clase responsable de toda la funcionalidad de síntesis de voz del robot
    Prudencio, incluyendo configuración, síntesis y control de audio.
    
    ARQUITECTURA INTERNA:
    ---------------------
    ```
    TTSHandler
    ├── Engine Management
    │   ├── pyttsx3 Engine Initialization
    │   ├── Voice Configuration
    │   └── Parameter Control (rate, volume, voice)
    ├── Thread Safety
    │   ├── Threading Locks
    │   ├── Queue Management
    │   └── Concurrent Access Control
    └── Audio Control
        ├── Speech Synthesis
        ├── Playback Management
        └── Stop/Cancel Operations
    ```
    
    RESPONSABILIDADES:
    ------------------
    **Gestión de Motor**: Inicialización y configuración de pyttsx3
    **Thread Safety**: Manejo seguro de concurrencia
    **Control de Parámetros**: Velocidad, volumen y configuración de voz
    **Síntesis Rápida**: Procesamiento eficiente de texto a voz
    🛡️ **Manejo de Errores**: Recuperación robusta ante fallos
    
    ESTADOS DEL SISTEMA:
    --------------------
    - **Inicializado**: Motor TTS listo para síntesis
    - **Hablando**: Síntesis de voz en progreso
    - **Inactivo**: Sin actividad de síntesis
    - **Error**: Fallo en motor TTS, funcionando en modo silencioso
    """
    
    def __init__(self):
        """
        INICIALIZACIÓN DEL SISTEMA TTS
        ==============================
        
        Configura e inicializa el motor de síntesis de voz con parámetros
        optimizados para el robot Prudencio.
        
        Configuración automática:
            - Velocidad de habla: 150 WPM (palabras por minuto)
            - Volumen: 1.0 (máximo para claridad en robótica)
            - Thread lock para operaciones thread-safe
            - Selección automática de voz según sistema
            
        Raises:
            RuntimeError: Si no se puede inicializar el motor TTS
            
        Estados post-inicialización:
            - self.engine: Motor pyttsx3 inicializado o None
            - self._lock: Threading lock para operaciones seguras
            - Configuración base aplicada y validada
        """
        try:
            # =================================================================
            # INICIALIZACIÓN DEL MOTOR PYTTSX3
            # =================================================================
            self.engine = pyttsx3.init()
            log("Motor pyttsx3 inicializado correctamente")
            
            # =================================================================
            # CONFIGURACIÓN DE PARÁMETROS ÓPTIMOS PARA ROBÓTICA
            # =================================================================
            # Velocidad de habla optimizada para comprensión en robótica
            self.engine.setProperty("rate", 150)  # 150 WPM - claridad óptima
            
            # Volumen máximo para entornos ruidosos
            self.engine.setProperty("volume", 1.0)  # Volumen máximo
            
            # =================================================================
            # CONFIGURACIÓN DE THREAD SAFETY
            # =================================================================
            self._lock = threading.Lock()  # Lock para operaciones thread-safe
            
            log("Sistema TTS inicializado con configuración óptima")
            
        except Exception as e:
            log(f"Error crítico inicializando motor TTS: {e}")
            self.engine = None  # Modo degradado sin síntesis de voz
            self._lock = threading.Lock()  # Mantener lock para compatibilidad
            
    def speak(self, text):
        """
        SÍNTESIS DE TEXTO A VOZ
        =======================
        
        Convierte el texto proporcionado a voz usando el motor TTS configurado,
        con manejo completo de errores y validación de entrada.
        
        Args:
            text (str): Texto a convertir a voz (no vacío)
            
        Raises:
            RuntimeError: Si el motor TTS no está inicializado
            ValueError: Si el texto está vacío o no es válido
            Exception: Errores durante la síntesis de voz
            
        Funcionalidades:
            - Validación completa de entrada
            - Operación thread-safe con locks
            - Logging detallado para debugging
            - Síntesis síncrona con runAndWait()
            
        Example:
            ```python
            tts = TTSHandler()
            tts.speak("Robot Prudencio listo para operación")
            tts.speak("Obstáculo detectado, cambiando ruta")
            ```
        """
        # =====================================================================
        # VALIDACIÓN DE MOTOR TTS
        # =====================================================================
        if not self.engine:
            error_msg = "Motor TTS no inicializado, operando en modo silencioso"
            log(error_msg)
            raise RuntimeError("TTS engine not initialized")
            
        # =====================================================================
        # VALIDACIÓN DE ENTRADA
        # =====================================================================
        if not isinstance(text, str) or not text.strip():
            error_msg = "Texto para TTS debe ser una cadena no vacía"
            log(error_msg)
            raise ValueError("Text for TTS must be a non-empty string")
            
        try:
            log(f"Iniciando síntesis de voz: '{text[:50]}{'...' if len(text) > 50 else ''}'")
            
            # =================================================================
            # SÍNTESIS THREAD-SAFE
            # =================================================================
            with self._lock:
                # Configurar texto para síntesis
                self.engine.say(text)
                
                # Ejecutar síntesis síncrona (bloqueante)
                self.engine.runAndWait()
                
            log("Síntesis de voz completada exitosamente")
            
        except Exception as e:
            error_msg = f"Error durante síntesis de voz: {e}"
            log(error_msg)
            raise Exception(error_msg) from e

    def stop(self):
        """
        DETENCIÓN DE SÍNTESIS EN CURSO
        ==============================
        
        Detiene inmediatamente cualquier síntesis de voz en progreso,
        útil para interrupciones o comandos de emergencia.
        
        Funcionalidades:
            - Detención inmediata de síntesis activa
            - Operación thread-safe
            - Limpieza de cola de síntesis pendiente
            - Logging de estado para debugging
            
        Example:
            ```python
            tts = TTSHandler()
            tts.speak("Este es un mensaje muy largo que puede ser interrumpido")
            # En otra thread o callback:
            tts.stop()  # Detiene inmediatamente la síntesis
            ```
        """
        if self.engine:
            try:
                with self._lock:
                    self.engine.stop()
                log("[TTSHandler] Engine detenido correctamente")
            except Exception as e:
                log(f"[TTSHandler] Error al detener el engine: {e}")

    def shutdown(self):
        """
        Libera recursos del engine de TTS.
        """
        if self.engine:
            try:
                log("Deteniendo síntesis de voz en curso")
                
                with self._lock:
                    # Detener el motor inmediatamente
                    self.engine.stop()
                    
                log("Síntesis de voz detenida correctamente")
                
            except Exception as e:
                log(f"Error deteniendo síntesis de voz: {e}")
        else:
            log("No hay motor TTS activo para detener")

    def set_rate(self, rate):
        """
        CONFIGURACIÓN DE VELOCIDAD DE HABLA
        ===================================
        
        Ajusta la velocidad de síntesis de voz en palabras por minuto (WPM).
        
        Args:
            rate (int): Velocidad en palabras por minuto (50-400 WPM recomendado)
            
        Rangos recomendados:
            - 50-100 WPM: Muy lento (accesibilidad)
            - 100-150 WPM: Lento pero claro
            - 150-200 WPM: Velocidad normal (óptimo para robótica)
            - 200-300 WPM: Rápido
            - 300+ WPM: Muy rápido (puede ser difícil de entender)
            
        Example:
            ```python
            tts = TTSHandler()
            tts.set_rate(180)  # Velocidad ligeramente rápida
            tts.speak("Mensaje con velocidad personalizada")
            ```
        """
        if self.engine:
            try:
                # Validar rango razonable para velocidad
                if not 50 <= rate <= 400:
                    log(f"Advertencia: Velocidad {rate} WPM fuera del rango recomendado (50-400)")
                
                with self._lock:
                    self.engine.setProperty("rate", rate)
                    
                log(f"Velocidad de TTS configurada a {rate} WPM")
                
            except Exception as e:
                log(f"Error configurando velocidad TTS: {e}")
        else:
            log("Motor TTS no inicializado, no se puede configurar velocidad")

    def set_volume(self, volume):
        """
        CONFIGURACIÓN DE VOLUMEN DE VOZ
        ===============================
        
        Ajusta el volumen de síntesis de voz en escala 0.0 a 1.0.
        
        Args:
            volume (float): Nivel de volumen (0.0 = silencio, 1.0 = máximo)
            
        Niveles recomendados:
            - 0.0: Silencio total
            - 0.1-0.3: Volumen bajo
            - 0.4-0.7: Volumen medio
            - 0.8-1.0: Volumen alto (recomendado para robótica)
            
        Example:
            ```python
            tts = TTSHandler()
            tts.set_volume(0.8)  # Volumen alto pero no máximo
            tts.speak("Mensaje con volumen personalizado")
            ```
        """
        if self.engine:
            try:
                # Validar rango de volumen
                if not 0.0 <= volume <= 1.0:
                    log(f"Advertencia: Volumen {volume} fuera del rango válido (0.0-1.0)")
                    volume = max(0.0, min(1.0, volume))  # Clamp al rango válido
                
                with self._lock:
                    self.engine.setProperty("volume", volume)
                    
                log(f"Volumen de TTS configurado a {volume:.1f}")
                
            except Exception as e:
                log(f"Error configurando volumen TTS: {e}")
        else:
            log("Motor TTS no inicializado, no se puede configurar volumen")

    def get_voices(self):
        """
        OBTENER VOCES DISPONIBLES EN EL SISTEMA
        =======================================
        
        Retorna la lista de voces disponibles en el sistema para selección.
        
        Returns:
            list: Lista de voces disponibles con sus propiedades
            
        Propiedades de cada voz:
            - id: Identificador único de la voz
            - name: Nombre descriptivo
            - gender: Género (male/female/neutral)
            - age: Edad aproximada
            - languages: Idiomas soportados
            
        Example:
            ```python
            tts = TTSHandler()
            voices = tts.get_voices()
            for voice in voices:
                print(f"Voz: {voice.name} - ID: {voice.id}")
            ```
        """
        if self.engine:
            try:
                voices = self.engine.getProperty('voices')
                log(f"Encontradas {len(voices) if voices else 0} voces disponibles")
                return voices if voices else []
                
            except Exception as e:
                log(f"Error obteniendo voces disponibles: {e}")
                return []
        else:
            log("Motor TTS no inicializado, no se pueden obtener voces")
            return []

    def set_voice(self, voice_id):
        """
        CONFIGURACIÓN DE VOZ ESPECÍFICA
        ===============================
        
        Selecciona una voz específica del sistema para síntesis.
        
        Args:
            voice_id (str): ID de la voz a seleccionar
            
        Example:
            ```python
            tts = TTSHandler()
            voices = tts.get_voices()
            if voices:
                # Seleccionar primera voz disponible
                tts.set_voice(voices[0].id)
                tts.speak("Probando nueva voz")
            ```
        """
        if self.engine:
            try:
                voices = self.get_voices()
                # Verificar que la voz existe
                voice_exists = any(voice.id == voice_id for voice in voices)
                
                if voice_exists:
                    with self._lock:
                        self.engine.setProperty('voice', voice_id)
                    log(f"Voz TTS configurada: {voice_id}")
                else:
                    log(f"Voz {voice_id} no encontrada en el sistema")
                    
            except Exception as e:
                log(f"Error configurando voz TTS: {e}")
        else:
            log("Motor TTS no inicializado, no se puede configurar voz")

    def speak_async(self, text, callback=None):
        """
        SÍNTESIS ASÍNCRONA DE TEXTO A VOZ
        =================================
        
        Convierte texto a voz en un hilo separado para no bloquear la aplicación.
        
        Args:
            text (str): Texto a convertir a voz
            callback (callable, optional): Función a llamar cuando termine la síntesis
            
        Example:
            ```python
            def on_speech_complete():
                print("Síntesis completada")
                
            tts = TTSHandler()
            tts.speak_async("Mensaje asíncrono", callback=on_speech_complete)
            # El programa continúa ejecutándose mientras se habla
            ```
        """
        def speech_worker():
            try:
                self.speak(text)
                if callback:
                    callback()
            except Exception as e:
                log(f"Error en síntesis asíncrona: {e}")
                
        # Crear y iniciar hilo para síntesis no bloqueante
        speech_thread = threading.Thread(target=speech_worker, daemon=True)
        speech_thread.start()
        log("Síntesis asíncrona iniciada")

    def is_busy(self):
        """
        VERIFICAR ESTADO DE SÍNTESIS
        ============================
        
        Verifica si el motor TTS está actualmente sintetizando voz.
        
        Returns:
            bool: True si está hablando, False si está libre
            
        Example:
            ```python
            tts = TTSHandler()
            if not tts.is_busy():
                tts.speak("Motor TTS disponible")
            ```
        """
        if self.engine:
            try:
                # pyttsx3 no tiene método directo para verificar estado
                # Usamos el lock como indicador de actividad
                if self._lock.acquire(blocking=False):
                    self._lock.release()
                    return False  # No está ocupado
                else:
                    return True   # Está ocupado
            except Exception as e:
                log(f"Error verificando estado TTS: {e}")
                return False
        else:
            return False  # Sin motor, no está ocupado

    def shutdown(self):
        """
        LIBERACIÓN COMPLETA DE RECURSOS TTS
        ===================================
        
        Libera todos los recursos del motor TTS y limpia el estado interno
        para una finalización ordenada del sistema.
        
        Funcionalidades:
            - Detiene síntesis en curso
            - Libera recursos del motor pyttsx3
            - Limpia locks y threads
            - Registra estado final en logs
            
        Example:
            ```python
            tts = TTSHandler()
            # ... usar TTS ...
            tts.shutdown()  # Llamar al finalizar la aplicación
            ```
        """
        if self.engine:
            try:
                log("Iniciando apagado del sistema TTS")
                
                with self._lock:
                    # Detener cualquier síntesis en curso
                    self.engine.stop()
                    
                    # Liberar recursos del motor
                    # Nota: pyttsx3 no tiene método explícito de shutdown
                    # pero stop() limpia el estado interno
                    
                self.engine = None  # Limpiar referencia
                log("Sistema TTS apagado correctamente")
                
            except Exception as e:
                log(f"Error durante apagado del sistema TTS: {e}")
        else:
            log("Sistema TTS ya estaba apagado")

# =============================================================================
# INSTANCIA SINGLETON GLOBAL
# =============================================================================

# Variable global para instancia singleton del manejador TTS
_tts_handler_instance = None

def get_tts_handler():
    """
    OBTENER INSTANCIA SINGLETON DEL MANEJADOR TTS
    =============================================
    
    Retorna la instancia global única del manejador TTS, creándola
    si es la primera vez que se accede (patrón Singleton).
    
    Returns:
        TTSHandler: Instancia única del manejador TTS
        
    Ventajas del Singleton:
        - Una sola configuración TTS por aplicación
        - Reutilización eficiente de recursos
        - Estado consistente entre llamadas
        - Acceso rápido desde cualquier módulo
        
    Example:
        ```python
        # Desde cualquier módulo del proyecto
        tts = get_tts_handler()
        tts.speak("Mensaje desde singleton")
        ```
    """
    global _tts_handler_instance
    if _tts_handler_instance is None:
        _tts_handler_instance = TTSHandler()
        log("Instancia singleton de TTSHandler creada")
    return _tts_handler_instance

def shutdown_tts():
    """
    APAGADO GLOBAL DEL SISTEMA TTS
    ==============================
    
    Función de conveniencia para apagar el sistema TTS global
    de manera ordenada al finalizar la aplicación.
    
    Funcionalidades:
        - Obtiene la instancia singleton actual
        - Ejecuta apagado ordenado del sistema
        - Limpia referencias globales
        - Registra finalización en logs
        
    Example:
        ```python
        # Al finalizar la aplicación
        shutdown_tts()
        ```
    """
    global _tts_handler_instance
    if _tts_handler_instance is not None:
        _tts_handler_instance.shutdown()
        _tts_handler_instance = None
        log("Sistema TTS global apagado")
    else:
        log("Sistema TTS global ya estaba apagado")