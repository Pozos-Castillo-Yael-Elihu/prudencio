import tkinter as tk
from tkinter import ttk
import math
import numpy as np
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from mpl_toolkits.mplot3d.art3d import Poly3DCollection, Line3DCollection
import queue
import threading
import time

# Dimensiones aproximadas de un Ford Mustang (2024) en cm
CAR_LENGTH_CM = 478
CAR_WIDTH_CM = 191
CAR_HEIGHT_CM = 138
WHEEL_RADIUS_CM = 34
WHEEL_WIDTH_CM = 25
WHEELBASE_CM = 272
FRONT_OVERHANG = 90
REAR_OVERHANG = 116

CAR_COLOR = "#1E2327"
WHEEL_COLOR = "#222"
RIM_COLOR = "#B0B0B0"
WINDOW_COLOR = "#3A5A8C"
LIGHT_COLOR = "#F7E600"
GRILL_COLOR = "#222"
DETAIL_COLOR = "#C41E3A"
BG_COLOR = "#18181b"
MAP_BG = "#222"
PATH_COLOR = "#43A047"
POSE_COLOR = "#FFD600"
OBSTACLE_COLOR = "#FF1744"
GOAL_COLOR = "#00E676"
AXIS_COLOR = "#00BFFF"

SCALE = 8  # 1 pixel = 8 cm

class SimuladorCarro3D(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Simulador Mustang 3D - Navegación y Mapeo")
        self.geometry("1100x700")
        self.resizable(False, False)
        self.configure(bg=BG_COLOR)

        # Estado del carro y entorno
        self.car_pose = {"x": 200, "y": 200, "z": WHEEL_RADIUS_CM, "theta": 0, "wheel_angle": 0}
        self.path = [self.car_pose.copy()]
        self.map_points = []
        self.obstacles = []
        self.goal = None
        self.nav_queue = queue.Queue()
        self.running_nav = False
        self.nav_thread = None

        self.create_widgets()
        self.update_3d_scene()

    def create_widgets(self):
        import matplotlib.pyplot as plt
        main_frame = ttk.Frame(self)
        main_frame.pack(fill="both", expand=True)

        self.fig = plt.figure(figsize=(8, 6))
        self.ax = self.fig.add_subplot(111, projection='3d')
        self.canvas3d = FigureCanvasTkAgg(self.fig, master=main_frame)
        self.canvas3d.get_tk_widget().pack(side="left", fill="both", expand=True, padx=10, pady=10)

        control_frame = ttk.Frame(main_frame)
        control_frame.pack(side="right", fill="y", padx=10, pady=10)

        ttk.Label(control_frame, text="Controles de Movimiento", font=("Segoe UI", 12, "bold")).pack(pady=8)
        btns = [
            ("↑", lambda: self.move_car(20, 0)),
            ("←", lambda: self.move_car(0, -math.pi/18)),
            ("→", lambda: self.move_car(0, math.pi/18)),
            ("↓", lambda: self.move_car(-20, 0)),
            ("⟳", self.reset_pose)
        ]
        for txt, cmd in btns:
            ttk.Button(control_frame, text=txt, width=6, command=cmd).pack(pady=3)

        ttk.Separator(control_frame, orient="horizontal").pack(fill="x", pady=10)
        ttk.Label(control_frame, text="Simulación de Mapeo", font=("Segoe UI", 11, "bold")).pack(pady=6)
        ttk.Button(control_frame, text="Agregar Punto Mapa", command=self.add_map_point).pack(pady=3)
        ttk.Button(control_frame, text="Limpiar Mapa", command=self.clear_map).pack(pady=3)

        ttk.Separator(control_frame, orient="horizontal").pack(fill="x", pady=10)
        ttk.Label(control_frame, text="Obstáculos", font=("Segoe UI", 11, "bold")).pack(pady=6)
        ttk.Button(control_frame, text="Agregar Obstáculo", command=self.add_obstacle).pack(pady=3)
        ttk.Button(control_frame, text="Limpiar Obstáculos", command=self.clear_obstacles).pack(pady=3)

        ttk.Separator(control_frame, orient="horizontal").pack(fill="x", pady=10)
        ttk.Label(control_frame, text="Navegación Automática", font=("Segoe UI", 11, "bold")).pack(pady=6)
        ttk.Button(control_frame, text="Fijar Meta", command=self.set_goal).pack(pady=3)
        ttk.Button(control_frame, text="Iniciar Navegación", command=self.start_navigation).pack(pady=3)
        ttk.Button(control_frame, text="Detener Navegación", command=self.stop_navigation).pack(pady=3)

        ttk.Separator(control_frame, orient="horizontal").pack(fill="x", pady=10)
        ttk.Label(control_frame, text="Estado", font=("Segoe UI", 11, "bold")).pack(pady=6)
        self.pose_label = ttk.Label(control_frame, text="")
        self.pose_label.pack(pady=3)
        self.update_pose_label()

    def update_3d_scene(self):
        self.ax.clear()
        self.ax.set_facecolor(MAP_BG)
        self.ax.set_xlim(0, 700)
        self.ax.set_ylim(0, 500)
        self.ax.set_zlim(0, 100)
        self.ax.set_xlabel("X (px)")
        self.ax.set_ylabel("Y (px)")
        self.ax.set_zlabel("Z (cm)")
        self.ax.view_init(elev=22, azim=120)

        # Ejes de referencia globales
        self.ax.quiver(0, 0, 0, 80, 0, 0, color=AXIS_COLOR, linewidth=2)
        self.ax.quiver(0, 0, 0, 0, 80, 0, color="#FF00FF", linewidth=2)
        self.ax.quiver(0, 0, 0, 0, 0, 80, color="#00FF00", linewidth=2)

        # Trayectoria
        if len(self.path) > 1:
            xs = [p["x"] for p in self.path]
            ys = [p["y"] for p in self.path]
            zs = [p["z"] for p in self.path]
            self.ax.plot(xs, ys, zs, color=PATH_COLOR, linewidth=2, label="Trayectoria")

        # Puntos de mapeo
        if self.map_points:
            mx, my, mz = zip(*self.map_points)
            self.ax.scatter(mx, my, mz, c=POSE_COLOR, s=30, label="Mapa")

        # Obstáculos
        for ox, oy, oz, r in self.obstacles:
            u, v = np.mgrid[0:2*np.pi:12j, 0:np.pi:6j]
            xs = ox + r * np.cos(u) * np.sin(v)
            ys = oy + r * np.sin(u) * np.sin(v)
            zs = oz + r * np.cos(v)
            self.ax.plot_surface(xs, ys, zs, color=OBSTACLE_COLOR, alpha=0.5)

        # Meta
        if self.goal:
            gx, gy, gz = self.goal
            self.ax.scatter([gx], [gy], [gz], c=GOAL_COLOR, s=80, marker="*", label="Meta")

        # Carro Mustang 3D detallado
        self.draw_mustang_3d(self.car_pose["x"], self.car_pose["y"], self.car_pose["z"], self.car_pose["theta"], self.car_pose.get("wheel_angle", 0))

        self.ax.legend(loc="upper left")
        self.canvas3d.draw()

    def draw_mustang_3d(self, x, y, z, theta, wheel_angle):
        # Carrocería principal
        l = CAR_LENGTH_CM / SCALE
        w = CAR_WIDTH_CM / SCALE
        h = CAR_HEIGHT_CM / SCALE

        # Cuerpo principal
        corners = np.array([
            [-l/2, -w/2, 0], [l/2, -w/2, 0], [l/2, w/2, 0], [-l/2, w/2, 0],
            [-l/2, -w/2, h], [l/2, -w/2, h], [l/2, w/2, h], [-l/2, w/2, h]
        ])
        R = np.array([
            [math.cos(theta), -math.sin(theta), 0],
            [math.sin(theta), math.cos(theta), 0],
            [0, 0, 1]
        ])
        rotated = np.dot(corners, R.T)
        translated = rotated + np.array([x, y, z])
        faces = [
            [0, 1, 2, 3], [4, 5, 6, 7],
            [0, 1, 5, 4], [1, 2, 6, 5],
            [2, 3, 7, 6], [3, 0, 4, 7]
        ]
        for face in faces:
            self.ax.add_collection3d(
                Poly3DCollection(
                    [translated[face]],
                    facecolors=CAR_COLOR, linewidths=0.5, edgecolors="#111", alpha=0.85
                )
            )

        # Ventanas laterales y parabrisas
        win_h = h * 0.5
        win_corners = np.array([
            [-l/4, -w/2+2, win_h], [l/4, -w/2+2, win_h], [l/4, w/2-2, win_h], [-l/4, w/2-2, win_h],
            [-l/4, -w/2+2, h], [l/4, -w/2+2, h], [l/4, w/2-2, h], [-l/4, w/2-2, h]
        ])
        win_rot = np.dot(win_corners, R.T) + np.array([x, y, z])
        for face in [[0, 1, 2, 3], [4, 5, 6, 7]]:
            self.ax.add_collection3d(
                Poly3DCollection([win_rot[face]], facecolors=WINDOW_COLOR, linewidths=0.2, edgecolors="#222", alpha=0.5)
            )

        # Parrilla delantera
        grill_w = w * 0.7
        grill_h = h * 0.2
        grill_z = z + h * 0.25
        grill_x = x + (l/2) * math.cos(theta)
        grill_y = y + (l/2) * math.sin(theta)
        grill_corners = np.array([
            [grill_x, grill_y, grill_z],
            [grill_x, grill_y, grill_z + grill_h],
            [grill_x, grill_y + grill_w/2, grill_z + grill_h],
            [grill_x, grill_y + grill_w/2, grill_z]
        ])
        self.ax.add_collection3d(
            Poly3DCollection([grill_corners], facecolors=GRILL_COLOR, linewidths=0.2, edgecolors="#111", alpha=0.7)
        )

        # Faros delanteros
        for side in [-1, 1]:
            fx = x + (l/2) * math.cos(theta)
            fy = y + side * (w/2) * math.sin(theta)
            fz = z + h * 0.7
            self.ax.scatter([fx], [fy], [fz], c=LIGHT_COLOR, s=60, marker="o", alpha=0.8)

        # Detalles: líneas de carrocería
        for frac in np.linspace(-0.4, 0.4, 5):
            lx = x + frac * l * math.cos(theta)
            ly = y + frac * l * math.sin(theta)
            lz1 = z + h * 0.1
            lz2 = z + h * 0.9
            self.ax.plot([lx, lx], [ly, ly], [lz1, lz2], color=DETAIL_COLOR, linewidth=0.7, alpha=0.5)

        # Llantas (con ejes de rotación)
        wheelbase = WHEELBASE_CM / SCALE
        wx = l/2 - FRONT_OVERHANG/SCALE - WHEEL_RADIUS_CM/SCALE
        wy = w/2 - WHEEL_RADIUS_CM/SCALE - 2
        wheel_positions = [
            [+wx, +wy], [+wx, -wy], [-wx, +wy], [-wx, -wy]
        ]
        for i, (dx, dy) in enumerate(wheel_positions):
            # Eje de rotación (flecha)
            wxr = x + dx * math.cos(theta) - dy * math.sin(theta)
            wyr = y + dx * math.sin(theta) + dy * math.cos(theta)
            wzr = z + WHEEL_RADIUS_CM / 2
            axis_len = WHEEL_WIDTH_CM / SCALE * 1.2
            # Eje de rotación
            self.ax.plot(
                [wxr - axis_len/2 * math.sin(theta), wxr + axis_len/2 * math.sin(theta)],
                [wyr + axis_len/2 * math.cos(theta), wyr - axis_len/2 * math.cos(theta)],
                [wzr, wzr],
                color="#FFD700", linewidth=2, alpha=0.8
            )
            # Llantas (con rotación)
            wheel_theta = theta
            if i < 2:  # Llantas delanteras pueden girar
                wheel_theta += wheel_angle
            self.draw_wheel_3d(wxr, wyr, wzr, wheel_theta, WHEEL_RADIUS_CM/SCALE, WHEEL_WIDTH_CM/SCALE)

        # Flecha de orientación del vehículo
        arrow_len = 40
        x2 = x + arrow_len * math.cos(theta)
        y2 = y + arrow_len * math.sin(theta)
        self.ax.plot([x, x2], [y, y2], [z + h/2, z + h/2], color=POSE_COLOR, linewidth=3)

    def draw_wheel_3d(self, x, y, z, theta, radius, width):
        n = 18
        angles = np.linspace(0, 2*np.pi, n)
        # Cuerpo de la llanta
        for i in range(n-1):
            x1 = x + radius * math.cos(angles[i]) * math.cos(theta)
            y1 = y + radius * math.cos(angles[i]) * math.sin(theta)
            x2 = x + radius * math.cos(angles[i+1]) * math.cos(theta)
            y2 = y + radius * math.cos(angles[i+1]) * math.sin(theta)
            z1 = z + radius * math.sin(angles[i])
            z2 = z + radius * math.sin(angles[i+1])
            self.ax.add_collection3d(
                Poly3DCollection([[
                    [x1, y1, z1], [x2, y2, z2], [x2, y2, z2+width], [x1, y1, z1+width]
                ]], facecolors=WHEEL_COLOR, edgecolors="#111", alpha=0.9)
            )
        # Aros
        for dz in [0, width]:
            circle = [[
                x + radius * math.cos(a) * math.cos(theta),
                y + radius * math.cos(a) * math.sin(theta),
                z + radius * math.sin(a) + dz
            ] for a in angles]
            self.ax.add_collection3d(
                Poly3DCollection([circle], facecolors=RIM_COLOR, edgecolors="#888", alpha=0.7)
            )

    # --- Movimiento y navegación manual ---
    def move_car(self, distance_cm, dtheta):
        theta = self.car_pose["theta"] + dtheta
        x = self.car_pose["x"] + (distance_cm / SCALE) * math.cos(theta)
        y = self.car_pose["y"] + (distance_cm / SCALE) * math.sin(theta)
        wheel_angle = self.car_pose.get("wheel_angle", 0)
        # Simula giro de ruedas delanteras
        if dtheta != 0:
            wheel_angle = max(-math.pi/6, min(math.pi/6, wheel_angle + dtheta))
        else:
            wheel_angle *= 0.8  # Regresa a posición central
        # Evita colisión con obstáculos
        if not self.check_collision(x, y):
            self.car_pose = {"x": x, "y": y, "z": WHEEL_RADIUS_CM, "theta": theta, "wheel_angle": wheel_angle}
            self.path.append(self.car_pose.copy())
            self.update_pose_label()
            self.update_3d_scene()

    def reset_pose(self):
        self.car_pose = {"x": 200, "y": 200, "z": WHEEL_RADIUS_CM, "theta": 0, "wheel_angle": 0}
        self.path = [self.car_pose.copy()]
        self.update_3d_scene()
        self.update_pose_label()

    # --- Mapeo y obstáculos ---
    def add_map_point(self):
        px, py, pz = self.car_pose["x"], self.car_pose["y"], self.car_pose["z"]
        self.map_points.append((px, py, pz))
        self.update_3d_scene()

    def clear_map(self):
        self.map_points.clear()
        self.update_3d_scene()

    def add_obstacle(self):
        ox, oy, oz = self.car_pose["x"], self.car_pose["y"], 0
        r = 18
        self.obstacles.append((ox, oy, oz, r))
        self.update_3d_scene()

    def clear_obstacles(self):
        self.obstacles.clear()
        self.update_3d_scene()

    # --- Meta y navegación automática ---
    def set_goal(self):
        self.goal = (self.car_pose["x"], self.car_pose["y"], self.car_pose["z"])
        self.update_3d_scene()

    def start_navigation(self):
        if self.goal is None:
            tk.messagebox.showinfo("Navegación", "Primero fija una meta.")
            return
        if self.running_nav:
            return
        self.running_nav = True
        self.nav_thread = threading.Thread(target=self.navigate_to_goal, daemon=True)
        self.nav_thread.start()

    def stop_navigation(self):
        self.running_nav = False

    def navigate_to_goal(self):
        while self.running_nav and self.goal:
            gx, gy, gz = self.goal
            x, y, z, theta = self.car_pose["x"], self.car_pose["y"], self.car_pose["z"], self.car_pose["theta"]
            dx, dy = gx - x, gy - y
            dist = math.hypot(dx, dy)
            if dist < 10:
                self.running_nav = False
                break
            desired_theta = math.atan2(dy, dx)
            dtheta = desired_theta - theta
            while dtheta > math.pi: dtheta -= 2*math.pi
            while dtheta < -math.pi: dtheta += 2*math.pi
            if abs(dtheta) > 0.1:
                self.move_car(0, dtheta/3)
            else:
                self.move_car(12, 0)
            time.sleep(0.08)
        self.running_nav = False

    def check_collision(self, x, y):
        for ox, oy, oz, r in self.obstacles:
            if math.hypot(x - ox, y - oy) < r + (CAR_WIDTH_CM/(2*SCALE)):
                return True
        return False

    def update_pose_label(self):
        x_cm = self.car_pose["x"] * SCALE
        y_cm = self.car_pose["y"] * SCALE
        theta_deg = math.degrees(self.car_pose["theta"]) % 360
        self.pose_label.config(text=f"Pose: X={x_cm:.1f}cm  Y={y_cm:.1f}cm  θ={theta_deg:.1f}°")

def dibujar_carro(ax, x, y, z, theta):
    """
    Dibuja el modelo 3D del Mustang en el eje ax, usado por la GUI de backend.
    """
    # Instancia temporal para usar el método de instancia
    import types
    dummy = type("Dummy", (), {})()
    dummy.ax = ax
    # Usa wheel_angle=0 por defecto
    from math import isclose
    try:
        SimuladorCarro3D.draw_mustang_3d(dummy, x, y, z, theta, 0)
    except Exception as e:
        # Fallback: dibuja un cuboide simple si falla
        l = 478 / 8
        w = 191 / 8
        h = 138 / 8
        import numpy as np
        corners = np.array([
            [-l/2, -w/2, 0], [l/2, -w/2, 0], [l/2, w/2, 0], [-l/2, w/2, 0],
            [-l/2, -w/2, h], [l/2, -w/2, h], [l/2, w/2, h], [-l/2, w/2, h]
        ])
        R = np.array([
            [np.cos(theta), -np.sin(theta), 0],
            [np.sin(theta), np.cos(theta), 0],
            [0, 0, 1]
        ])
        rotated = np.dot(corners, R.T)
        translated = rotated + np.array([x, y, z])
        faces = [
            [0, 1, 2, 3], [4, 5, 6, 7],
            [0, 1, 5, 4], [1, 2, 6, 5],
            [2, 3, 7, 6], [3, 0, 4, 7]
        ]
        from mpl_toolkits.mplot3d.art3d import Poly3DCollection
        for face in faces:
            ax.add_collection3d(
                Poly3DCollection(
                    [translated[face]],
                    facecolors="#1976D2", linewidths=0.5, edgecolors="#111", alpha=0.7
                )
            )

if __name__ == "__main__":
    app = SimuladorCarro3D()
    app.mainloop()