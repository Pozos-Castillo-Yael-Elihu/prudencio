"""
Módulo para el modo automático de Prudencio.
Implementa la lógica de navegación autónoma con manejo robusto de errores.
"""

import logging
import time

class AutomaticModeError(Exception):
    """Excepción personalizada para errores en el modo automático."""
    pass

class AutomaticMode:
    def __init__(self, robot_controller, obstacle_avoidance=None, line_follower=None, path_planner=None):
        """
        Inicializa el modo automático.
        :param robot_controller: Instancia del controlador principal del robot.
        :param obstacle_avoidance: (opcional) Instancia de evasión de obstáculos.
        :param line_follower: (opcional) Instancia de seguidor de línea.
        :param path_planner: (opcional) Instancia de planificador de rutas.
        """
        if not hasattr(robot_controller, "stop") or not hasattr(robot_controller, "move_forward"):
            raise AutomaticModeError("robot_controller debe implementar 'stop' y 'move_forward'.")
        self.robot = robot_controller
        self.obstacle_avoidance = obstacle_avoidance
        self.line_follower = line_follower
        self.path_planner = path_planner
        self.active = False
        self.last_error = None
        self.current_path = []
        self.path_index = 0

    def start(self):
        """
        Inicia el modo automático.
        """
        self.active = True
        self.last_error = None
        logging.info("[AutomaticMode] Modo automático iniciado.")

    def stop(self):
        """
        Detiene el modo automático y detiene el robot.
        """
        self.active = False
        try:
            self.robot.stop()
        except Exception as e:
            logging.error(f"[AutomaticMode] Error al detener el robot: {e}")
        logging.info("[AutomaticMode] Modo automático detenido.")

    def plan_path(self, start, goal, obstacles):
        """
        Planifica una ruta usando el planificador de rutas.
        :param start: (x, y) posición inicial.
        :param goal: (x, y) posición objetivo.
        :param obstacles: lista de obstáculos [(x, y), ...].
        :return: True si la ruta fue planificada correctamente.
        """
        if not self.path_planner:
            self.last_error = "No hay planificador de rutas configurado."
            logging.error("[AutomaticMode] No hay planificador de rutas configurado.")
            return False
        try:
            planner = self.path_planner(start, goal, obstacles)
            self.current_path = planner.plan_path()
            self.path_index = 0
            logging.info(f"[AutomaticMode] Ruta planificada: {self.current_path}")
            return True
        except Exception as e:
            self.last_error = f"Error planificando ruta: {e}"
            logging.error(f"[AutomaticMode] {self.last_error}")
            self.current_path = []
            return False

    def follow_path(self):
        """
        Sigue la ruta planificada paso a paso.
        """
        if not self.current_path or self.path_index >= len(self.current_path):
            logging.info("[AutomaticMode] No hay ruta para seguir.")
            return False
        try:
            target = self.current_path[self.path_index]
            # Aquí deberías implementar la lógica para mover el robot hacia target
            # Por ejemplo, usando self.robot.goto(target)
            if hasattr(self.robot, "goto"):
                self.robot.goto(target)
            else:
                # Fallback: solo avanza si no hay goto
                self.robot.move_forward(50)
            self.path_index += 1
            return True
        except Exception as e:
            self.last_error = f"Error siguiendo ruta: {e}"
            logging.error(f"[AutomaticMode] {self.last_error}")
            return False

    def step(self, sensor_data):
        """
        Ejecuta un ciclo de decisión autónoma.
        :param sensor_data: Datos de sensores (diccionario).
        """
        if not self.active:
            return
        try:
            # 1. Evasión de obstáculos si está disponible
            if self.obstacle_avoidance:
                status = self.obstacle_avoidance.get_status()
                if status.get("obstacle_detected"):
                    self.robot.stop()
                    logging.info("[AutomaticMode] Obstáculo detectado, deteniendo robot.")
                    return

            # 2. Seguidor de línea si está disponible
            if self.line_follower:
                self.line_follower.follow_line()
                logging.info("[AutomaticMode] Siguiendo línea.")
                return

            # 3. Seguir ruta planificada si existe
            if self.current_path:
                if not self.follow_path():
                    self.robot.stop()
                return

            # 4. Lógica básica por defecto
            if sensor_data.get("obstacle"):
                self.robot.stop()
                logging.info("[AutomaticMode] Obstáculo detectado (sensor_data), deteniendo robot.")
            else:
                self.robot.move_forward(60)
                logging.info("[AutomaticMode] Avanzando (sin obstáculos).")

        except Exception as e:
            self.last_error = f"Error en ciclo automático: {e}"
            logging.error(f"[AutomaticMode] {self.last_error}")
            try:
                self.robot.stop()
            except Exception:
                pass

    def get_status(self):
        """
        Devuelve el estado actual del modo automático.
        :return: dict con estado, errores y progreso de ruta.
        """
        return {
            "active": self.active,
            "last_error": self.last_error,
            "following_path": bool(self.current_path),
            "path_progress": f"{self.path_index}/{len(self.current_path)}" if self.current_path else None
        }