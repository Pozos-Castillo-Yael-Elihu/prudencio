import math
import heapq
import logging

class PathPlanningError(Exception):
    """Excepción personalizada para errores en el planificador de rutas."""
    pass

class PathPlanner:
    def __init__(self, start, goal, obstacles, grid_size=1.0, max_iter=1000):
        """
        Inicializa el planificador de rutas.
        :param start: Coordenadas iniciales (x, y).
        :param goal: Coordenadas objetivo (x, y).
        :param obstacles: Lista de obstáculos [(x1, y1), (x2, y2), ...].
        :param grid_size: Tamaño de paso de la cuadrícula.
        :param max_iter: Máximo de iteraciones para evitar bucles infinitos.
        """
        if not (isinstance(start, tuple) and isinstance(goal, tuple)):
            raise PathPlanningError("Start y goal deben ser tuplas (x, y)")
        if not isinstance(obstacles, list):
            raise PathPlanningError("Obstacles debe ser una lista de tuplas (x, y)")
        self.start = tuple(map(float, start))
        self.goal = tuple(map(float, goal))
        self.obstacles = [tuple(map(float, o)) for o in obstacles]
        self.grid_size = float(grid_size)
        self.max_iter = int(max_iter)
        self.obstacle_radius = 0.8 * self.grid_size  # Radio de seguridad

    def euclidean_distance(self, point1, point2):
        """Calcula la distancia euclidiana entre dos puntos."""
        return math.hypot(point1[0] - point2[0], point1[1] - point2[1])

    def is_collision(self, point):
        """Verifica si el punto colisiona con algún obstáculo."""
        for obs in self.obstacles:
            if self.euclidean_distance(point, obs) < self.obstacle_radius:
                return True
        return False

    def neighbors(self, node):
        """Genera vecinos válidos (8 direcciones) para el nodo dado."""
        directions = [
            (self.grid_size, 0), (-self.grid_size, 0),
            (0, self.grid_size), (0, -self.grid_size),
            (self.grid_size, self.grid_size), (self.grid_size, -self.grid_size),
            (-self.grid_size, self.grid_size), (-self.grid_size, -self.grid_size)
        ]
        result = []
        for dx, dy in directions:
            neighbor = (round(node[0] + dx, 2), round(node[1] + dy, 2))
            if not self.is_collision(neighbor):
                result.append(neighbor)
        return result

    def plan_path(self):
        """
        Planifica una ruta usando A* evitando obstáculos.
        :return: Lista de puntos [(x1, y1), (x2, y2), ...].
        """
        try:
            open_set = []
            heapq.heappush(open_set, (0 + self.euclidean_distance(self.start, self.goal), 0, self.start, [self.start]))
            visited = set()
            iter_count = 0

            while open_set and iter_count < self.max_iter:
                _, cost, current, path = heapq.heappop(open_set)
                if self.euclidean_distance(current, self.goal) < self.grid_size:
                    final_path = path + [self.goal]
                    logging.info(f"Ruta encontrada en {iter_count} iteraciones: {final_path}")
                    return final_path
                if current in visited:
                    continue
                visited.add(current)
                for neighbor in self.neighbors(current):
                    if neighbor not in visited:
                        new_cost = cost + self.euclidean_distance(current, neighbor)
                        priority = new_cost + self.euclidean_distance(neighbor, self.goal)
                        heapq.heappush(open_set, (priority, new_cost, neighbor, path + [neighbor]))
                iter_count += 1

            raise PathPlanningError("No se pudo encontrar una ruta al objetivo (max_iter alcanzado)")
        except Exception as e:
            logging.error(f"Error en plan_path: {e}")
            raise PathPlanningError(f"Error en plan_path: {e}")

    def visualize(self, path=None):
        """Visualiza el entorno, obstáculos y la ruta (requiere matplotlib)."""
        try:
            import matplotlib.pyplot as plt
        except ImportError:
            print("matplotlib no está instalado. Instala con 'pip install matplotlib'")
            return
        obs_x, obs_y = zip(*self.obstacles) if self.obstacles else ([], [])
        plt.figure(figsize=(8, 8))
        plt.scatter(obs_x, obs_y, c='red', label='Obstáculos')
        plt.scatter(*self.start, c='green', label='Inicio')
        plt.scatter(*self.goal, c='blue', label='Meta')
        if path:
            px, py = zip(*path)
            plt.plot(px, py, '-o', c='purple', label='Ruta')
        plt.legend()
        plt.grid(True)
        plt.title("Planificación de Ruta (A*)")
        plt.show()