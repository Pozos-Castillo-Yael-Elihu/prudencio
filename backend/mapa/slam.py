import numpy as np
import logging
from typing import Tuple, Dict, Optional

# Configuración del logger para el módulo SLAM
logger = logging.getLogger("prudencio.mapa.slam")

class SimpleSLAM:
    """
    Implementación profesional y robusta de SLAM (Simultaneous Localization and Mapping).
    Esta clase mantiene un mapa de ocupación y estima la pose del robot usando datos de sensores y odometría.
    Es adecuada para simulación, prototipos y como base para sistemas más avanzados.
    """

    def __init__(self, map_size: Tuple[int, int] = (100, 100), resolution: float = 0.1):
        """
        Inicializa el mapa de ocupación y la pose del robot.
        :param map_size: Tamaño del mapa (ancho, alto) en celdas.
        :param resolution: Resolución del mapa en metros por celda.
        """
        self.map_size = map_size
        self.resolution = resolution
        # Mapa de ocupación: 0.0 = libre, 1.0 = ocupado
        self.occupancy_grid = np.zeros(map_size, dtype=np.float32)
        # Pose del robot: (x, y, theta) en celdas y radianes
        self.robot_pose = (map_size[0] // 2, map_size[1] // 2, 0.0)
        logger.info(f"SLAM inicializado con mapa de tamaño {map_size} y resolución {resolution} m/celda.")

    def update(self, sensor_data: Dict[str, float], odometry: Tuple[float, float, float]):
        """
        Actualiza el mapa y la pose del robot usando datos de sensores y odometría.
        :param sensor_data: Diccionario con distancias a obstáculos (ej: {"front": 1.2, "left": 0.8, ...})
        :param odometry: Incrementos (dx, dy, dtheta) desde la última actualización (en metros y radianes).
        """
        try:
            # Desempaqueta la pose actual
            x, y, theta = self.robot_pose
            dx, dy, dtheta = odometry

            # Actualiza el ángulo de orientación (theta)
            theta += dtheta

            # Actualiza la posición (x, y) en celdas, usando la resolución
            x += int(dx / self.resolution)
            y += int(dy / self.resolution)
            self.robot_pose = (x, y, theta)

            # Procesa cada sensor y actualiza el mapa de ocupación
            for direction, distance in sensor_data.items():
                if distance is None or distance <= 0:
                    logger.debug(f"Distancia inválida para '{direction}': {distance}")
                    continue
                angle = self._direction_to_angle(direction, theta)
                obs_x = int(x + (distance / self.resolution) * np.cos(angle))
                obs_y = int(y + (distance / self.resolution) * np.sin(angle))
                # Verifica que la celda esté dentro de los límites del mapa
                if 0 <= obs_x < self.map_size[0] and 0 <= obs_y < self.map_size[1]:
                    # Incrementa la probabilidad de ocupación (máx 1.0)
                    self.occupancy_grid[obs_x, obs_y] = min(self.occupancy_grid[obs_x, obs_y] + 0.5, 1.0)
                    logger.debug(f"Celda ocupada actualizada en ({obs_x}, {obs_y}) por sensor '{direction}'")
                else:
                    logger.warning(f"Coordenada fuera de rango: ({obs_x}, {obs_y}) para sensor '{direction}'")
            logger.info(f"SLAM actualizado. Nueva pose: {self.robot_pose}")
        except Exception as e:
            logger.exception(f"Error actualizando SLAM: {e}")

    def _direction_to_angle(self, direction: str, theta: float) -> float:
        """
        Convierte una dirección relativa ("front", "left", "right", "back") a un ángulo absoluto.
        :param direction: Dirección relativa del sensor.
        :param theta: Orientación actual del robot en radianes.
        :return: Ángulo absoluto en radianes.
        """
        mapping = {
            "front": 0.0,
            "left": np.pi / 2,
            "right": -np.pi / 2,
            "back": np.pi,
        }
        angle = theta + mapping.get(direction, 0.0)
        logger.debug(f"Dirección '{direction}' convertida a ángulo {angle} radianes (theta base: {theta})")
        return angle

    def get_map(self) -> np.ndarray:
        """
        Devuelve una copia del mapa de ocupación actual.
        :return: np.ndarray con valores de ocupación (0.0 a 1.0).
        """
        try:
            return self.occupancy_grid.copy()
        except Exception as e:
            logger.exception(f"Error al obtener el mapa de ocupación: {e}")
            return np.zeros(self.map_size, dtype=np.float32)

    def get_pose(self) -> Tuple[int, int, float]:
        """
        Devuelve la pose estimada actual del robot (x, y, theta).
        :return: Tupla (x, y, theta)
        """
        try:
            return self.robot_pose
        except Exception as e:
            logger.exception(f"Error al obtener la pose del robot: {e}")
            return (0, 0, 0.0)

    def reset(self):
        """
        Reinicia el mapa y la pose del robot a los valores iniciales.
        """
        try:
            self.occupancy_grid = np.zeros(self.map_size, dtype=np.float32)
            self.robot_pose = (self.map_size[0] // 2, self.map_size[1] // 2, 0.0)
            logger.info("SLAM reiniciado: mapa y pose restaurados a valores iniciales.")
        except Exception as e:
            logger.exception(f"Error al reiniciar SLAM: {e}")

    def save_map(self, filename: str) -> bool:
        """
        Guarda el mapa de ocupación en un archivo .npy de numpy.
        :param filename: Ruta del archivo donde guardar el mapa.
        :return: True si se guardó correctamente, False en caso de error.
        """
        try:
            np.save(filename, self.occupancy_grid)
            logger.info(f"Mapa de ocupación guardado en {filename}")
            return True
        except Exception as e:
            logger.exception(f"Error al guardar el mapa de ocupación: {e}")
            return False

    def load_map(self, filename: str) -> bool:
        """
        Carga un mapa de ocupación desde un archivo .npy de numpy.
        :param filename: Ruta del archivo desde donde cargar el mapa.
        :return: True si se cargó correctamente, False en caso de error.
        """
        try:
            loaded = np.load(filename)
            if loaded.shape != self.map_size:
                logger.error(f"El mapa cargado tiene dimensiones {loaded.shape}, esperado {self.map_size}")
                return False
            self.occupancy_grid = loaded
            logger.info(f"Mapa de ocupación cargado desde {filename}")
            return True
        except Exception as e:
            logger.exception(f"Error al cargar el mapa de ocupación: {e}")
            return False

    def is_occupied(self, x: int, y: int, threshold: float = 0.5) -> Optional[bool]:
        """
        Verifica si una celda específica del mapa está ocupada según un umbral.
        :param x: Coordenada X de la celda.
        :param y: Coordenada Y de la celda.
        :param threshold: Umbral de ocupación (por defecto 0.5).
        :return: True si ocupada, False si libre, None si fuera de rango.
        """
        try:
            if 0 <= x < self.map_size[0] and 0 <= y < self.map_size[1]:
                return self.occupancy_grid[x, y] >= threshold
            else:
                logger.warning(f"Consulta de ocupación fuera de rango: ({x}, {y})")
                return None
        except Exception as e:
            logger.exception(f"Error al consultar ocupación en ({x}, {y}): {e}")
            return None

# Ejemplo de uso profesional y robusto
if __name__ == "__main__":
    # Configura el logging para consola con formato detallado
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
    )
    try:
        # Inicializa el SLAM con un mapa pequeño para pruebas
        slam = SimpleSLAM(map_size=(50, 50), resolution=0.05)
        # Simula una actualización con sensores y odometría
        test_sensor_data = {"front": 1.0, "left": 0.5, "right": 0.7, "back": 1.2}
        test_odometry = (0.05, 0, 0.1)
        slam.update(test_sensor_data, test_odometry)
        # Imprime la pose y la suma de ocupación del mapa
        print("Pose estimada:", slam.get_pose())
        print("Suma de ocupación del mapa:", np.sum(slam.get_map()))
        # Guarda y carga el mapa para probar persistencia
        slam.save_map("test_map.npy")
        slam.reset()
        slam.load_map("test_map.npy")
        print("Mapa restaurado, suma de ocupación:", np.sum(slam.get_map()))
    except Exception as e:
        logger.critical(f"Error crítico en el ejemplo de uso de SLAM: {e}")