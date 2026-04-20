"""
Módulo para el modo demostración de Prudencio.
Ejecuta rutinas predefinidas para mostrar capacidades del robot.
"""

import time
import logging

class DemoModeError(Exception):
    """Excepción personalizada para errores en el modo demostración."""
    pass

class DemoMode:
    def __init__(self, robot_controller):
        """
        Inicializa el modo demostración.
        :param robot_controller: Instancia del controlador principal del robot.
        """
        required_methods = ["move_forward", "move_backward", "turn_left", "turn_right", "stop"]
        for method in required_methods:
            if not hasattr(robot_controller, method):
                raise DemoModeError(f"robot_controller debe implementar '{method}'")
        self.robot = robot_controller
        self.active = False
        self.last_error = None

    def start(self):
        """
        Inicia la rutina de demostración.
        """
        if self.active:
            logging.warning("[DemoMode] La demostración ya está activa.")
            return
        self.active = True
        self.last_error = None
        logging.info("[DemoMode] Modo demostración iniciado.")
        try:
            self.run_demo_sequence()
        except Exception as e:
            self.last_error = f"Error en la secuencia de demostración: {e}"
            logging.error(f"[DemoMode] {self.last_error}")
            self.stop()

    def stop(self):
        """
        Detiene la rutina de demostración.
        """
        if not self.active:
            logging.info("[DemoMode] La demostración ya está detenida.")
            return
        self.active = False
        try:
            self.robot.stop()
        except Exception as e:
            logging.error(f"[DemoMode] Error al detener el robot: {e}")
        logging.info("[DemoMode] Modo demostración detenido.")

    def run_demo_sequence(self):
        """
        Ejecuta una secuencia de movimientos de demostración.
        """
        if not self.active:
            logging.info("[DemoMode] La demostración no está activa.")
            return
        try:
            # Ejemplo de rutina de demostración
            logging.info("[DemoMode] Avanzando...")
            self.robot.move_forward(60)
            time.sleep(1)
            if not self.active: return

            logging.info("[DemoMode] Girando a la izquierda...")
            self.robot.turn_left(60)
            time.sleep(1)
            if not self.active: return

            logging.info("[DemoMode] Retrocediendo...")
            self.robot.move_backward(60)
            time.sleep(1)
            if not self.active: return

            logging.info("[DemoMode] Girando a la derecha...")
            self.robot.turn_right(60)
            time.sleep(1)
            if not self.active: return

            logging.info("[DemoMode] Deteniendo robot.")
            self.robot.stop()
        except Exception as e:
            self.last_error = f"Error durante la secuencia de demostración: {e}"
            logging.error(f"[DemoMode] {self.last_error}")
            self.robot.stop()
            self.active = False

    def get_status(self):
        """
        Devuelve el estado actual del modo demostración.
        :return: dict con estado y errores.
        """
        return {
            "active": self.active,
            "last_error": self.last_error
        }