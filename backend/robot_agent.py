import logging
import asyncio
from typing import Optional

# Imports relativos asumiendo ejecución como módulo backend
try:
    from backend.robot_controller import PrudencioRobotController
    from backend.ia_module import PrudencioIA
    from backend.services.llm_service import LLMService
except ImportError:
    # Fallback para pruebas locales fuera de paquete
    from robot_controller import PrudencioRobotController
    from ia_module import PrudencioIA
    from services.llm_service import LLMService

logger = logging.getLogger("Prudencio.Agent")

class RobotAgent:
    """
    AGENTE ROBÓTICO AUTÓNOMO (CEREBRO CENTRAL)
    ==========================================
    
    Esta clase representa la "Conciencia" del robot. Integra:
    1. Percepción (PrudencioIA): ¿Qué veo/siento?
    2. Acción (RobotController): ¿Qué puedo hacer?
    3. Cognición (LLMService): ¿Qué debo hacer/decir?
    
    Patrón: BDI (Belief-Desire-Intention) simplificado.
    """
    
    def __init__(self, controller: PrudencioRobotController, ia: PrudencioIA):
        self.controller = controller
        self.ia = ia
        self.llm = LLMService()
        self.is_running = False
        self.conversation_mode = False
        
        logger.info("RobotAgent: Inicializando cerebro...")

    async def start(self):
        """Inicia el ciclo de vida del agente."""
        available = await self.llm.check_availability()
        if available:
            logger.info("RobotAgent: LLM Conectado. Personalidad activada.")
            self.conversation_mode = True
        else:
            logger.warning("RobotAgent: LLM No disponible. Modo autómata básico.")
            
        self.is_running = True
        # Aquí podría iniciar un loop de razonamiento (background task)

    async def process_voice_command(self, text: str) -> str:
        """
        Procesa input de lenguaje natural (ej: comandos de voz).
        Decide si ejecutar una acción física o responder verbalmente.
        """
        logger.info(f"Escuchado: '{text}'")
        
        # 1. Intentar analizar intenciones con LLM
        if self.conversation_mode:
            # Enriquecer contexto con estado actual
            perception = self.ia.last_results.get('extra', 'Sin datos visuales')
            
            prompt = (
                f"Contexto visual actual: {perception}. "
                f"El usuario dice: '{text}'. "
                "Si es un comando de movimiento, genera un JSON: {'action': 'move_forward', 'params': {}}. "
                "Si es charla, responde como Prudencio."
            )
            
            response = await self.llm.chat(prompt)
            
            # Aquí se podría parsear el JSON para ejecutar acciones automáticas
            # Por ahora, simplemente retornamos la respuesta verbal
            return response
            
        else:
            return "Modo conversación no disponible."

    async def stop(self):
        """Detiene el agente."""
        self.is_running = False
        logger.info("RobotAgent detenido.")
