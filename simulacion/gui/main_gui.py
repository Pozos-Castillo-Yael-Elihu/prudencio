import tkinter as tk
from tkinter import ttk, messagebox
from PIL import Image, ImageTk
import cv2
import math
import numpy as np
import json
import threading
import os
import time  # Agrega esta línea para importar time

from simulacion.shield_sim import MonsterMotorShieldSim
from simulacion.esp32cam_sim import ESP32CamSim
from simulacion.servo_mg996r_sim import ServoMG996RSim
from simulacion.buzzer_sim import BuzzerSim
from simulacion.sensor_linea_sim import SensorLineaSim
from simulacion.sensor_distancia_sim import SensorDistanciaSim
from simulacion.pantalla_gc9a01_sim import PantallaGC9A01Sim

from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from mpl_toolkits.mplot3d import Axes3D  # noqa: F401
import matplotlib.pyplot as plt

CAR_LENGTH_CM = 110
CAR_WIDTH_CM = 65
CAR_HEIGHT_CM = 50
WHEEL_RADIUS_CM = 13
SCALE = 3  # 1 pixel = 3 cm
SCENARIO_PATH = "simulacion/escenarios/escenario_prueba.json"

class SimuladorGUI(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Simulación Prudencio - Hardware y Software")
        self.geometry("1100x600")
        self.resizable(False, False)

        # Instancias de simulación
        self.shield = MonsterMotorShieldSim()
        self.servo = ServoMG996RSim()
        self.buzzer = BuzzerSim()
        self.cam = ESP32CamSim()
        self.sensor_linea = SensorLineaSim()
        self.sensor_distancia = SensorDistanciaSim()
        self.pantalla = PantallaGC9A01Sim()

        # Estado de navegación y mapeo
        self.car_pose = {"x": 150, "y": 200, "z": WHEEL_RADIUS_CM, "theta": 0}
        self.path = [self.car_pose.copy()]
        self.map_points = []
        self.obstacles = []  # Asegura que siempre exista
        self.goal = None
        self.running_nav = False
        self.nav_thread = None

        # Cargar escenario y datos de IA
        self.escenario = None
        self.ia_sim_data = None
        try:
            with open(SCENARIO_PATH, "r", encoding="utf-8") as f:
                escenario_json = json.load(f)
                self.escenario = escenario_json
                # Cargar datos de IA si existen
                self.ia_sim_data = escenario_json.get("ia_simulacion", None)
        except Exception as e:
            print(f"[Simulación] No se pudo cargar el escenario: {e}")
            self.escenario = None
            self.ia_sim_data = None

        # Modelos de IA simulados
        self.ia_models = self.load_ia_models()

        # Interfaz
        self.create_widgets()
        self.after_id = None

        # Actualización periódica de la pose y escena
        self._schedule_periodic_update()

    def _schedule_periodic_update(self):
        # Actualiza la pose y la escena cada 200 ms
        self.update_pose_label()
        self.update_3d_scene()
        self.after(200, self._schedule_periodic_update)

    def load_ia_models(self):
        """
        Carga los modelos de IA simulados necesarios para la simulación.
        """
        ia_models = {}
        # Simulación de modelos de IA: detección de caras, objetos, emociones
        if self.ia_sim_data:
            ia_models["face_recognition"] = self.ia_sim_data.get("face_recognition", [])
            ia_models["object_detection"] = self.ia_sim_data.get("object_detection", [])
            ia_models["emotion_recognition"] = self.ia_sim_data.get("emotion_recognition", [])
        else:
            ia_models["face_recognition"] = []
            ia_models["object_detection"] = []
            ia_models["emotion_recognition"] = []
        return ia_models

    def get_sim_ia_status(self):
        """
        Devuelve un dict simulando el estado de la IA, útil para pruebas de integración.
        """
        return {
            "faces": self.ia_models.get("face_recognition", []),
            "objects": self.ia_models.get("object_detection", []),
            "emotions": self.ia_models.get("emotion_recognition", []),
            "extra": f"Simulación: {len(self.ia_models.get('face_recognition', []))} caras, "
                     f"{len(self.ia_models.get('object_detection', []))} objetos, "
                     f"{len(self.ia_models.get('emotion_recognition', []))} emociones"
        }

    def create_widgets(self):
        notebook = ttk.Notebook(self)
        notebook.pack(fill="both", expand=True)

        # --- Tab Hardware ---
        frame_hw = ttk.Frame(notebook)
        notebook.add(frame_hw, text="Hardware Simulado")

        # Motor Shield
        frame_motors = ttk.LabelFrame(frame_hw, text="Monster Motor Shield")
        frame_motors.pack(fill="x", padx=10, pady=5)
        ttk.Button(frame_motors, text="Adelante", command=lambda: self.move_car(10, 0)).pack(side="left", padx=5)
        ttk.Button(frame_motors, text="Atrás", command=lambda: self.move_car(-10, 0)).pack(side="left", padx=5)
        ttk.Button(frame_motors, text="Izquierda", command=lambda: self.move_car(0, -math.pi/12)).pack(side="left", padx=5)
        ttk.Button(frame_motors, text="Derecha", command=lambda: self.move_car(0, math.pi/12)).pack(side="left", padx=5)
        ttk.Button(frame_motors, text="Detener", command=self.reset_pose).pack(side="left", padx=5)
        self.motor_status = ttk.Label(frame_motors, text="Estado: detenido")
        self.motor_status.pack(side="left", padx=10)

        # Servo
        frame_servo = ttk.LabelFrame(frame_hw, text="Servo MG996R")
        frame_servo.pack(fill="x", padx=10, pady=5)
        self.servo_angle = tk.IntVar(value=90)
        ttk.Scale(frame_servo, from_=0, to=180, variable=self.servo_angle, orient="horizontal", command=self.set_servo_angle).pack(fill="x", padx=5)
        self.servo_label = ttk.Label(frame_servo, text="Ángulo: 90")
        self.servo_label.pack(side="left", padx=10)

        # Buzzer
        frame_buzzer = ttk.LabelFrame(frame_hw, text="Buzzer")
        frame_buzzer.pack(fill="x", padx=10, pady=5)
        ttk.Button(frame_buzzer, text="Beep", command=self.buzzer.beep).pack(side="left", padx=5)

        # Cámara
        frame_cam = ttk.LabelFrame(frame_hw, text="ESP32-CAM (simulada)")
        frame_cam.pack(fill="x", padx=10, pady=5)
        ttk.Button(frame_cam, text="Iniciar Stream", command=self.start_cam_stream).pack(side="left", padx=5)
        ttk.Button(frame_cam, text="Detener Stream", command=self.stop_cam_stream).pack(side="left", padx=5)
        self.cam_label = ttk.Label(frame_cam)
        self.cam_label.pack(side="left", padx=10)

        # Sensores
        frame_sensores = ttk.LabelFrame(frame_hw, text="Sensores")
        frame_sensores.pack(fill="x", padx=10, pady=5)
        ttk.Button(frame_sensores, text="Leer Línea", command=self.read_line_sensor).pack(side="left", padx=5)
        self.linea_label = ttk.Label(frame_sensores, text="Línea: -")
        self.linea_label.pack(side="left", padx=10)
        ttk.Button(frame_sensores, text="Leer Distancia", command=self.read_distance_sensor).pack(side="left", padx=5)
        self.dist_label = ttk.Label(frame_sensores, text="Distancia: -")
        self.dist_label.pack(side="left", padx=10)

        # Pantalla GC9A01
        frame_pantalla = ttk.LabelFrame(frame_hw, text="Pantalla GC9A01")
        frame_pantalla.pack(fill="x", padx=10, pady=5)
        self.pantalla_entry = ttk.Entry(frame_pantalla, width=30)
        self.pantalla_entry.pack(side="left", padx=5)
        ttk.Button(frame_pantalla, text="Mostrar", command=self.display_on_screen).pack(side="left", padx=5)
        ttk.Button(frame_pantalla, text="Limpiar", command=self.clear_screen).pack(side="left", padx=5)
        self.pantalla_label = ttk.Label(frame_pantalla, text="Contenido: ")
        self.pantalla_label.pack(side="left", padx=10)

        # --- Tab 3D Navegación ---
        frame_3d = ttk.Frame(notebook)
        notebook.add(frame_3d, text="Navegación 3D")

        # Matplotlib Figure
        self.fig = plt.figure(figsize=(6, 5))
        self.ax = self.fig.add_subplot(111, projection='3d')
        self.canvas3d = FigureCanvasTkAgg(self.fig, master=frame_3d)
        self.canvas3d.get_tk_widget().pack(side="left", fill="both", expand=True, padx=10, pady=10)

        # Controles de navegación/mapa
        control_frame = ttk.Frame(frame_3d)
        control_frame.pack(side="right", fill="y", padx=10, pady=10)
        ttk.Label(control_frame, text="Controles Navegación", font=("Segoe UI", 12, "bold")).pack(pady=8)
        btns = [
            ("↑", lambda: self.move_car(10, 0)),
            ("←", lambda: self.move_car(0, -math.pi/12)),
            ("→", lambda: self.move_car(0, math.pi/12)),
            ("↓", lambda: self.move_car(-10, 0)),
            ("⟳", self.reset_pose)
        ]
        for txt, cmd in btns:
            ttk.Button(control_frame, text=txt, width=6, command=cmd).pack(pady=3)
        ttk.Separator(control_frame, orient="horizontal").pack(fill="x", pady=10)
        ttk.Label(control_frame, text="Mapeo", font=("Segoe UI", 11, "bold")).pack(pady=6)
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
        self.update_3d_scene()
        ttk.Separator(control_frame, orient="horizontal").pack(fill="x", pady=10)
        ttk.Button(control_frame, text="Ver Estado IA Simulada", command=self.show_ia_status_popup).pack(pady=3)
        ttk.Separator(control_frame, orient="horizontal").pack(fill="x", pady=10)
        ttk.Button(control_frame, text="Exportar Imagen 3D", command=self.export_scene_image).pack(pady=3)

    # --- 3D Navigation/Mapping Logic ---
    def update_3d_scene(self):
        self.ax.clear()
        # Ejes y límites
        self.ax.set_xlim(0, 700)
        self.ax.set_ylim(0, 500)
        self.ax.set_zlim(0, 100)
        self.ax.set_xlabel("X (px)")
        self.ax.set_ylabel("Y (px)")
        self.ax.set_zlabel("Z (cm)")
        self.ax.view_init(elev=30, azim=135)

        # Trayectoria
        if len(self.path) > 1:
            xs = [p["x"] for p in self.path]
            ys = [p["y"] for p in self.path]
            zs = [p["z"] for p in self.path]
            self.ax.plot(xs, ys, zs, color="#43A047", linewidth=2, label="Trayectoria")

        # Puntos de mapeo
        if self.map_points:
            mx, my, mz = zip(*self.map_points)
            self.ax.scatter(mx, my, mz, c="#FFD600", s=30, label="Mapa")

        # Obstáculos
        if hasattr(self, "obstacles") and self.obstacles:
            ox, oy, oz = zip(*self.obstacles)
            self.ax.scatter(ox, oy, oz, c="#FF1744", s=60, marker="o", alpha=0.7, label="Obstáculo")

        # Meta
        if hasattr(self, "goal") and self.goal:
            gx, gy, gz = self.goal
            self.ax.scatter([gx], [gy], [gz], c="#00E676", s=80, marker="*", label="Meta")

        # Carro (cuboid)
        self.draw_car_3d(self.car_pose["x"], self.car_pose["y"], self.car_pose["z"], self.car_pose["theta"])

        self.ax.legend(loc="upper left")
        self.canvas3d.draw()

    def draw_car_3d(self, x, y, z, theta):
        l = CAR_LENGTH_CM / SCALE
        w = CAR_WIDTH_CM / SCALE
        h = CAR_HEIGHT_CM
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
        from mpl_toolkits.mplot3d.art3d import Poly3DCollection
        for face in faces:
            self.ax.add_collection3d(
                Poly3DCollection(
                    [translated[face]],
                    facecolors="#1E88E5", linewidths=0.5, edgecolors="#111", alpha=0.7
                )
            )
        # Flecha de orientación
        arrow_len = 40
        x2 = x + arrow_len * math.cos(theta)
        y2 = y + arrow_len * math.sin(theta)
        self.ax.plot([x, x2], [y, y2], [z + h/2, z + h/2], color="#FFD600", linewidth=3)

    def move_car(self, distance_cm, dtheta):
        theta = self.car_pose["theta"] + dtheta
        x = self.car_pose["x"] + (distance_cm / SCALE) * math.cos(theta)
        y = self.car_pose["y"] + (distance_cm / SCALE) * math.sin(theta)
        self.car_pose = {"x": x, "y": y, "z": WHEEL_RADIUS_CM, "theta": theta}
        self.path.append(self.car_pose.copy())
        self.update_pose_label()
        self.update_3d_scene()

    def reset_pose(self):
        self.car_pose = {"x": 150, "y": 200, "z": WHEEL_RADIUS_CM, "theta": 0}
        self.path = [self.car_pose.copy()]
        self.update_3d_scene()
        self.update_pose_label()

    def add_map_point(self):
        px, py, pz = self.car_pose["x"], self.car_pose["y"], self.car_pose["z"]
        self.map_points.append((px, py, pz))
        self.update_3d_scene()

    def clear_map(self):
        self.map_points.clear()
        self.update_3d_scene()

    def add_obstacle(self):
        if not hasattr(self, "obstacles"):
            self.obstacles = []
        px, py, pz = self.car_pose["x"], self.car_pose["y"], self.car_pose["z"]
        self.obstacles.append((px, py, pz))
        self.update_3d_scene()

    def clear_obstacles(self):
        self.obstacles = []
        self.update_3d_scene()

    def set_goal(self):
        self.goal = (self.car_pose["x"], self.car_pose["y"], self.car_pose["z"])
        self.update_3d_scene()

    def start_navigation(self):
        if not hasattr(self, "goal") or self.goal is None:
            messagebox.showinfo("Navegación", "Primero fija una meta.")
            return
        if hasattr(self, "running_nav") and self.running_nav:
            return
        self.running_nav = True
        self.nav_thread = threading.Thread(target=self.navigate_to_goal, daemon=True)
        self.nav_thread.start()

    def stop_navigation(self):
        self.running_nav = False

    def navigate_to_goal(self):
        while getattr(self, "running_nav", False) and hasattr(self, "goal") and self.goal:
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

    def update_pose_label(self):
        x_cm = self.car_pose["x"] * SCALE
        y_cm = self.car_pose["y"] * SCALE
        theta_deg = math.degrees(self.car_pose["theta"]) % 360
        self.pose_label.config(text=f"Pose: X={x_cm:.1f}cm  Y={y_cm:.1f}cm  θ={theta_deg:.1f}°")

    # --- Mejoras: Mostrar estado de IA simulado en consola y ventana ---
    def show_ia_status_popup(self):
        ia_status = self.get_sim_ia_status()
        msg = (
            f"Caras detectadas: {len(ia_status['faces'])}\n"
            f"Objetos detectados: {len(ia_status['objects'])}\n"
            f"Emociones: {ia_status['emotions']}\n"
            f"Extra: {ia_status['extra']}"
        )
        messagebox.showinfo("Estado IA Simulada", msg)

    # --- Mejora: Guardar imagen de la escena 3D ---
    def export_scene_image(self):
        from tkinter import filedialog
        file_path = filedialog.asksaveasfilename(
            defaultextension=".png",
            filetypes=[("PNG Image", "*.png"), ("All Files", "*.*")]
        )
        if file_path:
            self.fig.savefig(file_path, dpi=180)
            messagebox.showinfo("Exportar Imagen", f"Escena exportada a:\n{file_path}")

    # --- Mejora: Tooltips para los botones principales ---
    def add_tooltip(self, widget, text):
        def on_enter(event):
            self.tooltip = tk.Toplevel(widget)
            self.tooltip.wm_overrideredirect(True)
            x = widget.winfo_rootx() + 40
            y = widget.winfo_rooty() + 20
            self.tooltip.wm_geometry(f"+{x}+{y}")
            label = tk.Label(self.tooltip, text=text, bg="#23272e", fg="#ffd600", font=("Segoe UI", 9), relief="solid", borderwidth=1)
            label.pack()
        def on_leave(event):
            if hasattr(self, "tooltip") and self.tooltip:
                self.tooltip.destroy()
                self.tooltip = None
        widget.bind("<Enter>", on_enter)
        widget.bind("<Leave>", on_leave)

    # --- Mejora: Añadir tooltips a los botones principales en create_widgets ---
    def create_widgets(self):
        # ...existing code...
        # Ejemplo para añadir tooltips:
        # self.add_tooltip(btn, "Texto de ayuda")
        # Puedes añadirlo a los botones que desees, por ejemplo:
        # self.add_tooltip(btn_export, "Exporta la escena 3D a PNG")
        pass  # El resto de create_widgets ya está implementado arriba

    # --- Hardware Simulación (sin cambios) ---
    def update_motor_status(self):
        status = self.shield.get_status()
        self.motor_status.config(text=f"Estado: {status['status']} | L: {status['left_speed']} R: {status['right_speed']}")

    def set_servo_angle(self, val):
        angle = int(float(val))
        self.servo.set_angle(angle)
        self.servo_label.config(text=f"Ángulo: {angle}")

    def start_cam_stream(self):
        self.cam.start_stream()
        self.update_cam_frame()

    def stop_cam_stream(self):
        self.cam.stop_stream()
        if self.after_id:
            self.after_cancel(self.after_id)
            self.after_id = None
        self.cam_label.config(image="")

    def update_cam_frame(self):
        frame = self.cam.get_frame()
        if frame is not None:
            img = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            img = Image.fromarray(img)
            img = img.resize((320, 240))
            imgtk = ImageTk.PhotoImage(image=img)
            self.cam_label.imgtk = imgtk
            self.cam_label.config(image=imgtk)
        if self.cam.streaming:
            self.after_id = self.after(50, self.update_cam_frame)

    def read_line_sensor(self):
        value = self.sensor_linea.read()
        self.linea_label.config(text=f"Línea: {value}")

    def read_distance_sensor(self):
        value = self.sensor_distancia.read()
        self.dist_label.config(text=f"Distancia: {value} cm")

    def display_on_screen(self):
        text = self.pantalla_entry.get()
        self.pantalla.display_text(text)
        self.pantalla_label.config(text=f"Contenido: {self.pantalla.content}")

    def clear_screen(self):
        self.pantalla.clear()
        self.pantalla_label.config(text="Contenido: ")

if __name__ == "__main__":
    app = SimuladorGUI()
    app.mainloop()