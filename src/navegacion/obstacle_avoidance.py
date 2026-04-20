import math
import logging

class ObstacleAvoidanceError(Exception):
    """Excepción personalizada para errores en evasión de obstáculos."""
    pass

class ObstacleAvoidance:
    def __init__(self, sensor_data, threshold=20):
        """
        Inicializa el sistema de evasión de obstáculos.
        :param sensor_data: Función que devuelve lista de distancias de sensores [izq, centro, der].
        :param threshold: Distancia mínima (cm) para considerar un obstáculo.
        """
        if not callable(sensor_data):
            raise ObstacleAvoidanceError("sensor_data debe ser una función que retorne una lista de distancias.")
        self.sensor_data = sensor_data
        self.threshold = threshold

    def get_distances(self):
        """Obtiene y valida las distancias de los sensores."""
        try:
            distances = self.sensor_data()
            if not isinstance(distances, (list, tuple)) or len(distances) != 3:
                raise ObstacleAvoidanceError("sensor_data debe retornar una lista/tupla de 3 distancias [izq, centro, der].")
            distances = [float(d) for d in distances]
            return distances
        except Exception as e:
            logging.error(f"Error obteniendo distancias de sensores: {e}")
            raise ObstacleAvoidanceError(f"Error obteniendo distancias de sensores: {e}")

    def detect_obstacle(self):
        """
        Detecta si hay un obstáculo cercano.
        :return: True si hay un obstáculo, False en caso contrario.
        """
        try:
            distances = self.get_distances()
            return any(d < self.threshold for d in distances)
        except ObstacleAvoidanceError as e:
            logging.error(f"detect_obstacle: {e}")
            return False

    def avoid_obstacle(self):
        """
        Genera un comando para evitar el obstáculo.
        :return: Comando de movimiento ("left", "right", "stop", "forward").
        """
        try:
            distances = self.get_distances()
            izq, centro, der = distances
            # Estrategia: prioridad a evitar colisión frontal, luego laterales
            if centro < self.threshold:
                if izq > der:
                    return "left"
                elif der > izq:
                    return "right"
                else:
                    return "stop"
            elif izq < self.threshold and der >= self.threshold:
                return "right"
            elif der < self.threshold and izq >= self.threshold:
                return "left"
            elif izq < self.threshold and der < self.threshold:
                return "stop"
            return "forward"
        except ObstacleAvoidanceError as e:
            logging.error(f"avoid_obstacle: {e}")
            return "stop"

    def get_status(self):
        """
        Devuelve un resumen del estado de los sensores y la acción sugerida.
        :return: dict con distancias y acción recomendada.
        """
        try:
            distances = self.get_distances()
            action = self.avoid_obstacle()
            return {
                "distances": {
                    "left": distances[0],
                    "center": distances[1],
                    "right": distances[2]
                },
                "action": action,
                "obstacle_detected": any(d < self.threshold for d in distances)
            }
        except Exception as e:
            logging.error(f"get_status: {e}")
            return {
                "distances": None,
                "action": "stop",
                "obstacle_detected": False,
                "error": str(e)
            }