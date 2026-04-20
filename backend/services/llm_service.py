import logging
import json
import aiohttp
from typing import Dict, Any, List, Optional, Generator
import asyncio

logger = logging.getLogger("PrudencioIA.LLMService")

class LLMService:
    """
    SERVICIO DE LLM (LARGE LANGUAGE MODEL)
    ======================================
    
    Gestiona la comunicación con modelos generativos locales (Ollama)
    o APIs externas. Dota al robot de capacidades de razonamiento,
    personalidad y diálogo natural.
    """
    
    def __init__(self, host: str = "http://ollama:11434", model: str = "llama3"):
        self.host = host
        self.model = model
        self.is_available = False
        self.system_prompt = (
            "Eres Prudencio, un robot asistente avanzado y servicial. "
            "Responde de forma concisa, amigable y profesional. "
            "Tienes control sobre hardware real. Si te piden moverte, explica que "
            "enviarás los comandos a tus motores. "
            "Tus respuestas deben ser breves, ideales para síntesis de voz (TTS)."
        )
        self.context = [] # Historial de conversación
        
    async def check_availability(self) -> bool:
        """Verifica si el servicio Ollama está disponible."""
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(f"{self.host}/api/tags", timeout=2.0) as response:
                    if response.status == 200:
                        self.is_available = True
                        logger.info(f"Servicio LLM (Ollama) conectado. Modelo: {self.model}")
                        return True
        except Exception:
            self.is_available = False
            logger.warning("Servicio LLM (Ollama) no detectado. Modo conversacional deshabilitado.")
            return False
            
    async def chat(self, user_input: str) -> str:
        """
        Envía un mensaje al LLM y obtiene respuesta.
        Maneja historial de contexto.
        """
        if not self.is_available:
            return "Lo siento, mis sistemas de inteligencia generativa no están disponibles en este momento."

        try:
            # Construir payload para Ollama
            messages = [
                {"role": "system", "content": self.system_prompt}
            ]
            # Añadir historial reciente (últimos 5 mensajes)
            messages.extend(self.context[-5:])
            messages.append({"role": "user", "content": user_input})

            payload = {
                "model": self.model,
                "messages": messages,
                "stream": False
            }

            async with aiohttp.ClientSession() as session:
                async with session.post(f"{self.host}/api/chat", json=payload, timeout=30.0) as response:
                    if response.status == 200:
                        data = await response.json()
                        bot_response = data.get("message", {}).get("content", "")
                        
                        # Actualizar contexto
                        self.context.append({"role": "user", "content": user_input})
                        self.context.append({"role": "assistant", "content": bot_response})
                        
                        return bot_response
                    else:
                        logger.error(f"Error LLM API: {response.status}")
                        return "Hubo un error al procesar tu solicitud."

        except Exception as e:
            logger.error(f"Error en chat LLM: {e}")
            return "Ocurrió un error interno en mi módulo de lenguaje."

    async def generate_response_stream(self, user_input: str):
        """Generador asíncrono para streaming de respuesta (útil para TTS en tiempo real)."""
        # Implementación simplificada para futuro streaming
        response = await self.chat(user_input)
        yield response
