"""
SIMULADOR 3D DE ROBOT (MÓDULO DE INTERFAZ GRÁFICA)
==================================================

Este script implementa un visualizador 3D en tiempo real para el robot 'Mustang'.
A diferencia de implementaciones ingenuas en Matplotlib, esta versión está altamente
optimizada para evitar la fuga de memoria y el lag visual.

TÉCNICA DE OPTIMIZACIÓN (Vertex Caching):
-----------------------------------------
En lugar de limpiar (`cla()`) y redibujar (`plot()`) la escena en cada frame:
1. Se inicializan los objetos `Poly3DCollection` vacíos al inicio.
2. En cada ciclo de actualización, solo se modifican los vértices internos (`set_verts`).
Esto reduce la carga de la CPU/GPU drásticamente, permitiendo FPS estables.

ARQUITECTURA:
-------------
- `MustangModel`: Entidad lógica pura. Calcula transformaciones geométricas.
- `SimuladorRefactorizado`: Entidad de presentación (GUI). Maneja Tkinter y Matplotlib.

@author YoyobubuXD
@version 2.0 (Refactorizado)
"""

import tkinter as tk
from tkinter import ttk, messagebox
import math
import numpy as np
import threading
import time
import queue

from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure
from mpl_toolkits.mplot3d import Axes3D
from mpl_toolkits.mplot3d.art3d import Poly3DCollection

# Configuración del Mustang a escala (1 pixel = 8 cm)
SCALE = 8
CAR_L = 478 / SCALE
CAR_W = 191 / SCALE
CAR_H = 138 / SCALE
WHEEL_R = 34 / SCALE
WHEEL_W = 25 / SCALE
WHEELBASE = 272 / SCALE
FRONT_OVERHANG = 90 / SCALE

# Colores
COLORS = {
    "body": "#1E2327",
    "glass": "#3A5A8C",
    "lights": "#F7E600",
    "wheels": "#222222",
    "rims": "#B0B0B0",
    "path": "#43A047",
    "bg": "#222222"
}

class MustangModel:
    """Modelo de datos geométricos del coche con caché de vértices base."""
    def __init__(self):
        self._init_geometry()

    def _init_geometry(self):
        l, w, h = CAR_L, CAR_W, CAR_H
        
        # Cuerpo principal (cuboide)
        self.body_verts = np.array([
            [-l/2, -w/2, 0], [l/2, -w/2, 0], [l/2, w/2, 0], [-l/2, w/2, 0],
            [-l/2, -w/2, h], [l/2, -w/2, h], [l/2, w/2, h], [-l/2, w/2, h]
        ])
        
        self.body_faces = [
            [0, 1, 2, 3], [4, 5, 6, 7], 
            [0, 1, 5, 4], [1, 2, 6, 5],
            [2, 3, 7, 6], [3, 0, 4, 7]
        ]

        # Ventanas (simplificadas)
        win_h = h * 0.5
        self.win_verts = np.array([
            [-l/4, -w/2+0.1, win_h], [l/4, -w/2+0.1, win_h], [l/4, w/2-0.1, win_h], [-l/4, w/2-0.1, win_h],
            [-l/4, -w/2+0.1, h],   [l/4, -w/2+0.1, h],   [l/4, w/2-0.1, h],   [-l/4, w/2-0.1, h]
        ])
        self.win_faces = [[0, 1, 5, 4], [2, 3, 7, 6]] # Lados

    def get_transformed_faces(self, x, y, z, theta):
        """
        Calcula la nueva posición de todos los polígonos del coche.
        
        Aplica una matriz de rotación Rz(theta) y traslación (x,y,z).
        El cálculo vectorial con NumPy es mucho más rápido que bucles Python.
        """
        R = np.array([
            [np.cos(theta), -np.sin(theta), 0],
            [np.sin(theta), np.cos(theta), 0],
            [0, 0, 1]
        ])
        
        # Transformar cuerpo
        body_rot = np.dot(self.body_verts, R.T) + [x, y, z]
        trans_body = [body_rot[f] for f in self.body_faces]

        # Transformar ventanas
        win_rot = np.dot(self.win_verts, R.T) + [x, y, z]
        trans_win = [win_rot[f] for f in self.win_faces]
        
        return trans_body, trans_win

class SimuladorRefactorizado(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Simulador Mustang 3D - Optimizado")
        self.geometry("1100x700")
        self.configure(bg="#18181b")

        self.model = MustangModel()
        self.state = {"x": 200, "y": 200, "theta": 0}
        
        self._init_ui()
        self._init_3d_objects()
        
    def _init_ui(self):
        main_frame = ttk.Frame(self)
        main_frame.pack(fill="both", expand=True)

        # Plotter Area
        self.fig = Figure(figsize=(8, 6), facecolor=COLORS["bg"])
        self.ax = self.fig.add_subplot(111, projection='3d')
        self.ax.set_facecolor(COLORS["bg"])
        self.ax.w_xaxis.set_pane_color((0.15, 0.15, 0.15, 1.0))
        self.ax.w_yaxis.set_pane_color((0.15, 0.15, 0.15, 1.0))
        self.ax.w_zaxis.set_pane_color((0.15, 0.15, 0.15, 1.0))
        
        self.canvas = FigureCanvasTkAgg(self.fig, master=main_frame)
        self.canvas.get_tk_widget().pack(side="left", fill="both", expand=True)

        # Controls Area
        controls = ttk.Frame(main_frame)
        controls.pack(side="right", fill="y", padx=10, pady=10)
        
        ttk.Label(controls, text="Control Optimizado").pack(pady=10)
        ttk.Button(controls, text="⟳ Reset", command=self.reset).pack(pady=5)
        
        # D-Pad
        dpad = ttk.Frame(controls)
        dpad.pack(pady=20)
        ttk.Button(dpad, text="↑", command=lambda: self.move(10, 0)).grid(row=0, column=1)
        ttk.Button(dpad, text="←", command=lambda: self.move(0, 0.2)).grid(row=1, column=0)
        ttk.Button(dpad, text="→", command=lambda: self.move(0, -0.2)).grid(row=1, column=2)
        ttk.Button(dpad, text="↓", command=lambda: self.move(-10, 0)).grid(row=2, column=1)

        self.lbl_status = ttk.Label(controls, text="Ready")
        self.lbl_status.pack(side="bottom", pady=10)

    def _init_3d_objects(self):
        """Inicializa objetos gráficos UNA VEZ para luego solo actualizarlos."""
        self.ax.set_xlim(0, 600)
        self.ax.set_ylim(0, 600)
        self.ax.set_zlim(0, 100)
        
        # Colección para el cuerpo
        self.poly_body = Poly3DCollection([], facecolors=COLORS["body"], edgecolors="#111", alpha=0.9)
        self.ax.add_collection3d(self.poly_body)
        
        # Colección para ventanas
        self.poly_win = Poly3DCollection([], facecolors=COLORS["glass"], alpha=0.6)
        self.ax.add_collection3d(self.poly_win)
        
        # Trayectoria (linea)
        self.line_path, = self.ax.plot([200], [200], [0], color=COLORS["path"], linewidth=2)
        
        self.update_view()

    def move(self, dist, dtheta):
        s = self.state
        s["theta"] += dtheta
        s["x"] += dist * np.cos(s["theta"])
        s["y"] += dist * np.sin(s["theta"])
        self.update_view()

    def reset(self):
        self.state = {"x": 200, "y": 200, "theta": 0}
        self.line_path.set_data_3d([200], [200], [0])
        self.update_view()

    def update_view(self):
        """Actualiza vértices visuales sin recrear objetos."""
        x, y, t = self.state["x"], self.state["y"], self.state["theta"]
        
        # 1. Calcular nueva geometría
        faces_body, faces_win = self.model.get_transformed_faces(x, y, WHEEL_R, t)
        
        # 2. Actualizar objetos existentes (Optimización clave)
        # En lugar de borrar y crear (lento), modificamos la propiedad `_verts`.
        self.poly_body.set_verts(faces_body)
        self.poly_win.set_verts(faces_win)
        
        # 3. Actualizar path con append eficiente
        xs, ys, zs = self.line_path.get_data_3d() # returns numpy arrays often
        # Matplotlib 3d lines data management is tricky, simplest for sim:
        # Re-set full array (simulación corta) o usar ring buffer if long.
        new_xs = np.append(xs, x)
        new_ys = np.append(ys, y)
        new_zs = np.append(zs, 0)
        self.line_path.set_data_3d(new_xs, new_ys, new_zs)
        
        # 4. Refrescar canvas
        self.canvas.draw()
        self.lbl_status.config(text=f"Pose: {x:.1f}, {y:.1f}")

if __name__ == "__main__":
    app = SimuladorRefactorizado()
    app.mainloop()
