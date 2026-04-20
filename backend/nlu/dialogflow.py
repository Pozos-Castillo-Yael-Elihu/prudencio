"""
Servicio de integración con Google Dialogflow para NLU en el proyecto Prudencio.
Maneja el procesamiento de lenguaje natural para comandos de voz y texto.
"""

import asyncio
import json
import logging
from datetime import datetime
from typing import Dict, List, Optional, Any, Union
from enum import Enum
from dataclasses import dataclass
import uuid

try:
    from google.cloud import dialogflow
    DIALOGFLOW_AVAILABLE = True
except ImportError:
    DIALOGFLOW_AVAILABLE = False
    
logger = logging.getLogger(__name__)

class IntentConfidence(float, Enum):
    """Niveles de confianza para intents."""
    VERY_LOW = 0.3
    LOW = 0.5
    MEDIUM = 0.7
    HIGH = 0.85
    VERY_HIGH = 0.95

class LanguageCode(str, Enum):
    """Códigos de idioma soportados."""
    SPANISH = "es"
    ENGLISH = "en"
    FRENCH = "fr"
    GERMAN = "de"
    PORTUGUESE = "pt"

@dataclass
class DialogflowConfig:
    """Configuración para Dialogflow."""
    project_id: str = "prudencio-robot"
    language_code: LanguageCode = LanguageCode.SPANISH
    session_timeout: int = 300  # 5 minutos
    credentials_path: Optional[str] = None
    location: str = "global"
    agent_id: Optional[str] = None
    environment: str = "draft"
    min_confidence: float = 0.5

@dataclass
class NLUIntent:
    """Estructura de un intent detectado."""
    name: str
    display_name: str
    confidence: float
    parameters: Dict[str, Any]
    fulfillment_text: str
    action: Optional[str] = None
    contexts: List[str] = None
    is_end_conversation: bool = False
    
    def __post_init__(self):
        if self.contexts is None:
            self.contexts = []

@dataclass
class NLUResponse:
    """Respuesta completa del sistema NLU."""
    session_id: str
    query_text: str
    intent: Optional[NLUIntent]
    fulfillment_text: str
    confidence: float
    language_code: str
    timestamp: datetime
    contexts: List[Dict[str, Any]]
    alternative_intents: List[NLUIntent] = None
    
    def __post_init__(self):
        if self.alternative_intents is None:
            self.alternative_intents = []

class DialogflowService:
    """
    Servicio principal para integración con Google Dialogflow.
    
    Maneja la detección de intents, extracción de entidades y generación
    de respuestas contextuales para el robot Prudencio.
    """
    
    def __init__(self, config: DialogflowConfig = None):
        """
        Inicializa el servicio Dialogflow.
        
        Args:
            config: Configuración de Dialogflow
        """
        self.config = config or DialogflowConfig()
        self.sessions_client = None
        self.active_sessions: Dict[str, Dict[str, Any]] = {}
        self.intent_history: List[NLUResponse] = []
        self.fallback_responses = self._load_fallback_responses()
        
        # Comandos específicos del robot Prudencio
        self.robot_intents = {
            "move.forward": {"action": "robot_move", "direction": "forward"},
            "move.backward": {"action": "robot_move", "direction": "backward"}, 
            "move.left": {"action": "robot_move", "direction": "left"},
            "move.right": {"action": "robot_move", "direction": "right"},
            "move.stop": {"action": "robot_stop"},
            "camera.activate": {"action": "camera_on"},
            "camera.deactivate": {"action": "camera_off"},
            "camera.capture": {"action": "camera_capture"},
            "status.request": {"action": "get_status"},
            "greeting": {"action": "greeting_response"},
            "goodbye": {"action": "goodbye_response"},
            "emergency.stop": {"action": "emergency_stop"}
        }
        
        logger.info(f"Dialogflow service initialized for project: {self.config.project_id}")

    async def initialize(self) -> bool:
        """
        Inicializa el cliente de Dialogflow.
        
        Returns:
            bool: True si la inicialización fue exitosa
        """
        try:
            if not DIALOGFLOW_AVAILABLE:
                logger.warning("Google Cloud Dialogflow not available, using simulation mode")
                return await self._initialize_simulation_mode()
            
            # Configurar credenciales si se proporcionan
            if self.config.credentials_path:
                import os
                os.environ['GOOGLE_APPLICATION_CREDENTIALS'] = self.config.credentials_path
            
            # Crear cliente de sesiones
            self.sessions_client = dialogflow.SessionsClient()
            
            # Verificar conexión con un intent de prueba
            await self._test_connection()
            
            logger.info("Dialogflow client initialized successfully")
            return True
            
        except Exception as e:
            logger.error(f"Failed to initialize Dialogflow client: {e}")
            return await self._initialize_simulation_mode()

    async def detect_intent(self, session_id: str, text_input: str, 
                           language_code: LanguageCode = None) -> NLUResponse:
        """
        Detecta el intent de un texto de entrada.
        
        Args:
            session_id: ID de la sesión de conversación
            text_input: Texto a analizar
            language_code: Código de idioma (opcional)
            
        Returns:
            NLUResponse: Respuesta con intent detectado
        """
        try:
            language_code = language_code or self.config.language_code
            
            if not self.sessions_client:
                return await self._simulate_intent_detection(session_id, text_input, language_code)
            
            # Construir ruta de sesión
            session_path = self.sessions_client.session_path(
                self.config.project_id, session_id
            )
            
            # Preparar query input
            text_input_obj = dialogflow.TextInput(
                text=text_input,
                language_code=language_code.value
            )
            query_input = dialogflow.QueryInput(text=text_input_obj)
            
            # Incluir contextos activos si existen
            contexts = self._get_active_contexts(session_id)
            
            # Realizar detección de intent
            response = await asyncio.get_event_loop().run_in_executor(
                None,
                lambda: self.sessions_client.detect_intent(
                    request={
                        "session": session_path,
                        "query_input": query_input,
                        "query_params": dialogflow.QueryParameters(
                            contexts=contexts
                        ) if contexts else None
                    }
                )
            )
            
            # Procesar respuesta
            nlu_response = await self._process_dialogflow_response(
                session_id, text_input, response, language_code
            )
            
            # Actualizar historial
            self.intent_history.append(nlu_response)
            if len(self.intent_history) > 100:  # Mantener últimas 100 respuestas
                self.intent_history = self.intent_history[-50:]
            
            # Actualizar contexto de sesión
            await self._update_session_context(session_id, nlu_response)
            
            return nlu_response
            
        except Exception as e:
            logger.error(f"Intent detection error for session {session_id}: {e}")
            return await self._create_fallback_response(session_id, text_input, language_code)

    async def detect_intent_audio(self, session_id: str, audio_data: bytes,
                                 language_code: LanguageCode = None) -> NLUResponse:
        """
        Detecta intent desde audio.
        
        Args:
            session_id: ID de la sesión
            audio_data: Datos de audio en bytes
            language_code: Código de idioma
            
        Returns:
            NLUResponse: Respuesta con intent detectado
        """
        try:
            language_code = language_code or self.config.language_code
            
            if not self.sessions_client:
                return await self._simulate_audio_intent(session_id, audio_data, language_code)
            
            # Construir ruta de sesión
            session_path = self.sessions_client.session_path(
                self.config.project_id, session_id
            )
            
            # Configurar input de audio
            audio_input = dialogflow.AudioInput(
                audio=audio_data,
                config=dialogflow.InputAudioConfig(
                    audio_encoding=dialogflow.AudioEncoding.AUDIO_ENCODING_LINEAR_16,
                    language_code=language_code.value,
                    sample_rate_hertz=16000
                )
            )
            query_input = dialogflow.QueryInput(audio_config=audio_input)
            
            # Realizar detección
            response = await asyncio.get_event_loop().run_in_executor(
                None,
                lambda: self.sessions_client.detect_intent(
                    request={
                        "session": session_path,
                        "query_input": query_input
                    }
                )
            )
            
            # Procesar respuesta
            transcript = response.query_result.query_text
            nlu_response = await self._process_dialogflow_response(
                session_id, transcript, response, language_code
            )
            
            return nlu_response
            
        except Exception as e:
            logger.error(f"Audio intent detection error for session {session_id}: {e}")
            return await self._create_fallback_response(session_id, "[audio input]", language_code)

    async def get_robot_action(self, intent_name: str, parameters: Dict[str, Any] = None) -> Dict[str, Any]:
        """
        Convierte un intent en una acción específica del robot.
        
        Args:
            intent_name: Nombre del intent detectado
            parameters: Parámetros extraídos
            
        Returns:
            Dict: Acción del robot con parámetros
        """
        try:
            parameters = parameters or {}
            
            # Buscar intent en comandos del robot
            if intent_name in self.robot_intents:
                robot_action = self.robot_intents[intent_name].copy()
                robot_action.update(parameters)
                
                logger.info(f"Robot action generated: {robot_action}")
                return robot_action
            
            # Intent personalizado o desconocido
            return {
                "action": "unknown_intent",
                "intent_name": intent_name,
                "parameters": parameters,
                "message": f"Intent '{intent_name}' no está mapeado a una acción del robot"
            }
            
        except Exception as e:
            logger.error(f"Error generating robot action for intent {intent_name}: {e}")
            return {
                "action": "error",
                "error": str(e),
                "intent_name": intent_name
            }

    async def create_session(self, user_id: str = None) -> str:
        """
        Crea una nueva sesión de conversación.
        
        Args:
            user_id: ID del usuario (opcional)
            
        Returns:
            str: ID de la sesión creada
        """
        session_id = f"session_{user_id or 'anonymous'}_{uuid.uuid4().hex[:8]}"
        
        self.active_sessions[session_id] = {
            "user_id": user_id,
            "created_at": datetime.now(),
            "last_activity": datetime.now(),
            "contexts": [],
            "intent_count": 0,
            "language": self.config.language_code.value
        }
        
        logger.info(f"New conversation session created: {session_id}")
        return session_id

    async def close_session(self, session_id: str) -> bool:
        """
        Cierra una sesión de conversación.
        
        Args:
            session_id: ID de la sesión a cerrar
            
        Returns:
            bool: True si se cerró exitosamente
        """
        try:
            if session_id in self.active_sessions:
                session_data = self.active_sessions.pop(session_id)
                logger.info(f"Session {session_id} closed after {session_data['intent_count']} intents")
                return True
            else:
                logger.warning(f"Session {session_id} not found for closing")
                return False
                
        except Exception as e:
            logger.error(f"Error closing session {session_id}: {e}")
            return False

    async def get_session_info(self, session_id: str) -> Optional[Dict[str, Any]]:
        """
        Obtiene información de una sesión.
        
        Args:
            session_id: ID de la sesión
            
        Returns:
            Dict: Información de la sesión o None si no existe
        """
        return self.active_sessions.get(session_id)

    async def cleanup_expired_sessions(self, timeout_minutes: int = None):
        """
        Limpia sesiones expiradas.
        
        Args:
            timeout_minutes: Tiempo límite en minutos
        """
        timeout_minutes = timeout_minutes or (self.config.session_timeout // 60)
        current_time = datetime.now()
        expired_sessions = []
        
        for session_id, session_data in self.active_sessions.items():
            time_diff = current_time - session_data['last_activity']
            if time_diff.total_seconds() > (timeout_minutes * 60):
                expired_sessions.append(session_id)
        
        for session_id in expired_sessions:
            await self.close_session(session_id)
        
        if expired_sessions:
            logger.info(f"Cleaned up {len(expired_sessions)} expired sessions")

    # Métodos auxiliares internos
    
    async def _process_dialogflow_response(self, session_id: str, query_text: str,
                                         response: Any, language_code: LanguageCode) -> NLUResponse:
        """Procesa la respuesta de Dialogflow."""
        query_result = response.query_result
        
        # Extraer intent principal
        intent = None
        if query_result.intent.name:
            intent = NLUIntent(
                name=query_result.intent.name.split('/')[-1],
                display_name=query_result.intent.display_name,
                confidence=query_result.intent_detection_confidence,
                parameters=dict(query_result.parameters),
                fulfillment_text=query_result.fulfillment_text,
                action=query_result.action if query_result.action else None,
                contexts=[ctx.name for ctx in query_result.output_contexts]
            )
        
        # Crear respuesta NLU
        return NLUResponse(
            session_id=session_id,
            query_text=query_text,
            intent=intent,
            fulfillment_text=query_result.fulfillment_text,
            confidence=query_result.intent_detection_confidence,
            language_code=language_code.value,
            timestamp=datetime.now(),
            contexts=[{"name": ctx.name, "parameters": dict(ctx.parameters)} 
                     for ctx in query_result.output_contexts]
        )

    async def _simulate_intent_detection(self, session_id: str, text_input: str,
                                       language_code: LanguageCode) -> NLUResponse:
        """Simula detección de intent cuando Dialogflow no está disponible."""
        # Mapeo básico para simulación
        simulation_intents = {
            "adelante": "move.forward",
            "forward": "move.forward",
            "atrás": "move.backward", 
            "backward": "move.backward",
            "izquierda": "move.left",
            "left": "move.left",
            "derecha": "move.right",
            "right": "move.right",
            "parar": "move.stop",
            "stop": "move.stop",
            "detener": "move.stop",
            "cámara": "camera.activate",
            "camera": "camera.activate",
            "foto": "camera.capture",
            "picture": "camera.capture",
            "estado": "status.request",
            "status": "status.request",
            "hola": "greeting",
            "hello": "greeting",
            "adiós": "goodbye",
            "goodbye": "goodbye",
            "emergencia": "emergency.stop",
            "emergency": "emergency.stop"
        }
        
        # Buscar intent más probable
        text_lower = text_input.lower()
        intent_name = None
        confidence = 0.6
        
        for keyword, mapped_intent in simulation_intents.items():
            if keyword in text_lower:
                intent_name = mapped_intent
                confidence = 0.8
                break
        
        if not intent_name:
            intent_name = "default.fallback"
            confidence = 0.3
        
        # Crear intent simulado
        intent = NLUIntent(
            name=intent_name,
            display_name=intent_name.replace(".", " ").title(),
            confidence=confidence,
            parameters={},
            fulfillment_text=self._get_fulfillment_text(intent_name, language_code),
            action=self.robot_intents.get(intent_name, {}).get("action")
        )
        
        return NLUResponse(
            session_id=session_id,
            query_text=text_input,
            intent=intent,
            fulfillment_text=intent.fulfillment_text,
            confidence=confidence,
            language_code=language_code.value,
            timestamp=datetime.now(),
            contexts=[]
        )

    async def _simulate_audio_intent(self, session_id: str, audio_data: bytes,
                                   language_code: LanguageCode) -> NLUResponse:
        """Simula detección de intent desde audio."""
        # En simulación, tratar como texto genérico
        return await self._simulate_intent_detection(
            session_id, "[audio command]", language_code
        )

    async def _create_fallback_response(self, session_id: str, query_text: str,
                                      language_code: LanguageCode) -> NLUResponse:
        """Crea una respuesta de fallback."""
        fallback_text = self.fallback_responses.get(
            language_code.value, 
            "Lo siento, no entendí el comando. ¿Puedes repetirlo?"
        )
        
        intent = NLUIntent(
            name="default.fallback",
            display_name="Fallback",
            confidence=0.1,
            parameters={},
            fulfillment_text=fallback_text,
            action="fallback"
        )
        
        return NLUResponse(
            session_id=session_id,
            query_text=query_text,
            intent=intent,
            fulfillment_text=fallback_text,
            confidence=0.1,
            language_code=language_code.value,
            timestamp=datetime.now(),
            contexts=[]
        )

    def _get_fulfillment_text(self, intent_name: str, language_code: LanguageCode) -> str:
        """Obtiene texto de respuesta para un intent."""
        responses = {
            "es": {
                "move.forward": "Moviéndome hacia adelante",
                "move.backward": "Moviéndome hacia atrás",
                "move.left": "Girando a la izquierda",
                "move.right": "Girando a la derecha",
                "move.stop": "Deteniéndome",
                "camera.activate": "Activando cámara",
                "camera.capture": "Tomando fotografía",
                "status.request": "Aquí tienes mi estado actual",
                "greeting": "¡Hola! Soy Prudencio, ¿en qué puedo ayudarte?",
                "goodbye": "¡Hasta luego! Que tengas un buen día",
                "emergency.stop": "¡Parada de emergencia activada!",
                "default.fallback": "No entendí el comando. ¿Puedes repetir?"
            },
            "en": {
                "move.forward": "Moving forward",
                "move.backward": "Moving backward", 
                "move.left": "Turning left",
                "move.right": "Turning right",
                "move.stop": "Stopping",
                "camera.activate": "Activating camera",
                "camera.capture": "Taking picture",
                "status.request": "Here's my current status",
                "greeting": "Hello! I'm Prudencio, how can I help you?",
                "goodbye": "Goodbye! Have a great day",
                "emergency.stop": "Emergency stop activated!",
                "default.fallback": "I didn't understand. Can you repeat?"
            }
        }
        
        lang_responses = responses.get(language_code.value, responses["en"])
        return lang_responses.get(intent_name, "Comando procesado")

    def _load_fallback_responses(self) -> Dict[str, str]:
        """Carga respuestas de fallback por idioma."""
        return {
            "es": "Lo siento, no entendí el comando. ¿Puedes repetirlo de otra manera?",
            "en": "Sorry, I didn't understand the command. Can you rephrase it?",
            "fr": "Désolé, je n'ai pas compris la commande. Pouvez-vous la reformuler?",
            "de": "Entschuldigung, ich habe den Befehl nicht verstanden. Können Sie ihn umformulieren?",
            "pt": "Desculpe, não entendi o comando. Pode reformular?"
        }

    def _get_active_contexts(self, session_id: str) -> List[Any]:
        """Obtiene contextos activos para una sesión."""
        if session_id in self.active_sessions:
            return self.active_sessions[session_id].get("contexts", [])
        return []

    async def _update_session_context(self, session_id: str, nlu_response: NLUResponse):
        """Actualiza el contexto de una sesión."""
        if session_id in self.active_sessions:
            session = self.active_sessions[session_id]
            session["last_activity"] = datetime.now()
            session["intent_count"] += 1
            session["contexts"] = nlu_response.contexts

    async def _test_connection(self):
        """Prueba la conexión con Dialogflow."""
        try:
            # Realizar una detección de intent de prueba
            test_session = await self.create_session("test")
            await self.detect_intent(test_session, "test connection")
            await self.close_session(test_session)
            logger.debug("Dialogflow connection test successful")
        except Exception as e:
            logger.warning(f"Dialogflow connection test failed: {e}")
            raise

    async def _initialize_simulation_mode(self) -> bool:
        """Inicializa modo simulación."""
        logger.info("Dialogflow simulation mode initialized")
        return True

    # Métodos de información y estadísticas
    
    def get_service_info(self) -> Dict[str, Any]:
        """Obtiene información del servicio."""
        return {
            "project_id": self.config.project_id,
            "language_code": self.config.language_code.value,
            "active_sessions": len(self.active_sessions),
            "intent_history": len(self.intent_history),
            "robot_intents": len(self.robot_intents),
            "dialogflow_available": DIALOGFLOW_AVAILABLE,
            "min_confidence": self.config.min_confidence
        }

    def get_intent_statistics(self) -> Dict[str, Any]:
        """Obtiene estadísticas de intents."""
        if not self.intent_history:
            return {"total_intents": 0}
        
        total_intents = len(self.intent_history)
        successful_intents = sum(1 for resp in self.intent_history 
                               if resp.confidence >= self.config.min_confidence)
        
        # Intents más comunes
        intent_counts = {}
        for response in self.intent_history:
            if response.intent:
                intent_name = response.intent.name
                intent_counts[intent_name] = intent_counts.get(intent_name, 0) + 1
        
        most_common = sorted(intent_counts.items(), key=lambda x: x[1], reverse=True)[:5]
        
        return {
            "total_intents": total_intents,
            "successful_intents": successful_intents,
            "success_rate": successful_intents / total_intents if total_intents > 0 else 0,
            "average_confidence": sum(resp.confidence for resp in self.intent_history) / total_intents,
            "most_common_intents": most_common,
            "unique_intents": len(intent_counts)
        }

    async def cleanup(self):
        """Limpia recursos del servicio."""
        try:
            logger.info("Cleaning up Dialogflow service")
            
            # Cerrar todas las sesiones activas
            session_ids = list(self.active_sessions.keys())
            for session_id in session_ids:
                await self.close_session(session_id)
            
            # Limpiar historial
            self.intent_history.clear()
            
            self.sessions_client = None
            logger.info("Dialogflow service cleanup completed")
            
        except Exception as e:
            logger.error(f"Dialogflow cleanup error: {e}")

    def __str__(self) -> str:
        """Representación string del servicio."""
        return f"DialogflowService(project={self.config.project_id}, sessions={len(self.active_sessions)})"

    def __repr__(self) -> str:
        """Representación detallada del servicio."""
        return (f"DialogflowService(project_id='{self.config.project_id}', "
                f"language='{self.config.language_code.value}', "
                f"active_sessions={len(self.active_sessions)}, "
                f"available={DIALOGFLOW_AVAILABLE})")


# Instancia global del servicio
dialogflow_service = None

async def get_dialogflow_service(config: DialogflowConfig = None) -> DialogflowService:
    """
    Obtiene la instancia global del servicio Dialogflow.
    
    Args:
        config: Configuración opcional
        
    Returns:
        DialogflowService: Instancia del servicio
    """
    global dialogflow_service
    
    if dialogflow_service is None:
        dialogflow_service = DialogflowService(config)
        await dialogflow_service.initialize()
        
    return dialogflow_service

async def cleanup_dialogflow_service():
    """Limpia la instancia global del servicio."""
    global dialogflow_service
    
    if dialogflow_service:
        await dialogflow_service.cleanup()
        dialogflow_service = None