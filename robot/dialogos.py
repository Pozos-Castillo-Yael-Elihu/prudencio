"""
DIALOGOS MANAGER - PRUDENCIO ROBOT
==================================

Sistema avanzado de gestión de diálogos para el robot humanoide Prudencio.
Maneja conversaciones naturales, contexto emocional y respuestas inteligentes.

CARACTERÍSTICAS:
- Procesamiento de lenguaje natural
- Gestión de contexto conversacional
- Integración con sistemas de TTS/STT
- Personalidades y estados emocionales
- Respuestas contextuales inteligentes
- Aprendizaje conversacional

AUTOR: YoyobubuXD (Yael Elihu Pozos Castillo)
FECHA: Agosto 2025
VERSIÓN: 2.0
"""

import asyncio
import time
import json
import random
import re
from enum import Enum
from typing import Dict, List, Tuple, Optional, Callable, Any
from dataclasses import dataclass, asdict
import logging
from datetime import datetime, timedelta

# Configurar logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class EmotionalState(Enum):
    """Estados emocionales del robot."""
    NEUTRAL = "neutral"
    FELIZ = "happy"
    TRISTE = "sad"
    EMOCIONADO = "excited"
    PREOCUPADO = "worried"
    CONFIADO = "confident"
    CURIOSO = "curious"
    CANSADO = "tired"
    FRUSTRADO = "frustrated"
    SORPRENDIDO = "surprised"
    PENSATIVO = "thoughtful"
    AMIGABLE = "friendly"

class DialogType(Enum):
    """Tipos de diálogos."""
    CONVERSACION = "conversation"
    PREGUNTA = "question"
    RESPUESTA = "response"
    SALUDO = "greeting"
    DESPEDIDA = "farewell"
    COMANDO = "command"
    CONFIRMACION = "confirmation"
    ACLARACION = "clarification"
    BROMA = "joke"
    INFORMACION = "information"
    EMERGENCIA = "emergency"

class ConversationTopic(Enum):
    """Temas de conversación."""
    GENERAL = "general"
    TECNOLOGIA = "technology"
    CIENCIA = "science"
    ENTRETENIMIENTO = "entertainment"
    DEPORTES = "sports"
    CLIMA = "weather"
    NOTICIAS = "news"
    PERSONAL = "personal"
    EDUCACION = "education"
    SALUD = "health"
    FILOSOFIA = "philosophy"

@dataclass
class DialogoContext:
    """Contexto de un diálogo."""
    user_id: str
    session_id: str
    topic: ConversationTopic = ConversationTopic.GENERAL
    emotional_state: EmotionalState = EmotionalState.NEUTRAL
    confidence_level: float = 1.0
    last_interaction: datetime = None
    conversation_history: List[Dict] = None
    user_preferences: Dict = None
    
    def __post_init__(self):
        if self.last_interaction is None:
            self.last_interaction = datetime.now()
        if self.conversation_history is None:
            self.conversation_history = []
        if self.user_preferences is None:
            self.user_preferences = {}

@dataclass
class DialogResponse:
    """Respuesta de diálogo procesada."""
    text: str
    emotion: EmotionalState
    confidence: float
    suggested_expression: Optional[str] = None
    suggested_gesture: Optional[str] = None
    audio_params: Dict = None
    follow_up_questions: List[str] = None
    
    def __post_init__(self):
        if self.audio_params is None:
            self.audio_params = {
                "speed": 1.0,
                "pitch": 1.0,
                "volume": 0.8
            }
        if self.follow_up_questions is None:
            self.follow_up_questions = []

class PersonalityType(Enum):
    """Tipos de personalidad del robot."""
    AMIGABLE = "friendly"
    PROFESIONAL = "professional"
    DIVERTIDO = "playful"
    SERIO = "serious"
    EMPATICO = "empathetic"
    CURIOSO = "curious"
    SABIO = "wise"

class NLPProcessor:
    """Procesador de lenguaje natural básico."""
    
    def __init__(self):
        # Patrones de análisis de sentimientos
        self.sentiment_patterns = {
            'positive': [
                r'\b(genial|excelente|fantástico|bueno|feliz|contento|alegre|perfecto)\b',
                r'\b(me gusta|me encanta|increíble|maravilloso|estupendo)\b'
            ],
            'negative': [
                r'\b(mal|terrible|horrible|triste|enojado|molesto|frustrado)\b',
                r'\b(no me gusta|odio|detesto|aburrido|cansado)\b'
            ],
            'question': [
                r'\b(qué|cómo|cuándo|dónde|por qué|quién|cuál)\b',
                r'\?$'
            ]
        }
        
        # Palabras clave por tema
        self.topic_keywords = {
            ConversationTopic.TECNOLOGIA: ['robot', 'computadora', 'internet', 'tecnología', 'inteligencia artificial'],
            ConversationTopic.CIENCIA: ['ciencia', 'física', 'química', 'biología', 'espacio', 'investigación'],
            ConversationTopic.CLIMA: ['clima', 'temperatura', 'lluvia', 'sol', 'frío', 'calor'],
            ConversationTopic.DEPORTES: ['fútbol', 'deporte', 'juego', 'equipo', 'competencia'],
            ConversationTopic.PERSONAL: ['familia', 'amigos', 'trabajo', 'estudio', 'casa', 'vida']
        }
        
    def analyze_sentiment(self, text: str) -> Tuple[str, float]:
        """Analiza el sentimiento del texto."""
        text_lower = text.lower()
        
        positive_score = 0
        negative_score = 0
        
        for pattern in self.sentiment_patterns['positive']:
            positive_score += len(re.findall(pattern, text_lower))
        
        for pattern in self.sentiment_patterns['negative']:
            negative_score += len(re.findall(pattern, text_lower))
        
        if positive_score > negative_score:
            return 'positive', min(1.0, positive_score / 3.0)
        elif negative_score > positive_score:
            return 'negative', min(1.0, negative_score / 3.0)
        else:
            return 'neutral', 0.5
    
    def detect_topic(self, text: str) -> ConversationTopic:
        """Detecta el tema de conversación."""
        text_lower = text.lower()
        
        topic_scores = {}
        for topic, keywords in self.topic_keywords.items():
            score = sum(1 for keyword in keywords if keyword in text_lower)
            if score > 0:
                topic_scores[topic] = score
        
        if topic_scores:
            return max(topic_scores, key=topic_scores.get)
        return ConversationTopic.GENERAL
    
    def is_question(self, text: str) -> bool:
        """Detecta si el texto es una pregunta."""
        text_lower = text.lower()
        
        for pattern in self.sentiment_patterns['question']:
            if re.search(pattern, text_lower):
                return True
        return False
    
    def extract_entities(self, text: str) -> Dict[str, List[str]]:
        """Extrae entidades básicas del texto."""
        entities = {
            'names': [],
            'numbers': [],
            'dates': [],
            'locations': []
        }
        
        # Extraer números
        entities['numbers'] = re.findall(r'\b\d+\b', text)
        
        # Extraer fechas básicas
        date_patterns = [
            r'\b(hoy|ayer|mañana)\b',
            r'\b\d{1,2}/\d{1,2}/\d{4}\b',
            r'\b(lunes|martes|miércoles|jueves|viernes|sábado|domingo)\b'
        ]
        
        for pattern in date_patterns:
            entities['dates'].extend(re.findall(pattern, text.lower()))
        
        return entities

class DialogosManager:
    """
    Gestor principal de diálogos del robot Prudencio.
    
    Maneja toda la lógica conversacional incluyendo:
    - Procesamiento de entrada de texto/voz
    - Análisis de contexto y emociones
    - Generación de respuestas inteligentes
    - Gestión de personalidades
    - Historial conversacional
    """
    
    def __init__(self):
        # Configuración del sistema
        self.personality = PersonalityType.AMIGABLE
        self.current_emotional_state = EmotionalState.NEUTRAL
        self.nlp_processor = NLPProcessor()
        
        # Contextos activos
        self.active_contexts: Dict[str, DialogoContext] = {}
        self.default_context = DialogoContext("default", "main_session")
        
        # Base de respuestas
        self.response_templates = self._initialize_response_templates()
        self.personality_modifiers = self._initialize_personality_modifiers()
        
        # Estado del sistema
        self.is_initialized = False
        self.is_listening = False
        self.conversation_timeout = 300  # 5 minutos
        
        # Callbacks y eventos
        self.response_callbacks: List[Callable] = []
        self.context_callbacks: List[Callable] = []
        
        # Integración con otros sistemas
        self.tts_enabled = True
        self.expression_sync = True
        self.gesture_sync = True
        
        # Estadísticas
        self.conversation_stats = {
            'total_interactions': 0,
            'successful_responses': 0,
            'failed_responses': 0,
            'average_response_time': 0.0
        }
        
    async def initialize(self):
        """Inicializa el sistema de diálogos."""
        try:
            logger.info("Inicializando sistema de diálogos...")
            
            # Cargar configuración personalizada si existe
            await self._load_custom_config()
            
            # Inicializar procesador NLP
            await self._initialize_nlp()
            
            # Preparar respuestas base
            await self._prepare_base_responses()
            
            self.is_initialized = True
            logger.info("Sistema de diálogos inicializado correctamente")
            return True
            
        except Exception as e:
            logger.error(f"Error inicializando diálogos: {e}")
            return False
    
    async def process_input(self, user_input: str, user_id: str = "default",
                           context_id: str = None) -> DialogResponse:
        """Procesa entrada del usuario y genera respuesta."""
        if not self.is_initialized:
            return self._create_error_response("Sistema no inicializado")
        
        start_time = time.time()
        
        try:
            # Obtener o crear contexto
            context = self._get_or_create_context(user_id, context_id)
            
            # Analizar entrada
            analysis = await self._analyze_input(user_input, context)
            
            # Generar respuesta
            response = await self._generate_response(analysis, context)
            
            # Actualizar contexto
            await self._update_context(context, user_input, response)
            
            # Calcular tiempo de respuesta
            response_time = time.time() - start_time
            await self._update_stats(response_time, True)
            
            # Notificar callbacks
            await self._notify_response_callbacks(user_input, response, context)
            
            logger.info(f"Respuesta generada en {response_time:.2f}s: {response.text[:50]}...")
            return response
            
        except Exception as e:
            logger.error(f"Error procesando entrada: {e}")
            await self._update_stats(time.time() - start_time, False)
            return self._create_error_response(f"Error procesando: {str(e)}")
    
    async def set_personality(self, personality: PersonalityType):
        """Cambia la personalidad del robot."""
        self.personality = personality
        logger.info(f"Personalidad cambiada a: {personality.value}")
        
        # Notificar cambio a callbacks
        for callback in self.context_callbacks:
            try:
                await callback('personality_change', personality)
            except Exception as e:
                logger.error(f"Error en callback de personalidad: {e}")
    
    async def set_emotional_state(self, emotion: EmotionalState, duration: float = None):
        """Establece el estado emocional del robot."""
        self.current_emotional_state = emotion
        logger.info(f"Estado emocional cambiado a: {emotion.value}")
        
        # Si se especifica duración, programar retorno a neutral
        if duration:
            asyncio.create_task(self._schedule_emotion_reset(duration))
    
    async def _schedule_emotion_reset(self, duration: float):
        """Programa el retorno al estado emocional neutral."""
        await asyncio.sleep(duration)
        self.current_emotional_state = EmotionalState.NEUTRAL
        logger.info("Estado emocional retornado a neutral")
    
    async def add_custom_response(self, trigger: str, response: str, 
                                 emotion: EmotionalState = EmotionalState.NEUTRAL):
        """Añade una respuesta personalizada."""
        if 'custom' not in self.response_templates:
            self.response_templates['custom'] = {}
        
        self.response_templates['custom'][trigger.lower()] = {
            'responses': [response],
            'emotion': emotion,
            'confidence': 1.0
        }
        
        logger.info(f"Respuesta personalizada añadida: '{trigger}' -> '{response}'")
    
    def _get_or_create_context(self, user_id: str, context_id: str = None) -> DialogoContext:
        """Obtiene o crea un contexto de conversación."""
        if context_id is None:
            context_id = f"{user_id}_main"
        
        if context_id not in self.active_contexts:
            self.active_contexts[context_id] = DialogoContext(
                user_id=user_id,
                session_id=context_id,
                last_interaction=datetime.now()
            )
        else:
            # Actualizar última interacción
            self.active_contexts[context_id].last_interaction = datetime.now()
        
        return self.active_contexts[context_id]
    
    async def _analyze_input(self, user_input: str, context: DialogoContext) -> Dict[str, Any]:
        """Analiza la entrada del usuario."""
        analysis = {
            'original_text': user_input,
            'cleaned_text': user_input.strip().lower(),
            'length': len(user_input),
            'word_count': len(user_input.split()),
            'is_question': self.nlp_processor.is_question(user_input),
            'sentiment': self.nlp_processor.analyze_sentiment(user_input),
            'topic': self.nlp_processor.detect_topic(user_input),
            'entities': self.nlp_processor.extract_entities(user_input),
            'context_relevance': self._calculate_context_relevance(user_input, context)
        }
        
        return analysis
    
    def _calculate_context_relevance(self, text: str, context: DialogoContext) -> float:
        """Calcula la relevancia con el contexto actual."""
        if not context.conversation_history:
            return 0.5
        
        # Análisis básico de relevancia basado en palabras clave
        recent_words = set()
        for msg in context.conversation_history[-3:]:  # Últimos 3 mensajes
            recent_words.update(msg.get('text', '').lower().split())
        
        current_words = set(text.lower().split())
        
        if not recent_words:
            return 0.5
        
        intersection = recent_words.intersection(current_words)
        relevance = len(intersection) / len(recent_words.union(current_words))
        
        return min(1.0, relevance * 2)  # Escalar y limitar a 1.0
    
    async def _generate_response(self, analysis: Dict[str, Any], 
                                context: DialogoContext) -> DialogResponse:
        """Genera una respuesta basada en el análisis."""
        
        # Determinar tipo de diálogo
        dialog_type = self._determine_dialog_type(analysis)
        
        # Buscar respuesta específica
        base_response = await self._find_base_response(analysis, dialog_type)
        
        # Aplicar modificadores de personalidad
        modified_response = self._apply_personality_modifiers(base_response, analysis)
        
        # Determinar estado emocional de respuesta
        response_emotion = self._determine_response_emotion(analysis, context)
        
        # Crear respuesta final
        response = DialogResponse(
            text=modified_response['text'],
            emotion=response_emotion,
            confidence=modified_response['confidence'],
            suggested_expression=self._suggest_expression(response_emotion),
            suggested_gesture=self._suggest_gesture(dialog_type, response_emotion),
            audio_params=self._generate_audio_params(response_emotion),
            follow_up_questions=modified_response.get('follow_ups', [])
        )
        
        return response
    
    def _determine_dialog_type(self, analysis: Dict[str, Any]) -> DialogType:
        """Determina el tipo de diálogo basado en el análisis."""
        text = analysis['cleaned_text']
        
        # Patrones para diferentes tipos
        if analysis['is_question']:
            return DialogType.PREGUNTA
        elif any(word in text for word in ['hola', 'buenos días', 'buenas tardes', 'saludos']):
            return DialogType.SALUDO
        elif any(word in text for word in ['adiós', 'hasta luego', 'nos vemos', 'chao']):
            return DialogType.DESPEDIDA
        elif any(word in text for word in ['hazlo', 'ejecuta', 'comando', 'realizar']):
            return DialogType.COMANDO
        elif any(word in text for word in ['sí', 'no', 'correcto', 'exacto', 'confirmo']):
            return DialogType.CONFIRMACION
        elif any(word in text for word in ['broma', 'chiste', 'gracioso', 'divertido']):
            return DialogType.BROMA
        else:
            return DialogType.CONVERSACION
    
    async def _find_base_response(self, analysis: Dict[str, Any], 
                                 dialog_type: DialogType) -> Dict[str, Any]:
        """Encuentra la respuesta base más apropiada."""
        text = analysis['cleaned_text']
        
        # Buscar en respuestas personalizadas primero
        if 'custom' in self.response_templates:
            for trigger, response_data in self.response_templates['custom'].items():
                if trigger in text:
                    return {
                        'text': random.choice(response_data['responses']),
                        'confidence': response_data['confidence'],
                        'emotion': response_data['emotion']
                    }
        
        # Buscar en respuestas por tipo
        type_key = dialog_type.value
        if type_key in self.response_templates:
            responses = self.response_templates[type_key]['responses']
            return {
                'text': random.choice(responses),
                'confidence': self.response_templates[type_key]['confidence'],
                'emotion': self.response_templates[type_key]['emotion']
            }
        
        # Respuesta por defecto
        return {
            'text': self._generate_fallback_response(analysis),
            'confidence': 0.5,
            'emotion': EmotionalState.NEUTRAL
        }
    
    def _generate_fallback_response(self, analysis: Dict[str, Any]) -> str:
        """Genera una respuesta de respaldo."""
        fallbacks = [
            "Interesante lo que dices. ¿Podrías contarme más?",
            "Entiendo. ¿Hay algo específico en lo que te pueda ayudar?",
            "Me parece fascinante. ¿Qué opinas sobre eso?",
            "Hmm, eso me hace pensar. ¿Cuál es tu punto de vista?",
            "Comprendo tu perspectiva. ¿Te gustaría explorar más este tema?"
        ]
        
        if analysis['is_question']:
            fallbacks.extend([
                "Es una excelente pregunta. Déjame pensar en eso.",
                "Esa es una pregunta muy interesante. ¿Qué te parece si la exploramos juntos?",
                "Me gusta tu curiosidad. ¿Has considerado este enfoque?"
            ])
        
        return random.choice(fallbacks)
    
    def _apply_personality_modifiers(self, base_response: Dict[str, Any], 
                                   analysis: Dict[str, Any]) -> Dict[str, Any]:
        """Aplica modificadores de personalidad a la respuesta."""
        text = base_response['text']
        
        if self.personality in self.personality_modifiers:
            modifiers = self.personality_modifiers[self.personality]
            
            # Aplicar prefijos/sufijos
            if 'prefix' in modifiers and random.random() < 0.3:
                text = f"{random.choice(modifiers['prefix'])} {text}"
            
            if 'suffix' in modifiers and random.random() < 0.3:
                text = f"{text} {random.choice(modifiers['suffix'])}"
            
            # Aplicar modificaciones de estilo
            if 'style' in modifiers:
                style = modifiers['style']
                if style == 'formal':
                    text = text.replace('¿no?', '¿verdad?').replace('ok', 'de acuerdo')
                elif style == 'casual':
                    text = text.replace('de acuerdo', 'ok').replace('excelente', 'genial')
        
        return {
            'text': text,
            'confidence': base_response['confidence'],
            'follow_ups': base_response.get('follow_ups', [])
        }
    
    def _determine_response_emotion(self, analysis: Dict[str, Any], 
                                   context: DialogoContext) -> EmotionalState:
        """Determina el estado emocional de la respuesta."""
        # Considerar emoción actual del robot
        base_emotion = self.current_emotional_state
        
        # Ajustar según sentimiento del usuario
        sentiment, intensity = analysis['sentiment']
        
        if sentiment == 'positive' and intensity > 0.7:
            return EmotionalState.FELIZ
        elif sentiment == 'negative' and intensity > 0.7:
            return EmotionalState.PREOCUPADO
        elif analysis['is_question']:
            return EmotionalState.CURIOSO
        
        return base_emotion
    
    def _suggest_expression(self, emotion: EmotionalState) -> Optional[str]:
        """Sugiere una expresión facial basada en la emoción."""
        emotion_to_expression = {
            EmotionalState.FELIZ: "FELIZ",
            EmotionalState.TRISTE: "TRISTE",
            EmotionalState.EMOCIONADO: "EMOCIONADO",
            EmotionalState.PREOCUPADO: "PREOCUPADO",
            EmotionalState.CURIOSO: "PENSATIVO",
            EmotionalState.SORPRENDIDO: "SORPRENDIDO",
            EmotionalState.NEUTRAL: "NEUTRAL"
        }
        
        return emotion_to_expression.get(emotion, "NEUTRAL")
    
    def _suggest_gesture(self, dialog_type: DialogType, emotion: EmotionalState) -> Optional[str]:
        """Sugiere un gesto basado en el tipo de diálogo y emoción."""
        type_to_gesture = {
            DialogType.SALUDO: "SALUDO",
            DialogType.DESPEDIDA: "DESPEDIDA",
            DialogType.PREGUNTA: "PENSATIVO",
            DialogType.CONFIRMACION: "THUMBS_UP",
            DialogType.BROMA: "GUIÑO"
        }
        
        return type_to_gesture.get(dialog_type)
    
    def _generate_audio_params(self, emotion: EmotionalState) -> Dict[str, float]:
        """Genera parámetros de audio basados en la emoción."""
        base_params = {"speed": 1.0, "pitch": 1.0, "volume": 0.8}
        
        emotion_modifiers = {
            EmotionalState.FELIZ: {"speed": 1.1, "pitch": 1.1, "volume": 0.9},
            EmotionalState.TRISTE: {"speed": 0.9, "pitch": 0.9, "volume": 0.7},
            EmotionalState.EMOCIONADO: {"speed": 1.2, "pitch": 1.2, "volume": 1.0},
            EmotionalState.PREOCUPADO: {"speed": 0.95, "pitch": 0.95, "volume": 0.8},
            EmotionalState.CANSADO: {"speed": 0.8, "pitch": 0.8, "volume": 0.6}
        }
        
        if emotion in emotion_modifiers:
            base_params.update(emotion_modifiers[emotion])
        
        return base_params
    
    async def _update_context(self, context: DialogoContext, user_input: str, 
                             response: DialogResponse):
        """Actualiza el contexto de conversación."""
        # Añadir al historial
        context.conversation_history.append({
            'timestamp': datetime.now().isoformat(),
            'user_input': user_input,
            'bot_response': response.text,
            'emotion': response.emotion.value,
            'confidence': response.confidence
        })
        
        # Mantener solo los últimos 20 intercambios
        if len(context.conversation_history) > 20:
            context.conversation_history = context.conversation_history[-20:]
        
        # Actualizar estado emocional del contexto
        context.emotional_state = response.emotion
        
        # Actualizar confianza
        context.confidence_level = (context.confidence_level + response.confidence) / 2
    
    async def _update_stats(self, response_time: float, success: bool):
        """Actualiza estadísticas del sistema."""
        self.conversation_stats['total_interactions'] += 1
        
        if success:
            self.conversation_stats['successful_responses'] += 1
        else:
            self.conversation_stats['failed_responses'] += 1
        
        # Actualizar tiempo promedio de respuesta
        current_avg = self.conversation_stats['average_response_time']
        total = self.conversation_stats['total_interactions']
        self.conversation_stats['average_response_time'] = (
            (current_avg * (total - 1) + response_time) / total
        )
    
    def _create_error_response(self, error_message: str) -> DialogResponse:
        """Crea una respuesta de error."""
        return DialogResponse(
            text=f"Disculpa, he tenido un problema: {error_message}",
            emotion=EmotionalState.PREOCUPADO,
            confidence=0.1
        )
    
    async def _notify_response_callbacks(self, user_input: str, response: DialogResponse,
                                        context: DialogoContext):
        """Notifica a los callbacks registrados."""
        for callback in self.response_callbacks:
            try:
                await callback(user_input, response, context)
            except Exception as e:
                logger.error(f"Error en callback de respuesta: {e}")
    
    def _initialize_response_templates(self) -> Dict[str, Any]:
        """Inicializa las plantillas de respuestas base."""
        return {
            'greeting': {
                'responses': [
                    "¡Hola! Es un placer verte. ¿Cómo estás hoy?",
                    "¡Buenos días! ¿En qué puedo ayudarte?",
                    "¡Saludos! Me alegra que hayas venido a hablar conmigo.",
                    "¡Hola! ¿Qué tal tu día?"
                ],
                'emotion': EmotionalState.FELIZ,
                'confidence': 0.9
            },
            'farewell': {
                'responses': [
                    "¡Hasta luego! Ha sido genial hablar contigo.",
                    "¡Adiós! Espero verte pronto de nuevo.",
                    "¡Que tengas un excelente día! Nos vemos.",
                    "¡Hasta la próxima! Cuídate mucho."
                ],
                'emotion': EmotionalState.AMIGABLE,
                'confidence': 0.9
            },
            'question': {
                'responses': [
                    "Esa es una excelente pregunta. Déjame pensar...",
                    "Muy interesante lo que preguntas. Mi perspectiva es...",
                    "Me gusta tu curiosidad. Desde mi punto de vista...",
                    "Qué pregunta tan fascinante. Considero que..."
                ],
                'emotion': EmotionalState.CURIOSO,
                'confidence': 0.7
            },
            'conversation': {
                'responses': [
                    "Entiendo tu punto de vista. ¿Qué más piensas al respecto?",
                    "Interesante perspectiva. ¿Podrías contarme más?",
                    "Me parece muy válido lo que dices. ¿Cómo llegaste a esa conclusión?",
                    "Comprendo. ¿Hay algo más que te gustaría explorar sobre este tema?"
                ],
                'emotion': EmotionalState.NEUTRAL,
                'confidence': 0.6
            }
        }
    
    def _initialize_personality_modifiers(self) -> Dict[PersonalityType, Dict]:
        """Inicializa los modificadores de personalidad."""
        return {
            PersonalityType.AMIGABLE: {
                'prefix': ['¡Qué genial!', '¡Me encanta!', '¡Fantástico!'],
                'suffix': ['¿no te parece?', '¿verdad?', '¡Es increíble!'],
                'style': 'casual'
            },
            PersonalityType.PROFESIONAL: {
                'prefix': ['Comprendo', 'Entiendo', 'Por supuesto'],
                'suffix': ['¿está de acuerdo?', 'si me permite la observación', '¿no le parece?'],
                'style': 'formal'
            },
            PersonalityType.DIVERTIDO: {
                'prefix': ['¡Jajaja!', '¡Qué divertido!', '¡Genial!'],
                'suffix': ['¡Es súper cool!', '¡Me divierte mucho!', '¡Qué genial!'],
                'style': 'playful'
            },
            PersonalityType.CURIOSO: {
                'prefix': ['¡Interesante!', '¡Qué fascinante!', '¡Increíble!'],
                'suffix': ['¿me puedes contar más?', '¿qué opinas?', '¿cómo funciona eso?'],
                'style': 'inquisitive'
            }
        }
    
    async def _load_custom_config(self):
        """Carga configuración personalizada si existe."""
        # En implementación real, cargaría desde archivo
        logger.info("Configuración personalizada cargada")
    
    async def _initialize_nlp(self):
        """Inicializa el procesador NLP."""
        logger.info("Procesador NLP inicializado")
    
    async def _prepare_base_responses(self):
        """Prepara las respuestas base del sistema."""
        logger.info("Respuestas base preparadas")
    
    def add_response_callback(self, callback: Callable):
        """Añade un callback para respuestas."""
        self.response_callbacks.append(callback)
    
    def add_context_callback(self, callback: Callable):
        """Añade un callback para cambios de contexto."""
        self.context_callbacks.append(callback)
    
    def get_conversation_stats(self) -> Dict[str, Any]:
        """Retorna estadísticas de conversación."""
        return self.conversation_stats.copy()
    
    def get_active_contexts(self) -> List[str]:
        """Retorna lista de contextos activos."""
        return list(self.active_contexts.keys())
    
    async def clear_context(self, context_id: str):
        """Limpia un contexto específico."""
        if context_id in self.active_contexts:
            del self.active_contexts[context_id]
            logger.info(f"Contexto {context_id} eliminado")
    
    async def clear_all_contexts(self):
        """Limpia todos los contextos."""
        self.active_contexts.clear()
        logger.info("Todos los contextos eliminados")
    
    async def shutdown(self):
        """Apaga el sistema de diálogos."""
        logger.info("Apagando sistema de diálogos...")
        
        # Limpiar contextos
        await self.clear_all_contexts()
        
        # Guardar estadísticas si es necesario
        logger.info(f"Estadísticas finales: {self.conversation_stats}")
        
        self.is_initialized = False
        logger.info("Sistema de diálogos apagado")

# Función de utilidad
def create_dialogos_manager():
    """Crea una nueva instancia del gestor de diálogos."""
    return DialogosManager()

# Ejemplo de uso
if __name__ == "__main__":
    async def demo():
        """Demostración del sistema de diálogos."""
        dialogos = DialogosManager()
        
        if await dialogos.initialize():
            print("Sistema inicializado. Ejecutando demostración...")
            
            # Cambiar personalidad
            await dialogos.set_personality(PersonalityType.AMIGABLE)
            
            # Simular conversación
            test_inputs = [
                "¡Hola! ¿Cómo estás?",
                "¿Qué piensas sobre la inteligencia artificial?",
                "Me siento un poco triste hoy",
                "¿Puedes contarme un chiste?",
                "Adiós, fue genial hablar contigo"
            ]
            
            for user_input in test_inputs:
                print(f"\nUsuario: {user_input}")
                response = await dialogos.process_input(user_input)
                print(f"Prudencio ({response.emotion.value}): {response.text}")
                await asyncio.sleep(1)
            
            # Mostrar estadísticas
            stats = dialogos.get_conversation_stats()
            print(f"\nEstadísticas: {stats}")
            
            await dialogos.shutdown()
        else:
            print("Error inicializando sistema de diálogos")
    
    # Ejecutar demo
    asyncio.run(demo())