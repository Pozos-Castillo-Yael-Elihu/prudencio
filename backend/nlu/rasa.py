"""
Servicio de integración con Rasa para NLU en el proyecto Prudencio.
Alternativa a Dialogflow para procesamiento de lenguaje natural local.
"""

import asyncio
import json
import logging
from datetime import datetime
from typing import Dict, List, Optional, Any, Union
from enum import Enum
from dataclasses import dataclass
import uuid
import re

try:
    import requests
    import aiohttp
    HTTP_AVAILABLE = True
except ImportError:
    HTTP_AVAILABLE = False

logger = logging.getLogger(__name__)

class RasaModel(str, Enum):
    """Modelos Rasa disponibles."""
    DEFAULT = "default"
    ROBOT_COMMANDS = "robot_commands"
    CONVERSATIONAL = "conversational"
    MULTILINGUAL = "multilingual"

class EntityType(str, Enum):
    """Tipos de entidades reconocidas."""
    DIRECTION = "direction"
    SPEED = "speed"
    DISTANCE = "distance"
    TIME = "time"
    OBJECT = "object"
    LOCATION = "location"
    PERSON = "person"
    NUMBER = "number"

@dataclass
class RasaConfig:
    """Configuración para Rasa."""
    rasa_server_url: str = "http://localhost:5005"
    model_name: RasaModel = RasaModel.DEFAULT
    confidence_threshold: float = 0.6
    max_retries: int = 3
    timeout: int = 10
    fallback_language: str = "es"
    enable_duckling: bool = True  # Para extracción de entidades
    enable_spacy: bool = True     # Para NLP avanzado

@dataclass
class RasaEntity:
    """Entidad extraída por Rasa."""
    entity: str
    value: str
    start: int
    end: int
    confidence: float
    extractor: str
    entity_type: EntityType = None
    
    def __post_init__(self):
        if self.entity_type is None:
            self.entity_type = self._infer_entity_type()
    
    def _infer_entity_type(self) -> EntityType:
        """Infiere el tipo de entidad basado en el nombre."""
        entity_mapping = {
            "direction": EntityType.DIRECTION,
            "speed": EntityType.SPEED,
            "distance": EntityType.DISTANCE,
            "time": EntityType.TIME,
            "object": EntityType.OBJECT,
            "location": EntityType.LOCATION,
            "person": EntityType.PERSON,
            "number": EntityType.NUMBER
        }
        return entity_mapping.get(self.entity.lower(), EntityType.OBJECT)

@dataclass
class RasaIntent:
    """Intent detectado por Rasa."""
    name: str
    confidence: float
    entities: List[RasaEntity]
    action: Optional[str] = None
    robot_command: Optional[Dict[str, Any]] = None
    
    def __post_init__(self):
        if self.robot_command is None:
            self.robot_command = self._generate_robot_command()
    
    def _generate_robot_command(self) -> Dict[str, Any]:
        """Genera comando específico para el robot."""
        command_mapping = {
            "move_forward": {"action": "move", "direction": "forward"},
            "move_backward": {"action": "move", "direction": "backward"},
            "turn_left": {"action": "turn", "direction": "left"},
            "turn_right": {"action": "turn", "direction": "right"},
            "stop_robot": {"action": "stop"},
            "activate_camera": {"action": "camera", "command": "activate"},
            "take_photo": {"action": "camera", "command": "capture"},
            "get_status": {"action": "status", "command": "get"},
            "emergency_stop": {"action": "emergency_stop"}
        }
        
        base_command = command_mapping.get(self.name, {"action": "unknown"})
        
        # Añadir entidades como parámetros
        for entity in self.entities:
            if entity.entity_type == EntityType.SPEED:
                base_command["speed"] = entity.value
            elif entity.entity_type == EntityType.DISTANCE:
                base_command["distance"] = entity.value
            elif entity.entity_type == EntityType.TIME:
                base_command["duration"] = entity.value
            elif entity.entity_type == EntityType.OBJECT:
                base_command["target"] = entity.value
        
        return base_command

@dataclass
class RasaResponse:
    """Respuesta completa de Rasa."""
    text: str
    intent: RasaIntent
    entities: List[RasaEntity]
    intent_ranking: List[Dict[str, Any]]
    response_text: str
    confidence: float
    model_name: str
    timestamp: datetime
    session_id: Optional[str] = None
    
    def get_robot_action(self) -> Dict[str, Any]:
        """Obtiene la acción del robot derivada del intent."""
        return self.intent.robot_command

class RasaService:
    """
    Servicio principal para integración con Rasa.
    
    Maneja la comunicación con el servidor Rasa para procesamiento
    de lenguaje natural y generación de respuestas contextuales.
    """
    
    def __init__(self, config: RasaConfig = None):
        """
        Inicializa el servicio Rasa.
        
        Args:
            config: Configuración de Rasa
        """
        self.config = config or RasaConfig()
        self.session = None
        self.active_conversations: Dict[str, Dict[str, Any]] = {}
        self.response_cache: Dict[str, RasaResponse] = {}
        self.intent_history: List[RasaResponse] = []
        
        # Patrones locales para fallback
        self.local_patterns = self._load_local_patterns()
        
        # Respuestas predefinidas
        self.predefined_responses = self._load_predefined_responses()
        
        logger.info(f"Rasa service initialized for server: {self.config.rasa_server_url}")

    async def initialize(self) -> bool:
        """
        Inicializa el cliente Rasa.
        
        Returns:
            bool: True si la inicialización fue exitosa
        """
        try:
            if not HTTP_AVAILABLE:
                logger.warning("HTTP libraries not available, using local patterns only")
                return True
            
            # Crear sesión HTTP
            self.session = aiohttp.ClientSession(
                timeout=aiohttp.ClientTimeout(total=self.config.timeout)
            )
            
            # Verificar conexión con Rasa
            await self._test_rasa_connection()
            
            logger.info("Rasa client initialized successfully")
            return True
            
        except Exception as e:
            logger.warning(f"Failed to connect to Rasa server: {e}")
            logger.info("Falling back to local pattern matching")
            return True

    async def parse_text(self, text: str, sender_id: str = None, 
                        model: RasaModel = None) -> RasaResponse:
        """
        Analiza texto usando Rasa.
        
        Args:
            text: Texto a analizar
            sender_id: ID del remitente
            model: Modelo a usar
            
        Returns:
            RasaResponse: Respuesta de Rasa con intent y entidades
        """
        try:
            model = model or self.config.model_name
            sender_id = sender_id or f"user_{uuid.uuid4().hex[:8]}"
            
            # Verificar caché primero
            cache_key = f"{text}_{model.value}"
            if cache_key in self.response_cache:
                cached_response = self.response_cache[cache_key]
                cached_response.session_id = sender_id
                return cached_response
            
            if self.session:
                response = await self._parse_with_rasa_server(text, sender_id, model)
            else:
                response = await self._parse_with_local_patterns(text, sender_id, model)
            
            # Añadir al historial
            self.intent_history.append(response)
            if len(self.intent_history) > 100:
                self.intent_history = self.intent_history[-50:]
            
            # Cachear respuesta
            self.response_cache[cache_key] = response
            if len(self.response_cache) > 200:
                # Limpiar cache más antiguo
                oldest_keys = list(self.response_cache.keys())[:50]
                for key in oldest_keys:
                    del self.response_cache[key]
            
            return response
            
        except Exception as e:
            logger.error(f"Text parsing error: {e}")
            return await self._create_fallback_response(text, sender_id, model)

    async def start_conversation(self, sender_id: str, initial_message: str = None) -> Dict[str, Any]:
        """
        Inicia una conversación con Rasa.
        
        Args:
            sender_id: ID del remitente
            initial_message: Mensaje inicial opcional
            
        Returns:
            Dict: Información de la conversación iniciada
        """
        try:
            conversation_data = {
                "sender_id": sender_id,
                "started_at": datetime.now(),
                "message_count": 0,
                "last_activity": datetime.now(),
                "context": {}
            }
            
            self.active_conversations[sender_id] = conversation_data
            
            if initial_message:
                response = await self.parse_text(initial_message, sender_id)
                conversation_data["message_count"] = 1
                conversation_data["last_intent"] = response.intent.name
            
            logger.info(f"Conversation started for sender: {sender_id}")
            return {
                "conversation_id": sender_id,
                "status": "started",
                "message": "Conversación iniciada con Prudencio"
            }
            
        except Exception as e:
            logger.error(f"Error starting conversation: {e}")
            return {
                "conversation_id": sender_id,
                "status": "error",
                "error": str(e)
            }

    async def send_message(self, sender_id: str, message: str) -> RasaResponse:
        """
        Envía un mensaje a Rasa en el contexto de una conversación.
        
        Args:
            sender_id: ID del remitente
            message: Mensaje a enviar
            
        Returns:
            RasaResponse: Respuesta de Rasa
        """
        try:
            # Actualizar conversación si existe
            if sender_id in self.active_conversations:
                conv = self.active_conversations[sender_id]
                conv["message_count"] += 1
                conv["last_activity"] = datetime.now()
            
            # Analizar mensaje
            response = await self.parse_text(message, sender_id)
            
            # Actualizar último intent
            if sender_id in self.active_conversations:
                self.active_conversations[sender_id]["last_intent"] = response.intent.name
            
            return response
            
        except Exception as e:
            logger.error(f"Error sending message: {e}")
            return await self._create_fallback_response(message, sender_id)

    async def get_robot_command(self, text: str, sender_id: str = None) -> Dict[str, Any]:
        """
        Extrae comando específico del robot desde texto.
        
        Args:
            text: Texto con comando
            sender_id: ID del remitente
            
        Returns:
            Dict: Comando del robot
        """
        try:
            response = await self.parse_text(text, sender_id)
            
            robot_command = response.get_robot_action()
            
            # Añadir metadatos
            robot_command.update({
                "original_text": text,
                "confidence": response.confidence,
                "intent": response.intent.name,
                "timestamp": datetime.now().isoformat(),
                "sender_id": sender_id
            })
            
            logger.info(f"Robot command extracted: {robot_command}")
            return robot_command
            
        except Exception as e:
            logger.error(f"Error extracting robot command: {e}")
            return {
                "action": "error",
                "error": str(e),
                "original_text": text
            }

    # Métodos privados de procesamiento
    
    async def _parse_with_rasa_server(self, text: str, sender_id: str, 
                                    model: RasaModel) -> RasaResponse:
        """Analiza texto usando servidor Rasa."""
        try:
            url = f"{self.config.rasa_server_url}/model/parse"
            
            payload = {
                "text": text,
                "message_id": uuid.uuid4().hex
            }
            
            async with self.session.post(url, json=payload) as response:
                if response.status == 200:
                    data = await response.json()
                    return self._convert_rasa_response(text, data, sender_id, model.value)
                else:
                    logger.warning(f"Rasa server error: {response.status}")
                    return await self._parse_with_local_patterns(text, sender_id, model)
                    
        except Exception as e:
            logger.error(f"Rasa server communication error: {e}")
            return await self._parse_with_local_patterns(text, sender_id, model)

    async def _parse_with_local_patterns(self, text: str, sender_id: str,
                                       model: RasaModel) -> RasaResponse:
        """Analiza texto usando patrones locales."""
        text_lower = text.lower().strip()
        
        # Buscar patrón coincidente
        matched_intent = None
        matched_confidence = 0.0
        matched_entities = []
        
        for pattern_name, pattern_data in self.local_patterns.items():
            for pattern in pattern_data["patterns"]:
                if re.search(pattern, text_lower):
                    matched_intent = pattern_name
                    matched_confidence = pattern_data["confidence"]
                    
                    # Extraer entidades básicas
                    matched_entities = self._extract_local_entities(text_lower, pattern_data)
                    break
            
            if matched_intent:
                break
        
        # Fallback si no hay coincidencia
        if not matched_intent:
            matched_intent = "nlu_fallback"
            matched_confidence = 0.1
        
        # Crear entidades
        entities = [
            RasaEntity(
                entity=ent["entity"],
                value=ent["value"],
                start=ent["start"],
                end=ent["end"],
                confidence=ent["confidence"],
                extractor="local_patterns"
            ) for ent in matched_entities
        ]
        
        # Crear intent
        intent = RasaIntent(
            name=matched_intent,
            confidence=matched_confidence,
            entities=entities
        )
        
        # Crear respuesta
        response_text = self.predefined_responses.get(
            matched_intent, 
            "Comando procesado localmente"
        )
        
        return RasaResponse(
            text=text,
            intent=intent,
            entities=entities,
            intent_ranking=[{"name": matched_intent, "confidence": matched_confidence}],
            response_text=response_text,
            confidence=matched_confidence,
            model_name=model.value,
            timestamp=datetime.now(),
            session_id=sender_id
        )

    def _convert_rasa_response(self, text: str, rasa_data: Dict[str, Any],
                             sender_id: str, model_name: str) -> RasaResponse:
        """Convierte respuesta de Rasa a RasaResponse."""
        # Extraer intent
        intent_data = rasa_data.get("intent", {})
        intent_name = intent_data.get("name", "nlu_fallback")
        intent_confidence = intent_data.get("confidence", 0.0)
        
        # Extraer entidades
        entities = []
        for ent_data in rasa_data.get("entities", []):
            entity = RasaEntity(
                entity=ent_data.get("entity", ""),
                value=ent_data.get("value", ""),
                start=ent_data.get("start", 0),
                end=ent_data.get("end", 0),
                confidence=ent_data.get("confidence", 0.0),
                extractor=ent_data.get("extractor", "rasa")
            )
            entities.append(entity)
        
        # Crear intent
        intent = RasaIntent(
            name=intent_name,
            confidence=intent_confidence,
            entities=entities
        )
        
        # Obtener ranking de intents
        intent_ranking = rasa_data.get("intent_ranking", [])
        
        # Generar respuesta
        response_text = self.predefined_responses.get(
            intent_name,
            f"Intent '{intent_name}' detectado con confianza {intent_confidence:.2f}"
        )
        
        return RasaResponse(
            text=text,
            intent=intent,
            entities=entities,
            intent_ranking=intent_ranking,
            response_text=response_text,
            confidence=intent_confidence,
            model_name=model_name,
            timestamp=datetime.now(),
            session_id=sender_id
        )

    def _extract_local_entities(self, text: str, pattern_data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Extrae entidades usando patrones locales."""
        entities = []
        
        # Patrones de entidades comunes
        entity_patterns = {
            "number": r'\b(\d+)\b',
            "speed": r'\b(rápido|lento|despacio|veloz|normal)\b',
            "direction": r'\b(adelante|atrás|izquierda|derecha|arriba|abajo)\b',
            "distance": r'\b(\d+)\s*(metro|centímetro|paso|cm|m)\b'
        }
        
        for entity_type, pattern in entity_patterns.items():
            matches = re.finditer(pattern, text)
            for match in matches:
                entities.append({
                    "entity": entity_type,
                    "value": match.group(1),
                    "start": match.start(),
                    "end": match.end(),
                    "confidence": 0.8
                })
        
        return entities

    async def _create_fallback_response(self, text: str, sender_id: str = None,
                                      model: RasaModel = None) -> RasaResponse:
        """Crea respuesta de fallback."""
        fallback_intent = RasaIntent(
            name="nlu_fallback",
            confidence=0.1,
            entities=[]
        )
        
        return RasaResponse(
            text=text,
            intent=fallback_intent,
            entities=[],
            intent_ranking=[{"name": "nlu_fallback", "confidence": 0.1}],
            response_text="Lo siento, no entendí el comando. ¿Puedes repetirlo?",
            confidence=0.1,
            model_name=model.value if model else "local",
            timestamp=datetime.now(),
            session_id=sender_id
        )

    async def _test_rasa_connection(self):
        """Prueba la conexión con el servidor Rasa."""
        try:
            url = f"{self.config.rasa_server_url}/status"
            async with self.session.get(url) as response:
                if response.status == 200:
                    logger.debug("Rasa server connection successful")
                else:
                    raise Exception(f"Server returned status {response.status}")
        except Exception as e:
            logger.warning(f"Rasa server connection test failed: {e}")
            raise

    def _load_local_patterns(self) -> Dict[str, Dict[str, Any]]:
        """Carga patrones locales para análisis offline."""
        return {
            "move_forward": {
                "patterns": [
                    r"(avanza|adelante|hacia adelante|mueve hacia adelante|forward)",
                    r"(ve hacia adelante|camina hacia adelante|muévete adelante)"
                ],
                "confidence": 0.8,
                "entities": ["direction"]
            },
            "move_backward": {
                "patterns": [
                    r"(retrocede|atrás|hacia atrás|mueve hacia atrás|backward)",
                    r"(ve hacia atrás|camina hacia atrás|muévete atrás)"
                ],
                "confidence": 0.8,
                "entities": ["direction"]
            },
            "turn_left": {
                "patterns": [
                    r"(gira a la izquierda|izquierda|hacia la izquierda|left)",
                    r"(voltea a la izquierda|dobla a la izquierda)"
                ],
                "confidence": 0.8,
                "entities": ["direction"]
            },
            "turn_right": {
                "patterns": [
                    r"(gira a la derecha|derecha|hacia la derecha|right)",
                    r"(voltea a la derecha|dobla a la derecha)"
                ],
                "confidence": 0.8,
                "entities": ["direction"]
            },
            "stop_robot": {
                "patterns": [
                    r"(para|detente|stop|alto|parar|detener)",
                    r"(quieto|no te muevas|frena)"
                ],
                "confidence": 0.9,
                "entities": []
            },
            "activate_camera": {
                "patterns": [
                    r"(activa la cámara|enciende la cámara|cámara on)",
                    r"(prende la cámara|activar cámara)"
                ],
                "confidence": 0.8,
                "entities": []
            },
            "take_photo": {
                "patterns": [
                    r"(toma una foto|saca una foto|fotografía|picture)",
                    r"(captura imagen|haz una foto|foto)"
                ],
                "confidence": 0.9,
                "entities": []
            },
            "get_status": {
                "patterns": [
                    r"(cómo estás|estado|status|información)",
                    r"(dime tu estado|cuál es tu estado|reporta estado)"
                ],
                "confidence": 0.7,
                "entities": []
            },
            "emergency_stop": {
                "patterns": [
                    r"(emergencia|parada de emergencia|emergency)",
                    r"(detención inmediata|para ahora|emergency stop)"
                ],
                "confidence": 0.95,
                "entities": []
            }
        }

    def _load_predefined_responses(self) -> Dict[str, str]:
        """Carga respuestas predefinidas por intent."""
        return {
            "move_forward": "Moviéndome hacia adelante",
            "move_backward": "Retrocediendo",
            "turn_left": "Girando a la izquierda",
            "turn_right": "Girando a la derecha", 
            "stop_robot": "Deteniéndome",
            "activate_camera": "Activando cámara",
            "take_photo": "Tomando fotografía",
            "get_status": "Aquí tienes mi estado actual",
            "emergency_stop": "¡Parada de emergencia activada!",
            "nlu_fallback": "Lo siento, no entendí el comando. ¿Puedes repetirlo?"
        }

    # Métodos de información y estadísticas
    
    def get_service_info(self) -> Dict[str, Any]:
        """Obtiene información del servicio."""
        return {
            "rasa_server_url": self.config.rasa_server_url,
            "model_name": self.config.model_name.value,
            "active_conversations": len(self.active_conversations),
            "intent_history": len(self.intent_history),
            "cache_size": len(self.response_cache),
            "server_available": self.session is not None,
            "confidence_threshold": self.config.confidence_threshold
        }

    def get_conversation_info(self, sender_id: str) -> Optional[Dict[str, Any]]:
        """Obtiene información de una conversación."""
        return self.active_conversations.get(sender_id)

    def get_intent_statistics(self) -> Dict[str, Any]:
        """Obtiene estadísticas de intents."""
        if not self.intent_history:
            return {"total_intents": 0}
        
        total = len(self.intent_history)
        high_confidence = sum(1 for resp in self.intent_history 
                             if resp.confidence >= self.config.confidence_threshold)
        
        intent_counts = {}
        for response in self.intent_history:
            intent_name = response.intent.name
            intent_counts[intent_name] = intent_counts.get(intent_name, 0) + 1
        
        return {
            "total_intents": total,
            "high_confidence_intents": high_confidence,
            "confidence_rate": high_confidence / total if total > 0 else 0,
            "average_confidence": sum(resp.confidence for resp in self.intent_history) / total,
            "intent_distribution": intent_counts,
            "unique_intents": len(intent_counts)
        }

    async def cleanup_expired_conversations(self, timeout_minutes: int = 30):
        """Limpia conversaciones expiradas."""
        current_time = datetime.now()
        expired_conversations = []
        
        for sender_id, conv_data in self.active_conversations.items():
            time_diff = current_time - conv_data["last_activity"]
            if time_diff.total_seconds() > (timeout_minutes * 60):
                expired_conversations.append(sender_id)
        
        for sender_id in expired_conversations:
            del self.active_conversations[sender_id]
        
        if expired_conversations:
            logger.info(f"Cleaned up {len(expired_conversations)} expired conversations")

    async def cleanup(self):
        """Limpia recursos del servicio."""
        try:
            logger.info("Cleaning up Rasa service")
            
            if self.session:
                await self.session.close()
                self.session = None
            
            self.active_conversations.clear()
            self.response_cache.clear()
            self.intent_history.clear()
            
            logger.info("Rasa service cleanup completed")
            
        except Exception as e:
            logger.error(f"Rasa cleanup error: {e}")

    def __str__(self) -> str:
        """Representación string del servicio."""
        return f"RasaService(model={self.config.model_name.value}, conversations={len(self.active_conversations)})"

    def __repr__(self) -> str:
        """Representación detallada del servicio."""
        return (f"RasaService(server='{self.config.rasa_server_url}', "
                f"model='{self.config.model_name.value}', "
                f"conversations={len(self.active_conversations)}, "
                f"available={self.session is not None})")


# Instancia global del servicio
rasa_service = None

async def get_rasa_service(config: RasaConfig = None) -> RasaService:
    """
    Obtiene la instancia global del servicio Rasa.
    
    Args:
        config: Configuración opcional
        
    Returns:
        RasaService: Instancia del servicio
    """
    global rasa_service
    
    if rasa_service is None:
        rasa_service = RasaService(config)
        await rasa_service.initialize()
        
    return rasa_service

async def cleanup_rasa_service():
    """Limpia la instancia global del servicio."""
    global rasa_service
    
    if rasa_service:
        await rasa_service.cleanup()
        rasa_service = None