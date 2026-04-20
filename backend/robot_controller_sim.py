import asyncio
import logging
from typing import Dict, Any
from .robot_controller_base import RobotControllerBase, RobotCommand, CommandType, RobotState

class RobotControllerSim(RobotControllerBase):
    """
    Simulador del controlador del robot Prudencio.
    Permite probar la lógica del backend sin hardware real.
    """

    # Conjunto de comandos soportados en el simulador (mantener paridad con hardware)
    VALID_COMMANDS = {
        "move_forward", "move_backward", "turn_left", "turn_right", "stop", "tts", "beep", "set_servo"
    }

    def __init__(self, robot_id: str = "prudencio_robot_sim"):
        super().__init__(robot_id)
        self.connected = True
        self.pose = {"x": 0, "y": 0, "theta": 0}
        self.battery = 100
        self.last_command = None
        self.logger = logging.getLogger(f"RobotSim.{robot_id}")
        
        # Componentes simulados
        self.shield = None
        self.cam = None
        self.servo = None
        self.buzzer = None
        self.sensor_linea = None
        self.sensor_distancia = None
        self.pantalla = None
        self.motor = None
        self.pca9685 = None
        self.arduino = None

    async def initialize(self) -> bool:
        """Inicializa el controlador simulado."""
        try:
            # Llamar a la inicialización de la clase base
            if not await super().initialize():
                return False
                
            self.connected = True
            self.status.state = RobotState.READY
            self.status.battery_level = 100.0
            
            # Inicializar capacidades del simulador
            self.capabilities.has_camera = True
            self.capabilities.has_speakers = True
            self.capabilities.max_speed = 100.0
            self.capabilities.max_rotation_speed = 90.0
            self.capabilities.supported_commands = list(self.VALID_COMMANDS)
            
            self.logger.info("[Sim] Controlador simulado inicializado correctamente")
            
            # Verificar componentes simulados
            missing = []
            for attr in ["shield", "cam", "servo", "buzzer", "sensor_linea", "sensor_distancia", "pantalla", "motor", "pca9685", "arduino"]:
                if getattr(self, attr, None) is None:
                    missing.append(attr)
            if missing:
                # Aviso temprano para saber qué inyectar desde start_backend en modo sim
                self.logger.warning(f"[Sim] Faltan componentes simulados: {missing}")
                
            return True
            
        except Exception as e:
            self.logger.error(f"[Sim] Error durante inicialización: {e}")
            self.status.add_error(f"Simulation initialization failed: {e}")
            return False

    async def shutdown(self) -> bool:
        """Apaga el controlador simulado."""
        try:
            self.logger.info("[Sim] Apagando controlador simulado...")
            
            # Detener cualquier movimiento
            await self.emergency_stop()
            
            # Desconectar componentes simulados
            self.connected = False
            self.status.state = RobotState.SHUTDOWN
            
            # Llamar al shutdown de la clase base
            await super().shutdown()
            
            self.logger.info("[Sim] Controlador simulado apagado correctamente")
            return True
            
        except Exception as e:
            self.logger.error(f"[Sim] Error durante apagado: {e}")
            return False

    async def send_command(self, command: RobotCommand) -> Dict[str, Any]:
        """Envía un comando al robot simulado."""
        try:
            # Llamar al método de la clase base para validación
            result = await super().send_command(command)
            if not result.get("success", False):
                return result
                
            # Si el comando fue encolado, no ejecutar ahora
            if result.get("queued", False):
                return result
                
            # Ejecutar comando específico del simulador
            return await self._execute_simulation_command(command)
            
        except Exception as e:
            self.logger.error(f"[Sim] Error enviando comando {command.action}: {e}")
            return {
                "success": False,
                "error": str(e),
                "command_id": command.id
            }

    async def get_status(self):
        """Obtiene el estado actual del robot simulado."""
        try:
            # Actualizar información específica del simulador
            await self._update_simulation_status()
            
            # Llamar al método de la clase base
            return await super().get_status()
            
        except Exception as e:
            self.logger.error(f"[Sim] Error obteniendo estado: {e}")
            return self.status

    async def emergency_stop(self) -> bool:
        """Ejecuta parada de emergencia en el simulador."""
        try:
            self.logger.critical("[Sim] PARADA DE EMERGENCIA ACTIVADA")
            
            # Detener todos los movimientos
            self.pose = {"x": self.pose["x"], "y": self.pose["y"], "theta": self.pose["theta"]}
            
            # Actualizar estado
            old_state = self.status.state
            self.status.state = RobotState.EMERGENCY_STOP
            
            # Simular detención de componentes
            if self.shield:
                self.shield.stop()
            
            # Llamar al emergency_stop de la clase base
            result = await super().emergency_stop()
            
            self.logger.info("[Sim] Parada de emergencia completada")
            return result
            
        except Exception as e:
            self.logger.error(f"[Sim] Error en parada de emergencia: {e}")
            return False

    # Métodos auxiliares para implementación específica del simulador

    async def _update_simulation_status(self):
        """Actualiza el estado específico del simulador (telemetría sintética)."""
        self.status.position.update(self.pose)
        self.status.battery_level = max(0, self.status.battery_level - 0.1)  # Simular descarga
        self.status.temperature = 25.0  # Temperatura simulada
        self.status.connection_quality = 1.0 if self.connected else 0.0

    async def _execute_simulation_command(self, command: RobotCommand) -> Dict[str, Any]:
        """Ejecuta un comando específico del simulador."""
        try:
            action = command.action
            parameters = command.parameters
            
            if action not in self.VALID_COMMANDS:
                return {
                    "success": False,
                    "error": f"Comando no soportado: {action}",
                    "command_id": command.id
                }

            # Simular latencia
            await asyncio.sleep(0.05)
            
            # Ejecutar comando según el tipo
            if action == "move_forward":
                return await self._simulate_move_forward(parameters)
            elif action == "move_backward":
                return await self._simulate_move_backward(parameters)
            elif action == "turn_left":
                return await self._simulate_turn_left(parameters)
            elif action == "turn_right":
                return await self._simulate_turn_right(parameters)
            elif action == "stop":
                return await self._simulate_stop(parameters)
            elif action == "tts":
                return await self._simulate_tts(parameters)
            elif action == "beep":
                return await self._simulate_beep(parameters)
            elif action == "set_servo":
                return await self._simulate_servo(parameters)
            else:
                return {
                    "success": True,
                    "message": f"Comando simulado: {action}",
                    "command_id": command.id
                }
                
        except Exception as e:
            self.logger.error(f"[Sim] Error ejecutando comando {command.action}: {e}")
            return {
                "success": False,
                "error": str(e),
                "command_id": command.id
            }

    async def _simulate_move_forward(self, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """Simula movimiento hacia adelante."""
        speed = self._validate_speed(parameters.get("speed", 60))
        self.pose["x"] += 1
        self.status.state = RobotState.MOVING
        self.logger.debug(f"[Sim] Moviendo adelante a velocidad {speed}")
        return {"success": True, "action": "move_forward", "speed": speed}

    async def _simulate_move_backward(self, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """Simula movimiento hacia atrás."""
        speed = self._validate_speed(parameters.get("speed", 60))
        self.pose["x"] -= 1
        self.status.state = RobotState.MOVING
        self.logger.debug(f"[Sim] Moviendo atrás a velocidad {speed}")
        return {"success": True, "action": "move_backward", "speed": speed}

    async def _simulate_turn_left(self, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """Simula giro a la izquierda."""
        speed = self._validate_speed(parameters.get("speed", 60))
        self.pose["theta"] -= 10
        self.status.state = RobotState.MOVING
        self.logger.debug(f"[Sim] Girando izquierda a velocidad {speed}")
        return {"success": True, "action": "turn_left", "speed": speed}

    async def _simulate_turn_right(self, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """Simula giro a la derecha."""
        speed = self._validate_speed(parameters.get("speed", 60))
        self.pose["theta"] += 10
        self.status.state = RobotState.MOVING
        self.logger.debug(f"[Sim] Girando derecha a velocidad {speed}")
        return {"success": True, "action": "turn_right", "speed": speed}

    async def _simulate_stop(self, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """Simula parada del robot."""
        self.status.state = RobotState.READY
        self.logger.debug("[Sim] Robot detenido")
        return {"success": True, "action": "stop"}

    async def _simulate_tts(self, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """Simula texto a voz."""
        text = parameters.get("text", "")
        self.logger.info(f"[Sim] TTS: {text}")
        return {"success": True, "action": "tts", "text": text}

    async def _simulate_beep(self, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """Simula sonido beep."""
        duration = parameters.get("duration", 0.5)
        self.logger.info(f"[Sim] Beep por {duration} segundos")
        return {"success": True, "action": "beep", "duration": duration}

    async def _simulate_servo(self, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """Simula movimiento de servo."""
        angle = parameters.get("angle", 90)
        servo_id = parameters.get("servo_id", 0)
        self.logger.debug(f"[Sim] Servo {servo_id} a ángulo {angle}")
        return {"success": True, "action": "set_servo", "servo_id": servo_id, "angle": angle}

    def _validate_speed(self, speed):
        """Valida y normaliza la velocidad a rango 0-100."""
        if not isinstance(speed, (int, float)):
            return 60  # Valor por defecto
        return max(0, min(100, int(speed)))

    # Métodos de compatibilidad con código existente
    
    async def execute_command(self, command, parameters=None):
        """
        Método de compatibilidad con código existente.
        Redirige al nuevo sistema de comandos.
        """
        try:
            # Crear RobotCommand para compatibilidad
            robot_command = RobotCommand(
                command_type=CommandType.MOVEMENT if command in ["move_forward", "move_backward", "turn_left", "turn_right", "stop"] else CommandType.SYSTEM,
                action=command,
                parameters=parameters or {}
            )
            
            # Usar el nuevo sistema
            result = await self._execute_simulation_command(robot_command)
            
            # Convertir formato para compatibilidad
            if result.get("success", False):
                return {"result": "ok", "command": command, "parameters": parameters}
            else:
                return {"result": "error", "message": result.get("error", "Unknown error")}
                
        except Exception as e:
            self.logger.error(f"[Sim] Error en execute_command: {e}")
            return {"result": "error", "message": str(e)}

    # Métodos legacy para compatibilidad
    def move_forward(self, speed=60):
        """Método legacy - usar send_command en su lugar."""
        self.logger.info(f"[Sim] Avance a velocidad {speed}")

    def move_backward(self, speed=60):
        """Método legacy - usar send_command en su lugar."""
        self.logger.info(f"[Sim] Retroceso a velocidad {speed}")

    def turn_left(self, speed=60):
        """Método legacy - usar send_command en su lugar."""
        self.logger.info(f"[Sim] Giro a la izquierda a velocidad {speed}")

    def turn_right(self, speed=60):
        """Método legacy - usar send_command en su lugar."""
        self.logger.info(f"[Sim] Giro a la derecha a velocidad {speed}")

    def stop(self):
        """Método legacy - usar send_command en su lugar."""
        self.logger.info("[Sim] Stop")

    def speak(self, text):
        """Método legacy - usar send_command con TTS en su lugar."""
        self.logger.info(f"[Sim] Speak: {text}")

    def beep(self):
        """Método legacy - usar send_command en su lugar."""
        self.logger.info("[Sim] Beep")

    def set_servo(self, servo_id, angle):
        """Método legacy - usar send_command en su lugar."""
        self.logger.info(f"[Sim] Servo {servo_id} a ángulo {angle}")