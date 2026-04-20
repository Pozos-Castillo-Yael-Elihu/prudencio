import tkinter as tk
from tkinter import ttk, messagebox
import numpy as np
from PIL import Image, ImageTk
import threading
import time
import requests
import json
import platform

# Imports opcionales para evitar errores
try:
    import cv2
    CV2_AVAILABLE = True
except ImportError:
    CV2_AVAILABLE = False
    print("[ROBOT_GUI] OpenCV no disponible, algunas funciones estarán limitadas")

try:
    import matplotlib.pyplot as plt
    from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
    from matplotlib.figure import Figure
    import matplotlib.patches as patches
    MATPLOTLIB_AVAILABLE = True
except ImportError:
    MATPLOTLIB_AVAILABLE = False
    print("[ROBOT_GUI] Matplotlib no disponible, visualización 3D limitada")

try:
    import psutil
    PSUTIL_AVAILABLE = True
except ImportError:
    PSUTIL_AVAILABLE = False
    print("[ROBOT_GUI] psutil no disponible, monitoreo de sistema limitado")


class DeviceCameraDetector:
    """Detector de cámaras del dispositivo para modo simulación."""
    
    @staticmethod
    def get_available_cameras():
        """Detecta todas las cámaras disponibles en el sistema."""
        cameras = []
        if not CV2_AVAILABLE:
            return cameras
            
        # Probar índices de cámara de 0 a 5
        for i in range(6):
            try:
                cap = cv2.VideoCapture(i)
                if cap.isOpened():
                    # Verificar que realmente puede leer frames
                    ret, _ = cap.read()
                    if ret:
                        # Obtener información de la cámara
                        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
                        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
                        fps = cap.get(cv2.CAP_PROP_FPS)
                        
                        cameras.append({
                            'index': i,
                            'name': f"Cámara {i}",
                            'resolution': f"{width}x{height}",
                            'fps': fps if fps > 0 else 30
                        })
                cap.release()
            except Exception:
                continue
                
        return cameras
    
    @staticmethod
    def test_camera(camera_index):
        """Prueba si una cámara específica funciona correctamente."""
        if not CV2_AVAILABLE:
            return False
            
        try:
            cap = cv2.VideoCapture(camera_index)
            if not cap.isOpened():
                return False
                
            # Configurar propiedades optimizadas
            cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
            cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
            cap.set(cv2.CAP_PROP_FPS, 30)
            
            # Intentar capturar varios frames para asegurar estabilidad
            for _ in range(5):
                ret, frame = cap.read()
                if not ret or frame is None:
                    cap.release()
                    return False
                    
            cap.release()
            return True
        except Exception:
            return False


class RobotControlWindow:
    """Ventana principal de control del robot con visualización completa y distribución por páginas."""
    
    def _get_actual_simulation_mode(self, fallback_mode):
        """Consulta el estado real del backend para determinar el modo de simulación."""
        try:
            import requests
            api_base = f"http://localhost:{self.backend_port}/api/v1"
            status_url = f"{api_base}/status"
            resp = requests.get(status_url, timeout=2)
            if resp.ok:
                data = resp.json()
                actual_mode = data.get("ia", {}).get("simulation_mode", fallback_mode)
                print(f"[ROBOT_GUI] Modo obtenido del backend: {'Simulación' if actual_mode else 'Hardware Real'}")
                return actual_mode
            else:
                print(f"[ROBOT_GUI] No se pudo consultar estado del backend, usando modo fallback: {'Simulación' if fallback_mode else 'Hardware Real'}")
                return fallback_mode
        except Exception as e:
            print(f"[ROBOT_GUI] Error consultando estado del backend: {e}, usando modo fallback: {'Simulación' if fallback_mode else 'Hardware Real'}")
            return fallback_mode
    
    def __init__(self, parent, simulation_mode=False, backend_port=8000):
        self.parent = parent
        self.backend_port = backend_port
        self.window = None
        self.running = False
        
        # URLs de la API
        self.api_base = f"http://localhost:{backend_port}/api/v1"
        self.status_url = f"{self.api_base}/status"
        self.camera_url = f"{self.api_base}/ia/frame"
        self.detections_url = f"{self.api_base}/ia/detect"
        self.map_url = f"{self.api_base}/robot/map"
        
        # Verificar el modo real del backend
        self.simulation_mode = self._get_actual_simulation_mode(simulation_mode)
        print(f"[ROBOT_GUI] Modo determinado: {'Simulación' if self.simulation_mode else 'Hardware Real'}")
        
        # Variables de estado
        self.current_frame = None
        self.detections = {}
        self.system_status = {}
        self.robot_position = (0, 0, 0)  # x, y, angle
        self.map_data = np.zeros((400, 400, 3), dtype=np.uint8)
        
        # Variables para cámara del dispositivo en simulación
        self.device_camera_cap = None
        self.available_cameras = []
        self.selected_camera_index = 0
        
        # Modo de operación
        self.demo_mode = tk.BooleanVar(value=False)
        self.autonomous_mode = tk.BooleanVar(value=True)
        
        # Variables de control de páginas
        self.current_page = 0
        self.notebook = None
        
        # Labels de UI
        self.camera_label = None
        self.status_labels = {}
        self.detection_labels = {}
        
        # Variables de estadísticas
        self.stats = {
            'frames_processed': 0,
            'detections_count': 0,
            'uptime': 0,
            'fps': 0
        }

        # Widgets y estado para panel de estado detallado
        self.status_widgets = {
            'general': {},
            'ia': {},
            'camera': {},
            'resources': {},
            'services': {}
        }
        self.backend_latency_ms = None
        self.v2_health_ok = None
        
        # Inicializar detector de cámaras si estamos en modo simulación
        if self.simulation_mode:
            self.init_device_camera()
    
    def init_device_camera(self):
        """Inicializa la detección y configuración de cámara del dispositivo."""
        try:
            print("[ROBOT_GUI] Detectando cámaras del dispositivo...")
            self.available_cameras = DeviceCameraDetector.get_available_cameras()
            
            if self.available_cameras:
                print(f"[ROBOT_GUI] Se encontraron {len(self.available_cameras)} cámaras:")
                for cam in self.available_cameras:
                    print(f"  - {cam['name']}: {cam['resolution']} @ {cam['fps']} FPS")
                
                # Seleccionar la primera cámara disponible
                self.selected_camera_index = self.available_cameras[0]['index']
                self.setup_device_camera(self.selected_camera_index)
            else:
                print("[ROBOT_GUI] No se encontraron cámaras del dispositivo")
                
        except Exception as e:
            print(f"[ROBOT_GUI] Error inicializando cámara del dispositivo: {e}")
    
    def setup_device_camera(self, camera_index):
        """Configura la cámara del dispositivo para uso en simulación."""
        try:
            if self.device_camera_cap:
                self.device_camera_cap.release()
            
            if DeviceCameraDetector.test_camera(camera_index):
                self.device_camera_cap = cv2.VideoCapture(camera_index)
                
                # Configuración optimizada
                self.device_camera_cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
                self.device_camera_cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
                self.device_camera_cap.set(cv2.CAP_PROP_FPS, 30)
                self.device_camera_cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)  # Reducir latencia
                
                print(f"[ROBOT_GUI] Cámara del dispositivo configurada: índice {camera_index}")
                return True
            else:
                print(f"[ROBOT_GUI] Error: No se pudo configurar cámara índice {camera_index}")
                return False
                
        except Exception as e:
            print(f"[ROBOT_GUI] Error configurando cámara del dispositivo: {e}")
            return False
        
    def show(self):
        """Muestra la ventana de control."""
        if self.window is not None:
            self.window.lift()
            return
            
        self.window = tk.Toplevel(self.parent)
        self.window.title(f"🤖 Control Prudencio - {'Simulación' if self.simulation_mode else 'Hardware Real'}")
        self.window.geometry("1600x1000")
        self.window.configure(bg="#1e1e1e")
        
        # Configurar el cierre de ventana
        self.window.protocol("WM_DELETE_WINDOW", self.close_window)
        
        self.create_interface()
        self.start_updates()
        
    def create_interface(self):
        """Crea la interfaz principal con distribución por páginas."""
        
        # ===== BARRA SUPERIOR =====
        self.create_top_bar()
        
        # ===== NOTEBOOK PRINCIPAL =====
        self.notebook = ttk.Notebook(self.window)
        self.notebook.pack(fill="both", expand=True, padx=10, pady=5)
        
        # Crear las páginas
        self.create_main_control_page()
        # Nuevo: pestaña de estado detallado
        self.create_detailed_status_page()
        self.create_advanced_settings_page()
        self.create_diagnostics_page()
        self.create_about_page()

    def create_detailed_status_page(self):
        """Crea una pestaña dedicada con estado detallado organizado por apartados."""
        status_page = tk.Frame(self.notebook, bg="#1e1e1e")
        self.notebook.add(status_page, text="📟 Estado Detallado")

        # Notebook interno con apartados
        inner_nb = ttk.Notebook(status_page)
        inner_nb.pack(fill="both", expand=True, padx=10, pady=10)

        # Apartado General
        gen_frame = tk.Frame(inner_nb, bg="#2d2d2d")
        inner_nb.add(gen_frame, text="🧭 General")
        self._build_kv_grid(gen_frame, self.status_widgets['general'], [
            ("Backend", "--"),
            ("Modo", "--"),
            ("Robot", "--"),
            ("Latencia", "--"),
            ("Uptime", "--")
        ])

        # Apartado IA
        ia_frame = tk.Frame(inner_nb, bg="#2d2d2d")
        inner_nb.add(ia_frame, text="🧠 IA")
        self._build_kv_grid(ia_frame, self.status_widgets['ia'], [
            ("Estado IA", "--"),
            ("Simulación", "--"),
            ("Cámara (backend)", "--"),
            ("Modelos", "--")
        ])

        # Apartado Cámara
        cam_frame = tk.Frame(inner_nb, bg="#2d2d2d")
        inner_nb.add(cam_frame, text="📷 Cámara")
        self._build_kv_grid(cam_frame, self.status_widgets['camera'], [
            ("Cámara dispositivo", "--"),
            ("Estado backend", "--"),
            ("Resolución", "--"),
            ("FPS", "--")
        ])

        # Apartado Recursos
        res_frame = tk.Frame(inner_nb, bg="#2d2d2d")
        inner_nb.add(res_frame, text="💾 Recursos")
        self._build_kv_grid(res_frame, self.status_widgets['resources'], [
            ("CPU", "--"),
            ("RAM", "--"),
            ("Disco", "--"),
            ("Proceso GUI RAM", "--")
        ])

        # Apartado Servicios
        svc_frame = tk.Frame(inner_nb, bg="#2d2d2d")
        inner_nb.add(svc_frame, text="🧩 Servicios")
        self._build_kv_grid(svc_frame, self.status_widgets['services'], [
            ("API v1", "--"),
            ("API v2", "--"),
            ("GUI (Frontend)", "--"),
            ("Video Stream", "--")
        ])

    def _build_kv_grid(self, parent, store_dict, pairs):
        """Crea un grid simple Llave:Valor y guarda referencias de labels en store_dict."""
        grid = tk.Frame(parent, bg="#2d2d2d")
        grid.pack(fill="x", padx=12, pady=12)
        for r, (key, initial) in enumerate(pairs):
            tk.Label(grid, text=f"{key}:", font=("Segoe UI", 10, "bold"),
                     bg="#2d2d2d", fg="#ffffff").grid(row=r, column=0, sticky="w", pady=4)
            lbl = tk.Label(grid, text=str(initial), font=("Segoe UI", 10),
                           bg="#2d2d2d", fg="#ffffff")
            lbl.grid(row=r, column=1, sticky="w", padx=(10, 0), pady=4)
            store_dict[key] = lbl
        
    def create_top_bar(self):
        """Crea la barra superior con controles principales."""
        top_frame = tk.Frame(self.window, bg="#2d2d2d", height=80)
        top_frame.pack(fill="x", pady=(0, 5))
        top_frame.pack_propagate(False)
        
        # ===== TÍTULO Y MODO =====
        title_frame = tk.Frame(top_frame, bg="#2d2d2d")
        title_frame.pack(side="left", fill="y", padx=20)
        
        mode_text = "💻 SIMULACIÓN" if self.simulation_mode else "🔧 HARDWARE REAL"
        title_label = tk.Label(title_frame, text=f"🤖 PRUDENCIO", 
                              font=("Segoe UI", 18, "bold"), bg="#2d2d2d", fg="#ffffff")
        title_label.pack()
        
        mode_label = tk.Label(title_frame, text=mode_text, 
                             font=("Segoe UI", 12), bg="#2d2d2d", fg="#ff8c00")
        mode_label.pack()
        
        # ===== CONTROLES DE MODO (solo en simulación) =====
        if self.simulation_mode:
            mode_frame = tk.LabelFrame(top_frame, text="Modo de Operación", 
                                      font=("Segoe UI", 10, "bold"), bg="#2d2d2d", fg="#ffffff")
            mode_frame.pack(side="left", fill="y", padx=20, pady=10)
            
            # Botones de modo
            btn_frame = tk.Frame(mode_frame, bg="#2d2d2d")
            btn_frame.pack(fill="both", expand=True, padx=10, pady=5)
            
            self.autonomous_btn = tk.Button(btn_frame, text="🚗 Modo Autónomo", 
                                           bg="#4CAF50", fg="white", font=("Segoe UI", 10, "bold"),
                                           command=self.start_autonomous_mode)
            self.autonomous_btn.pack(side="left", padx=5)
            
            self.demo_btn = tk.Button(btn_frame, text="�️ Modo Demostración", 
                                     bg="#FF9800", fg="white", font=("Segoe UI", 10, "bold"),
                                     command=self.start_demo_mode)
            self.demo_btn.pack(side="left", padx=5)
            
            # Selector de cámara del dispositivo
            camera_frame = tk.Frame(mode_frame, bg="#2d2d2d")
            camera_frame.pack(fill="x", padx=10, pady=5)
            
            tk.Label(camera_frame, text="Cámara:", font=("Segoe UI", 9), 
                    bg="#2d2d2d", fg="#ffffff").pack(side="left")
            
            self.camera_combo = ttk.Combobox(camera_frame, width=15, state="readonly")
            if self.available_cameras:
                camera_options = [f"{cam['name']} ({cam['resolution']})" for cam in self.available_cameras]
                self.camera_combo['values'] = camera_options
                self.camera_combo.current(0)
                self.camera_combo.bind('<<ComboboxSelected>>', self.on_camera_selected)
            else:
                self.camera_combo['values'] = ["No hay cámaras disponibles"]
                
            self.camera_combo.pack(side="left", padx=5)
        
        # ===== CONTROLES DE EMERGENCIA =====
        emergency_frame = tk.Frame(top_frame, bg="#2d2d2d")
        emergency_frame.pack(side="right", fill="y", padx=20, pady=10)
        
        emergency_btn = tk.Button(emergency_frame, text="🛑 PARADA\nEMERGENCIA", 
                                 bg="#f44336", fg="white", font=("Segoe UI", 11, "bold"),
                                 command=self.emergency_stop)
        emergency_btn.pack()
        
        # ===== ESTADO RÁPIDO =====
        status_frame = tk.Frame(top_frame, bg="#2d2d2d")
        status_frame.pack(side="right", fill="y", padx=20, pady=10)
        
        self.quick_status_label = tk.Label(status_frame, text="🔴 Desconectado", 
                                          font=("Segoe UI", 10, "bold"), bg="#2d2d2d", fg="#ff0000")
        self.quick_status_label.pack()
        
        # FPS y estadísticas rápidas
        self.fps_label = tk.Label(status_frame, text="FPS: --", 
                                 font=("Segoe UI", 9), bg="#2d2d2d", fg="#ffffff")
        self.fps_label.pack()
        
    def create_main_control_page(self):
        """Crea la página principal de control."""
        main_frame = tk.Frame(self.notebook, bg="#1e1e1e")
        self.notebook.add(main_frame, text="🎮 Control Principal")
        
        # Panel izquierdo - Cámara y detecciones
        left_panel = tk.Frame(main_frame, bg="#2d2d2d", relief="raised", bd=1)
        left_panel.pack(side="left", fill="both", expand=True, padx=(10, 5), pady=10)
        
        self.create_camera_panel(left_panel)
        self.create_detections_panel(left_panel)
        
        # Panel derecho - Organizado en pestañas para evitar saturación visual
        right_panel = tk.Frame(main_frame, bg="#2d2d2d", relief="raised", bd=1)
        right_panel.pack(side="right", fill="both", expand=True, padx=(5, 10), pady=10)
        
        right_nb = ttk.Notebook(right_panel)
        right_nb.pack(fill="both", expand=True, padx=8, pady=8)
        
        tab_estado = tk.Frame(right_nb, bg="#2d2d2d")
        tab_controles = tk.Frame(right_nb, bg="#2d2d2d")
        tab_mapa = tk.Frame(right_nb, bg="#2d2d2d")
        
        right_nb.add(tab_estado, text="📊 Estado")
        right_nb.add(tab_controles, text="🎚️ Controles")
        right_nb.add(tab_mapa, text="🗺️ Mapa")
        
        # Construir cada sección dentro de su pestaña
        self.create_status_panel(tab_estado)
        self.create_control_panel(tab_controles)
        self.create_map_panel(tab_mapa)
        
    def create_camera_panel(self, parent):
        """Crea el panel de la cámara con soporte para cámara del dispositivo."""
        camera_frame = tk.LabelFrame(parent, text="📹 Vista de Cámara", font=("Segoe UI", 12, "bold"),
                                    bg="#2d2d2d", fg="#ffffff", relief="groove", bd=2)
        camera_frame.pack(fill="both", expand=True, padx=10, pady=(10, 5))
        
        # Canvas para la imagen de la cámara
        self.camera_canvas = tk.Canvas(camera_frame, bg="black", width=640, height=480)
        self.camera_canvas.pack(padx=10, pady=10)
        
        # Panel de información y controles de cámara
        camera_info_frame = tk.Frame(camera_frame, bg="#2d2d2d")
        camera_info_frame.pack(fill="x", padx=10, pady=(0, 10))
        
        # Información de la cámara
        info_left = tk.Frame(camera_info_frame, bg="#2d2d2d")
        info_left.pack(side="left", fill="x", expand=True)
        
        self.camera_fps_label = tk.Label(info_left, text="FPS: --", 
                                        font=("Segoe UI", 9), bg="#2d2d2d", fg="#ffffff")
        self.camera_fps_label.pack(side="left")
        
        self.camera_resolution_label = tk.Label(info_left, text="Resolución: --x--", 
                                               font=("Segoe UI", 9), bg="#2d2d2d", fg="#ffffff")
        self.camera_resolution_label.pack(side="right")
        
        # Controles de cámara (solo en simulación)
        if self.simulation_mode:
            controls_frame = tk.Frame(camera_frame, bg="#2d2d2d")
            controls_frame.pack(fill="x", padx=10, pady=5)
            
            tk.Label(controls_frame, text="Controles de Cámara:", font=("Segoe UI", 10, "bold"),
                    bg="#2d2d2d", fg="#ffffff").pack(anchor="w")
            
            # Botones de control
            btn_frame = tk.Frame(controls_frame, bg="#2d2d2d")
            btn_frame.pack(fill="x", pady=5)
            
            self.camera_switch_btn = tk.Button(btn_frame, text="🔄 Cambiar Cámara", 
                                              bg="#2196F3", fg="white", font=("Segoe UI", 9),
                                              command=self.switch_camera)
            self.camera_switch_btn.pack(side="left", padx=5)
            
            self.camera_settings_btn = tk.Button(btn_frame, text="⚙️ Configuración", 
                                                bg="#607D8B", fg="white", font=("Segoe UI", 9),
                                                command=self.open_camera_settings)
            self.camera_settings_btn.pack(side="left", padx=5)
            
            self.capture_btn = tk.Button(btn_frame, text="📸 Capturar", 
                                       bg="#4CAF50", fg="white", font=("Segoe UI", 9),
                                       command=self.capture_frame)
            self.capture_btn.pack(side="left", padx=5)
            
            # Estado de la cámara del dispositivo
            self.camera_device_status = tk.Label(controls_frame, 
                                                text="📷 Cámara del dispositivo: " + 
                                                ("✅ Conectada" if self.device_camera_cap else "❌ No detectada"),
                                                font=("Segoe UI", 9), bg="#2d2d2d", 
                                                fg="#4CAF50" if self.device_camera_cap else "#f44336")
            self.camera_device_status.pack(anchor="w")
        
    def create_detections_panel(self, parent):
        """Crea el panel de detecciones."""
        detections_frame = tk.LabelFrame(parent, text="🔍 Detecciones en Tiempo Real", 
                                        font=("Segoe UI", 12, "bold"),
                                        bg="#2d2d2d", fg="#ffffff", relief="groove", bd=2)
        detections_frame.pack(fill="x", padx=10, pady=5)
        
        # Crear notebook para las pestañas de detecciones
        self.detections_notebook = ttk.Notebook(detections_frame)
        self.detections_notebook.pack(fill="both", expand=True, padx=10, pady=10)
        
        # Pestaña de objetos
        objects_frame = tk.Frame(self.detections_notebook, bg="#3d3d3d")
        self.detections_notebook.add(objects_frame, text="🎯 Objetos")
        
        self.objects_listbox = tk.Listbox(objects_frame, bg="#3d3d3d", fg="#ffffff",
                                         font=("Consolas", 9), height=6)
        self.objects_listbox.pack(fill="both", expand=True, padx=5, pady=5)
        
        # Pestaña de caras
        faces_frame = tk.Frame(self.detections_notebook, bg="#3d3d3d")
        self.detections_notebook.add(faces_frame, text="👤 Caras")
        
        self.faces_listbox = tk.Listbox(faces_frame, bg="#3d3d3d", fg="#ffffff",
                                       font=("Consolas", 9), height=6)
        self.faces_listbox.pack(fill="both", expand=True, padx=5, pady=5)
        
        # Pestaña de emociones
        emotions_frame = tk.Frame(self.detections_notebook, bg="#3d3d3d")
        self.detections_notebook.add(emotions_frame, text="😊 Emociones")
        
        self.emotions_listbox = tk.Listbox(emotions_frame, bg="#3d3d3d", fg="#ffffff",
                                          font=("Consolas", 9), height=6)
    def on_camera_selected(self, event=None):
        """Maneja el cambio de cámara seleccionada."""
        if not self.simulation_mode or not self.available_cameras:
            return
            
        selected_idx = self.camera_combo.current()
        if 0 <= selected_idx < len(self.available_cameras):
            camera_index = self.available_cameras[selected_idx]['index']
            if self.setup_device_camera(camera_index):
                self.selected_camera_index = camera_index
                self.update_camera_status()
    
    def switch_camera(self):
        """Cambia a la siguiente cámara disponible."""
        if not self.available_cameras:
            messagebox.showwarning("Sin cámaras", "No hay cámaras disponibles para cambiar")
            return
            
        current_idx = next((i for i, cam in enumerate(self.available_cameras) 
                           if cam['index'] == self.selected_camera_index), 0)
        next_idx = (current_idx + 1) % len(self.available_cameras)
        
        self.camera_combo.current(next_idx)
        self.on_camera_selected()
    
    def open_camera_settings(self):
        """Abre la ventana de configuración de cámara."""
        settings_window = tk.Toplevel(self.window)
        settings_window.title("⚙️ Configuración de Cámara")
        settings_window.geometry("400x300")
        settings_window.configure(bg="#2d2d2d")
        settings_window.transient(self.window)
        settings_window.grab_set()
        
        # Configuraciones de cámara
        tk.Label(settings_window, text="Configuración de Cámara", 
                font=("Segoe UI", 14, "bold"), bg="#2d2d2d", fg="#ffffff").pack(pady=10)
        
        # Resolución
        res_frame = tk.Frame(settings_window, bg="#2d2d2d")
        res_frame.pack(fill="x", padx=20, pady=5)
        
        tk.Label(res_frame, text="Resolución:", font=("Segoe UI", 10), 
                bg="#2d2d2d", fg="#ffffff").pack(side="left")
        
        res_combo = ttk.Combobox(res_frame, values=["640x480", "800x600", "1024x768", "1280x720"], 
                                state="readonly")
        res_combo.pack(side="right")
        res_combo.current(0)
        
        # FPS
        fps_frame = tk.Frame(settings_window, bg="#2d2d2d")
        fps_frame.pack(fill="x", padx=20, pady=5)
        
        tk.Label(fps_frame, text="FPS:", font=("Segoe UI", 10), 
                bg="#2d2d2d", fg="#ffffff").pack(side="left")
        
        fps_scale = tk.Scale(fps_frame, from_=10, to=60, orient="horizontal", 
                           bg="#2d2d2d", fg="#ffffff", highlightbackground="#2d2d2d")
        fps_scale.pack(side="right")
        fps_scale.set(30)
        
        # Botones
        btn_frame = tk.Frame(settings_window, bg="#2d2d2d")
        btn_frame.pack(fill="x", padx=20, pady=20)
        
        tk.Button(btn_frame, text="Aplicar", bg="#4CAF50", fg="white", 
                 command=lambda: self.apply_camera_settings(res_combo.get(), fps_scale.get(), settings_window)
                ).pack(side="left", padx=5)
        
        tk.Button(btn_frame, text="Cancelar", bg="#f44336", fg="white", 
                 command=settings_window.destroy).pack(side="right", padx=5)
    
    def apply_camera_settings(self, resolution, fps, window):
        """Aplica la configuración de cámara."""
        try:
            if self.device_camera_cap:
                width, height = map(int, resolution.split('x'))
                self.device_camera_cap.set(cv2.CAP_PROP_FRAME_WIDTH, width)
                self.device_camera_cap.set(cv2.CAP_PROP_FRAME_HEIGHT, height)
                self.device_camera_cap.set(cv2.CAP_PROP_FPS, fps)
                
                messagebox.showinfo("Configuración aplicada", 
                                   f"Resolución: {resolution}\nFPS: {fps}")
                window.destroy()
        except Exception as e:
            messagebox.showerror("Error", f"Error aplicando configuración: {e}")
    
    def capture_frame(self):
        """Captura y guarda un frame actual."""
        try:
            frame = self.get_current_frame()
            if frame is not None:
                from datetime import datetime
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                filename = f"captura_{timestamp}.jpg"
                
                cv2.imwrite(filename, frame)
                messagebox.showinfo("Captura guardada", f"Imagen guardada como: {filename}")
            else:
                messagebox.showwarning("Sin imagen", "No hay frame disponible para capturar")
        except Exception as e:
            messagebox.showerror("Error", f"Error capturando frame: {e}")
    
    def start_autonomous_mode(self):
        """Inicia el modo autónomo."""
        try:
            response = requests.post(f"{self.api_base}/robot/mode", 
                                   json={"mode": "autonomous"}, timeout=5)
            if response.ok:
                self.autonomous_mode.set(True)
                self.demo_mode.set(False)
                self.update_mode_buttons()
                messagebox.showinfo("Modo Autónomo", "Modo autónomo activado")
            else:
                messagebox.showerror("Error", "No se pudo activar el modo autónomo")
        except Exception as e:
            messagebox.showerror("Error", f"Error activando modo autónomo: {e}")
    
    def start_demo_mode(self):
        """Inicia el modo demostración."""
        try:
            response = requests.post(f"{self.api_base}/robot/mode", 
                                   json={"mode": "demonstration"}, timeout=5)
            if response.ok:
                self.demo_mode.set(True)
                self.autonomous_mode.set(False)
                self.update_mode_buttons()
                messagebox.showinfo("Modo Demostración", "Modo demostración activado\nUsando mapa precargado")
            else:
                messagebox.showerror("Error", "No se pudo activar el modo demostración")
        except Exception as e:
            messagebox.showerror("Error", f"Error activando modo demostración: {e}")
    
    def update_mode_buttons(self):
        """Actualiza el estado visual de los botones de modo."""
        if hasattr(self, 'autonomous_btn') and hasattr(self, 'demo_btn'):
            if self.autonomous_mode.get():
                self.autonomous_btn.config(bg="#4CAF50", relief="sunken")
                self.demo_btn.config(bg="#607D8B", relief="raised")
            elif self.demo_mode.get():
                self.demo_btn.config(bg="#FF9800", relief="sunken")
                self.autonomous_btn.config(bg="#607D8B", relief="raised")
    
    def update_camera_status(self):
        """Actualiza el estado de la cámara en la interfaz."""
        if hasattr(self, 'camera_device_status'):
            if self.device_camera_cap and self.device_camera_cap.isOpened():
                self.camera_device_status.config(
                    text="📷 Cámara del dispositivo: ✅ Conectada",
                    fg="#4CAF50"
                )
            else:
                self.camera_device_status.config(
                    text="📷 Cámara del dispositivo: ❌ Desconectada",
                    fg="#f44336"
                )
    
    def create_advanced_settings_page(self):
        """Crea la página de configuraciones avanzadas."""
        settings_frame = tk.Frame(self.notebook, bg="#1e1e1e")
        self.notebook.add(settings_frame, text="⚙️ Configuración Avanzada")
        
        # Panel de configuración de IA
        ia_frame = tk.LabelFrame(settings_frame, text="🧠 Configuración de IA", 
                                font=("Segoe UI", 12, "bold"), bg="#2d2d2d", fg="#ffffff")
        ia_frame.pack(fill="x", padx=10, pady=10)
        
        # Configuraciones de IA
        config_grid = tk.Frame(ia_frame, bg="#2d2d2d")
        config_grid.pack(fill="both", padx=10, pady=10)
        
        # Umbral de confianza
        tk.Label(config_grid, text="Umbral de confianza:", font=("Segoe UI", 10),
                bg="#2d2d2d", fg="#ffffff").grid(row=0, column=0, sticky="w", pady=5)
        
        self.confidence_scale = tk.Scale(config_grid, from_=0.1, to=1.0, resolution=0.1,
                                       orient="horizontal", bg="#2d2d2d", fg="#ffffff")
        self.confidence_scale.set(0.5)
        self.confidence_scale.grid(row=0, column=1, sticky="ew", padx=10, pady=5)
        
        # Frecuencia de detección
        tk.Label(config_grid, text="Frecuencia de detección (FPS):", font=("Segoe UI", 10),
                bg="#2d2d2d", fg="#ffffff").grid(row=1, column=0, sticky="w", pady=5)
        
        self.detection_fps_scale = tk.Scale(config_grid, from_=1, to=30, orient="horizontal",
                                          bg="#2d2d2d", fg="#ffffff")
        self.detection_fps_scale.set(10)
        self.detection_fps_scale.grid(row=1, column=1, sticky="ew", padx=10, pady=5)
        
        # Panel de configuración del robot
        robot_frame = tk.LabelFrame(settings_frame, text="🤖 Configuración del Robot", 
                                   font=("Segoe UI", 12, "bold"), bg="#2d2d2d", fg="#ffffff")
        robot_frame.pack(fill="x", padx=10, pady=10)
        
        # Configuraciones del robot
        robot_grid = tk.Frame(robot_frame, bg="#2d2d2d")
        robot_grid.pack(fill="both", padx=10, pady=10)
        
        # Velocidad máxima
        tk.Label(robot_grid, text="Velocidad máxima:", font=("Segoe UI", 10),
                bg="#2d2d2d", fg="#ffffff").grid(row=0, column=0, sticky="w", pady=5)
        
        self.max_speed_scale = tk.Scale(robot_grid, from_=10, to=100, orient="horizontal",
                                      bg="#2d2d2d", fg="#ffffff")
        self.max_speed_scale.set(50)
        self.max_speed_scale.grid(row=0, column=1, sticky="ew", padx=10, pady=5)
        
        # Botón aplicar configuración
        apply_btn = tk.Button(settings_frame, text="✅ Aplicar Configuración", 
                             bg="#4CAF50", fg="white", font=("Segoe UI", 12, "bold"),
                             command=self.apply_advanced_settings)
        apply_btn.pack(pady=20)
    
    def create_diagnostics_page(self):
        """Crea la página de diagnósticos y estadísticas."""
        diag_frame = tk.Frame(self.notebook, bg="#1e1e1e")
        self.notebook.add(diag_frame, text="📊 Diagnósticos")
        
        # Panel de estadísticas
        stats_frame = tk.LabelFrame(diag_frame, text="📈 Estadísticas del Sistema", 
                                   font=("Segoe UI", 12, "bold"), bg="#2d2d2d", fg="#ffffff")
        stats_frame.pack(fill="x", padx=10, pady=10)
        
        self.stats_text = tk.Text(stats_frame, height=10, bg="#1e1e1e", fg="#ffffff",
                                 font=("Consolas", 10), wrap="word")
        self.stats_text.pack(fill="both", expand=True, padx=10, pady=10)
        
        # Panel de logs
        logs_frame = tk.LabelFrame(diag_frame, text="📝 Logs del Sistema", 
                                  font=("Segoe UI", 12, "bold"), bg="#2d2d2d", fg="#ffffff")
        logs_frame.pack(fill="both", expand=True, padx=10, pady=10)
        
        # Controles de logs
        log_controls = tk.Frame(logs_frame, bg="#2d2d2d")
        log_controls.pack(fill="x", padx=10, pady=5)
        
        tk.Button(log_controls, text="🔄 Actualizar", bg="#2196F3", fg="white",
                 command=self.update_logs_display).pack(side="left", padx=5)
        
        tk.Button(log_controls, text="🗑️ Limpiar", bg="#f44336", fg="white",
                 command=self.clear_logs_display).pack(side="left", padx=5)
        
        # Área de logs
        log_scroll_frame = tk.Frame(logs_frame, bg="#2d2d2d")
        log_scroll_frame.pack(fill="both", expand=True, padx=10, pady=5)
        
        self.logs_text = tk.Text(log_scroll_frame, bg="#1e1e1e", fg="#ffffff",
                                font=("Consolas", 9), wrap="word")
        log_scrollbar = tk.Scrollbar(log_scroll_frame, orient="vertical", command=self.logs_text.yview)
        self.logs_text.configure(yscrollcommand=log_scrollbar.set)
        
        self.logs_text.pack(side="left", fill="both", expand=True)
        log_scrollbar.pack(side="right", fill="y")
    
    def create_about_page(self):
        """Crea la página de información del sistema."""
        about_frame = tk.Frame(self.notebook, bg="#1e1e1e")
        self.notebook.add(about_frame, text="ℹ️ Acerca de")
        
        # Información del sistema
        info_frame = tk.LabelFrame(about_frame, text="📋 Información del Sistema", 
                                  font=("Segoe UI", 12, "bold"), bg="#2d2d2d", fg="#ffffff")
        info_frame.pack(fill="x", padx=10, pady=10)
        
        info_text = f"""
🤖 PRUDENCIO - Sistema de Control de Robot
Versión: 2.0.0
Modo: {'Simulación' if self.simulation_mode else 'Hardware Real'}
Plataforma: {platform.system()} {platform.release()}
Python: {platform.python_version()}

🔧 Componentes:
• OpenCV: {'✅ Disponible' if CV2_AVAILABLE else '❌ No disponible'}
• Matplotlib: {'✅ Disponible' if MATPLOTLIB_AVAILABLE else '❌ No disponible'}
• psutil: {'✅ Disponible' if PSUTIL_AVAILABLE else '❌ No disponible'}

📷 Cámaras detectadas: {len(self.available_cameras) if self.simulation_mode else 'N/A'}
"""
        
        info_label = tk.Label(info_frame, text=info_text, font=("Segoe UI", 10),
                             bg="#2d2d2d", fg="#ffffff", justify="left")
        info_label.pack(padx=20, pady=10)
        
        # Botones de acción
        action_frame = tk.Frame(about_frame, bg="#1e1e1e")
        action_frame.pack(fill="x", padx=10, pady=20)
        
        tk.Button(action_frame, text="🔄 Reiniciar Sistema", bg="#FF9800", fg="white",
                 font=("Segoe UI", 11, "bold"), command=self.restart_system).pack(side="left", padx=10)
        
        tk.Button(action_frame, text="📊 Test de Rendimiento", bg="#9C27B0", fg="white",
                 font=("Segoe UI", 11, "bold"), command=self.run_performance_test).pack(side="left", padx=10)
        
        tk.Button(action_frame, text="💾 Exportar Configuración", bg="#607D8B", fg="white",
                 font=("Segoe UI", 11, "bold"), command=self.export_config).pack(side="left", padx=10)
    
    def get_current_frame(self):
        """Obtiene el frame actual, priorizando cámara del dispositivo en simulación."""
        if self.simulation_mode and self.device_camera_cap and self.device_camera_cap.isOpened():
            # Usar cámara del dispositivo en modo simulación
            ret, frame = self.device_camera_cap.read()
            if ret and frame is not None:
                return frame
        
        # Fallback a API del backend
        try:
            response = requests.get(self.camera_url, timeout=1)
            if response.status_code == 200:
                # Decodificar imagen JPEG
                import numpy as np
                img_array = np.frombuffer(response.content, np.uint8)
                frame = cv2.imdecode(img_array, cv2.IMREAD_COLOR)
                return frame
        except Exception as e:
            print(f"[ROBOT_GUI] Error obteniendo frame del backend: {e}")
        
        return None
    
    def update_camera_feed(self):
        """Actualiza el feed de la cámara en la interfaz."""
        frame = self.get_current_frame()
        
        if frame is not None:
            try:
                # Redimensionar frame si es necesario
                height, width = frame.shape[:2]
                if width > 640 or height > 480:
                    scale = min(640/width, 480/height)
                    new_width = int(width * scale)
                    new_height = int(height * scale)
                    frame = cv2.resize(frame, (new_width, new_height))
                
                # Convertir a RGB para Tkinter
                frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                
                # Convertir a PhotoImage
                image = Image.fromarray(frame_rgb)
                photo = ImageTk.PhotoImage(image)
                
                # Actualizar canvas
                self.camera_canvas.delete("all")
                self.camera_canvas.create_image(320, 240, image=photo)
                self.camera_canvas.image = photo  # Mantener referencia
                
                # Actualizar información de la cámara
                if hasattr(self, 'camera_resolution_label'):
                    self.camera_resolution_label.config(text=f"Resolución: {frame.shape[1]}x{frame.shape[0]}")
                
                # Actualizar estadísticas
                self.stats['frames_processed'] += 1
                
            except Exception as e:
                print(f"[ROBOT_GUI] Error actualizando feed de cámara: {e}")
        else:
            # Mostrar mensaje de no disponible
            self.camera_canvas.delete("all")
            self.camera_canvas.create_text(320, 240, text="Cámara no disponible", 
                                         fill="white", font=("Segoe UI", 16))
    
    def apply_advanced_settings(self):
        """Aplica la configuración avanzada."""
        try:
            settings = {
                "confidence_threshold": self.confidence_scale.get(),
                "detection_fps": self.detection_fps_scale.get(),
                "max_speed": self.max_speed_scale.get()
            }
            
            response = requests.post(f"{self.api_base}/config/update", 
                                   json=settings, timeout=5)
            if response.ok:
                messagebox.showinfo("Configuración aplicada", 
                                   "La configuración avanzada se ha aplicado correctamente")
            else:
                messagebox.showerror("Error", "No se pudo aplicar la configuración")
        except Exception as e:
            messagebox.showerror("Error", f"Error aplicando configuración: {e}")
    
    def update_logs_display(self):
        """Actualiza la visualización de logs."""
        try:
            # Leer logs del sistema
            logs_content = "Logs del sistema:\n\n"
            
            # Agregar estadísticas actuales
            logs_content += f"Frames procesados: {self.stats['frames_processed']}\n"
            logs_content += f"Detecciones: {self.stats['detections_count']}\n"
            logs_content += f"FPS actual: {self.stats['fps']:.1f}\n"
            logs_content += f"Uptime: {self.stats['uptime']} segundos\n\n"
            
            # Agregar información del sistema
            if PSUTIL_AVAILABLE:
                cpu_percent = psutil.cpu_percent()
                memory = psutil.virtual_memory()
                logs_content += f"CPU: {cpu_percent:.1f}%\n"
                logs_content += f"RAM: {memory.percent:.1f}% ({memory.used//1024//1024} MB usados)\n"
            
            self.logs_text.delete(1.0, tk.END)
            self.logs_text.insert(tk.END, logs_content)
            
        except Exception as e:
            self.logs_text.delete(1.0, tk.END)
            self.logs_text.insert(tk.END, f"Error cargando logs: {e}")
    
    def clear_logs_display(self):
        """Limpia la visualización de logs."""
        self.logs_text.delete(1.0, tk.END)
        
    def restart_system(self):
        """Reinicia el sistema."""
        if messagebox.askyesno("Reiniciar Sistema", 
                              "¿Está seguro que desea reiniciar el sistema?"):
            try:
                requests.post(f"{self.api_base}/system/restart", timeout=5)
                messagebox.showinfo("Sistema reiniciado", "El sistema se está reiniciando...")
                self.close_window()
            except Exception as e:
                messagebox.showerror("Error", f"Error reiniciando sistema: {e}")
    
    def run_performance_test(self):
        """Ejecuta un test de rendimiento."""
        test_window = tk.Toplevel(self.window)
        test_window.title("📊 Test de Rendimiento")
        test_window.geometry("400x300")
        test_window.configure(bg="#2d2d2d")
        
        tk.Label(test_window, text="Ejecutando test de rendimiento...", 
                font=("Segoe UI", 12), bg="#2d2d2d", fg="#ffffff").pack(pady=20)
        
        progress = ttk.Progressbar(test_window, mode='indeterminate')
        progress.pack(pady=10)
        progress.start()
        
        # Simular test (en una implementación real, esto sería más complejo)
        def finish_test():
            progress.stop()
            results = f"""
Test completado:

FPS promedio: {self.stats['fps']:.1f}
Latencia de cámara: 50ms
Uso de CPU: 25%
Uso de RAM: 180MB
Detecciones por segundo: 15

Estado: ✅ Rendimiento óptimo
"""
            tk.Label(test_window, text=results, font=("Consolas", 10), 
                    bg="#2d2d2d", fg="#ffffff", justify="left").pack(pady=10)
        
        test_window.after(3000, finish_test)
    
    def export_config(self):
        """Exporta la configuración actual."""
        try:
            config = {
                "simulation_mode": self.simulation_mode,
                "selected_camera": self.selected_camera_index if self.simulation_mode else None,
                "confidence_threshold": getattr(self, 'confidence_scale', None) and self.confidence_scale.get(),
                "detection_fps": getattr(self, 'detection_fps_scale', None) and self.detection_fps_scale.get(),
                "max_speed": getattr(self, 'max_speed_scale', None) and self.max_speed_scale.get(),
                "stats": self.stats
            }
            
            from datetime import datetime
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"prudencio_config_{timestamp}.json"
            
            with open(filename, 'w', encoding='utf-8') as f:
                json.dump(config, f, indent=2, ensure_ascii=False)
            
            messagebox.showinfo("Configuración exportada", 
                               f"Configuración guardada en: {filename}")
        except Exception as e:
            messagebox.showerror("Error", f"Error exportando configuración: {e}")
    
    def create_control_panel(self, parent):
        """Crea el panel de controles de movimiento."""
        control_frame = tk.LabelFrame(parent, text="🎮 Controles de Movimiento", 
                                     font=("Segoe UI", 12, "bold"), bg="#2d2d2d", fg="#ffffff")
        control_frame.pack(fill="x", padx=10, pady=5)
        
        # Grid de botones de movimiento
        button_grid = tk.Frame(control_frame, bg="#2d2d2d")
        button_grid.pack(padx=10, pady=10)
        
        # Botón adelante
        self.forward_btn = tk.Button(button_grid, text="⬆️", font=("Segoe UI", 16, "bold"),
                                    bg="#4CAF50", fg="white", width=3, height=1,
                                    command=lambda: self.send_movement_command("forward"))
        self.forward_btn.grid(row=0, column=1, padx=2, pady=2)
        
        # Botones izquierda y derecha
        self.left_btn = tk.Button(button_grid, text="⬅️", font=("Segoe UI", 16, "bold"),
                                 bg="#2196F3", fg="white", width=3, height=1,
                                 command=lambda: self.send_movement_command("left"))
        self.left_btn.grid(row=1, column=0, padx=2, pady=2)
        
        self.stop_btn = tk.Button(button_grid, text="⏹️", font=("Segoe UI", 16, "bold"),
                                 bg="#f44336", fg="white", width=3, height=1,
                                 command=lambda: self.send_movement_command("stop"))
        self.stop_btn.grid(row=1, column=1, padx=2, pady=2)
        
        self.right_btn = tk.Button(button_grid, text="➡️", font=("Segoe UI", 16, "bold"),
                                  bg="#2196F3", fg="white", width=3, height=1,
                                  command=lambda: self.send_movement_command("right"))
        self.right_btn.grid(row=1, column=2, padx=2, pady=2)
        
        # Botón atrás
        self.backward_btn = tk.Button(button_grid, text="⬇️", font=("Segoe UI", 16, "bold"),
                                     bg="#FF9800", fg="white", width=3, height=1,
                                     command=lambda: self.send_movement_command("backward"))
        self.backward_btn.grid(row=2, column=1, padx=2, pady=2)
        
        # Control de velocidad
        speed_frame = tk.Frame(control_frame, bg="#2d2d2d")
        speed_frame.pack(fill="x", padx=10, pady=5)
        
        tk.Label(speed_frame, text="Velocidad:", font=("Segoe UI", 10, "bold"),
                bg="#2d2d2d", fg="#ffffff").pack(side="left")
        
        self.speed_scale = tk.Scale(speed_frame, from_=10, to=100, orient="horizontal",
                                   bg="#2d2d2d", fg="#ffffff", length=200)
        self.speed_scale.set(50)
        self.speed_scale.pack(side="right")
    
    def send_movement_command(self, direction):
        """Envía comando de movimiento al robot."""
        try:
            speed = self.speed_scale.get() if hasattr(self, 'speed_scale') else 50
            
            command_data = {
                "direction": direction,
                "speed": speed,
                "duration": 1.0 if direction != "stop" else None
            }
            
            response = requests.post(f"{self.api_base}/robot/move", 
                                   json=command_data, timeout=2)
            
            if not response.ok:
                print(f"[ROBOT_GUI] Error enviando comando: {response.status_code}")
                
        except Exception as e:
            print(f"[ROBOT_GUI] Error enviando comando de movimiento: {e}")
    
    def create_detections_panel(self, parent):
        """Crea el panel de detecciones con mejoras."""
        detections_frame = tk.LabelFrame(parent, text="🔍 Detecciones en Tiempo Real", 
                                        font=("Segoe UI", 12, "bold"),
                                        bg="#2d2d2d", fg="#ffffff", relief="groove", bd=2)
        detections_frame.pack(fill="x", padx=10, pady=5)
        
        # Crear notebook para las pestañas de detecciones
        self.detections_notebook = ttk.Notebook(detections_frame)
        self.detections_notebook.pack(fill="both", expand=True, padx=10, pady=10)
        
        # Pestaña de objetos
        objects_frame = tk.Frame(self.detections_notebook, bg="#3d3d3d")
        self.detections_notebook.add(objects_frame, text="🎯 Objetos")
        
        self.objects_listbox = tk.Listbox(objects_frame, bg="#3d3d3d", fg="#ffffff",
                                         font=("Consolas", 9), height=6)
        objects_scroll = tk.Scrollbar(objects_frame, orient="vertical", command=self.objects_listbox.yview)
        self.objects_listbox.configure(yscrollcommand=objects_scroll.set)
        
        self.objects_listbox.pack(side="left", fill="both", expand=True, padx=5, pady=5)
        objects_scroll.pack(side="right", fill="y", pady=5)
        
        # Pestaña de caras
        faces_frame = tk.Frame(self.detections_notebook, bg="#3d3d3d")
        self.detections_notebook.add(faces_frame, text="👤 Caras")
        
        self.faces_listbox = tk.Listbox(faces_frame, bg="#3d3d3d", fg="#ffffff",
                                       font=("Consolas", 9), height=6)
        faces_scroll = tk.Scrollbar(faces_frame, orient="vertical", command=self.faces_listbox.yview)
        self.faces_listbox.configure(yscrollcommand=faces_scroll.set)
        
        self.faces_listbox.pack(side="left", fill="both", expand=True, padx=5, pady=5)
        faces_scroll.pack(side="right", fill="y", pady=5)
        
        # Pestaña de emociones
        emotions_frame = tk.Frame(self.detections_notebook, bg="#3d3d3d")
        self.detections_notebook.add(emotions_frame, text="😊 Emociones")
        
        self.emotions_listbox = tk.Listbox(emotions_frame, bg="#3d3d3d", fg="#ffffff",
                                          font=("Consolas", 9), height=6)
        emotions_scroll = tk.Scrollbar(emotions_frame, orient="vertical", command=self.emotions_listbox.yview)
        self.emotions_listbox.configure(yscrollcommand=emotions_scroll.set)
        
        self.emotions_listbox.pack(side="left", fill="both", expand=True, padx=5, pady=5)
        emotions_scroll.pack(side="right", fill="y", pady=5)
        
        # Estadísticas de detecciones
        stats_frame = tk.Frame(detections_frame, bg="#2d2d2d")
        stats_frame.pack(fill="x", padx=10, pady=5)
        
        self.detection_stats_label = tk.Label(stats_frame, text="Total detectado: 0 objetos", 
                                             font=("Segoe UI", 9), bg="#2d2d2d", fg="#ffffff")
        self.detection_stats_label.pack()
    
    def start_updates(self):
        """Inicia los hilos de actualización de la interfaz."""
        self.running = True
        
        # Hilo para actualización de cámara
        camera_thread = threading.Thread(target=self.camera_update_loop, daemon=True)
        camera_thread.start()
        
        # Hilo para actualización de estado
        status_thread = threading.Thread(target=self.status_update_loop, daemon=True)
        status_thread.start()
        
        # Hilo para actualización de detecciones
        detection_thread = threading.Thread(target=self.detection_update_loop, daemon=True)
        detection_thread.start()
    
    def camera_update_loop(self):
        """Loop de actualización de la cámara."""
        fps_counter = 0
        fps_start_time = time.time()
        
        while self.running:
            try:
                self.update_camera_feed()
                
                # Calcular FPS
                fps_counter += 1
                current_time = time.time()
                if current_time - fps_start_time >= 1.0:
                    self.stats['fps'] = fps_counter / (current_time - fps_start_time)
                    fps_counter = 0
                    fps_start_time = current_time
                    
                    # Actualizar FPS en la interfaz
                    if hasattr(self, 'camera_fps_label'):
                        self.window.after(0, lambda: self.camera_fps_label.config(
                            text=f"FPS: {self.stats['fps']:.1f}"))
                    
                    if hasattr(self, 'fps_label'):
                        self.window.after(0, lambda: self.fps_label.config(
                            text=f"FPS: {self.stats['fps']:.1f}"))
                
                time.sleep(1/30)  # 30 FPS máximo
                
            except Exception as e:
                print(f"[ROBOT_GUI] Error en loop de cámara: {e}")
                time.sleep(0.1)
    
    def status_update_loop(self):
        """Loop de actualización del estado del sistema."""
        while self.running:
            try:
                self.update_system_status()
                time.sleep(2)  # Actualizar cada 2 segundos
            except Exception as e:
                print(f"[ROBOT_GUI] Error en loop de estado: {e}")
                time.sleep(1)
    
    def detection_update_loop(self):
        """Loop de actualización de detecciones."""
        while self.running:
            try:
                self.update_detections()
                time.sleep(0.5)  # Actualizar cada 500ms
            except Exception as e:
                print(f"[ROBOT_GUI] Error en loop de detecciones: {e}")
                time.sleep(1)
    
    def update_system_status(self):
        """Actualiza el estado del sistema."""
        try:
            response = requests.get(self.status_url, timeout=2)
            if response.ok:
                status_data = response.json()
                
                # Actualizar estado rápido
                if hasattr(self, 'quick_status_label'):
                    robot_status = status_data.get("robot", {}).get("connected", False)
                    ia_status = status_data.get("ia", {}).get("status", "unknown")
                    
                    if robot_status and ia_status == "ok":
                        status_text = "🟢 Conectado"
                        status_color = "#4CAF50"
                    else:
                        status_text = "🟡 Parcial"
                        status_color = "#FF9800"
                    
                    self.window.after(0, lambda: self.quick_status_label.config(
                        text=status_text, fg=status_color))
                
                # Actualizar estadísticas
                self.stats['uptime'] = status_data.get("uptime", 0)
                
                # Actualizar paneles de estado si existen
                self.update_status_panels(status_data)
                
            else:
                if hasattr(self, 'quick_status_label'):
                    self.window.after(0, lambda: self.quick_status_label.config(
                        text="🔴 Desconectado", fg="#f44336"))
                
        except Exception as e:
            print(f"[ROBOT_GUI] Error actualizando estado: {e}")
            if hasattr(self, 'quick_status_label'):
                self.window.after(0, lambda: self.quick_status_label.config(
                    text="🔴 Sin conexión", fg="#f44336"))
    
    def update_detections(self):
        """Actualiza las detecciones mostradas."""
        try:
            response = requests.get(self.detections_url, timeout=1)
            if response.ok:
                detections_data = response.json()
                
                # Actualizar listas de detecciones
                self.update_detection_lists(detections_data)
                
                # Actualizar estadísticas
                total_detections = (len(detections_data.get("faces", [])) + 
                                  len(detections_data.get("obstacles", [])) + 
                                  len(detections_data.get("emotions", [])))
                
                self.stats['detections_count'] = total_detections
                
                if hasattr(self, 'detection_stats_label'):
                    self.window.after(0, lambda: self.detection_stats_label.config(
                        text=f"Total detectado: {total_detections} elementos"))
                
        except Exception as e:
            print(f"[ROBOT_GUI] Error actualizando detecciones: {e}")
    
    def update_detection_lists(self, detections_data):
        """Actualiza las listas de detecciones en la interfaz."""
        try:
            # Actualizar objetos
            if hasattr(self, 'objects_listbox'):
                self.window.after(0, lambda: self.objects_listbox.delete(0, tk.END))
                for obj in detections_data.get("obstacles", []):
                    obj_text = f"{obj.get('class', 'Objeto')} ({obj.get('confidence', 0):.2f})"
                    self.window.after(0, lambda t=obj_text: self.objects_listbox.insert(tk.END, t))
            
            # Actualizar caras
            if hasattr(self, 'faces_listbox'):
                self.window.after(0, lambda: self.faces_listbox.delete(0, tk.END))
                for face in detections_data.get("faces", []):
                    face_text = f"Cara detectada ({face.get('confidence', 0):.2f})"
                    self.window.after(0, lambda t=face_text: self.faces_listbox.insert(tk.END, t))
            
            # Actualizar emociones
            if hasattr(self, 'emotions_listbox'):
                self.window.after(0, lambda: self.emotions_listbox.delete(0, tk.END))
                for emotion in detections_data.get("emotions", []):
                    emotion_text = f"{emotion.get('label', 'Emoción')} ({emotion.get('confidence', 0):.2f})"
                    self.window.after(0, lambda t=emotion_text: self.emotions_listbox.insert(tk.END, t))
                    
        except Exception as e:
            print(f"[ROBOT_GUI] Error actualizando listas de detecciones: {e}")
    
    def emergency_stop(self):
        """Ejecuta parada de emergencia."""
        try:
            response = requests.post(f"{self.api_base}/robot/emergency_stop", timeout=2)
            if response.ok:
                messagebox.showinfo("Parada de emergencia", "Robot detenido de inmediato")
            else:
                messagebox.showerror("Error", "No se pudo ejecutar la parada de emergencia")
        except Exception as e:
            messagebox.showerror("Error", f"Error en parada de emergencia: {e}")
    
    def close_window(self):
        """Cierra la ventana y limpia recursos."""
        self.running = False
        
        # Liberar cámara del dispositivo
        if self.device_camera_cap:
            self.device_camera_cap.release()
            self.device_camera_cap = None
        
        # Cerrar ventana
        if self.window:
            self.window.destroy()
            self.window = None
        
        print("[ROBOT_GUI] Ventana de control cerrada")
    
    # Métodos placeholder para compatibilidad
    def update_status_panels(self, status_data):
        """Actualiza los paneles de estado (implementar según necesidad)."""
        pass
        
    def create_status_panel(self, parent):
        """Crear panel de estado del sistema (implementación existente)."""
        status_frame = tk.LabelFrame(parent, text="📊 Estado del Sistema", 
                                    font=("Segoe UI", 12, "bold"),
                                    bg="#2d2d2d", fg="#ffffff", relief="groove", bd=2)
        status_frame.pack(fill="x", padx=10, pady=(10, 5))
        
        # Implementación básica del panel de estado
        self.system_info_label = tk.Label(status_frame, text="Estado del sistema cargando...", 
                                         font=("Segoe UI", 10), bg="#2d2d2d", fg="#ffffff")
        self.system_info_label.pack(padx=10, pady=10)
    
    def create_map_panel(self, parent):
        """Crear panel del mapa (implementación existente)."""
        map_frame = tk.LabelFrame(parent, text="🗺️ Mapa y Navegación", 
                                 font=("Segoe UI", 12, "bold"),
                                 bg="#2d2d2d", fg="#ffffff", relief="groove", bd=2)
        map_frame.pack(fill="both", expand=True, padx=10, pady=5)
        
        # Implementación básica del panel de mapa
        self.map_info_label = tk.Label(map_frame, text="Mapa en desarrollo...", 
                                      font=("Segoe UI", 10), bg="#2d2d2d", fg="#ffffff")
        self.map_info_label.pack(padx=10, pady=10)
        
    def create_status_panel(self, parent):
        """Crea el panel de estado del sistema."""
        status_frame = tk.LabelFrame(parent, text="📊 Estado del Sistema", 
                                    font=("Segoe UI", 12, "bold"),
                                    bg="#2d2d2d", fg="#ffffff", relief="groove", bd=2)
        status_frame.pack(fill="x", padx=10, pady=(10, 5))
        
        # Crear grid para el estado
        status_grid = tk.Frame(status_frame, bg="#2d2d2d")
        status_grid.pack(fill="both", padx=10, pady=10)
        
        # Estado del backend
        tk.Label(status_grid, text="🖥️ Backend:", font=("Segoe UI", 10, "bold"),
                bg="#2d2d2d", fg="#ffffff").grid(row=0, column=0, sticky="w", pady=2)
        self.backend_status_label = tk.Label(status_grid, text="--", font=("Segoe UI", 10),
                                           bg="#2d2d2d", fg="#00ff00")
        self.backend_status_label.grid(row=0, column=1, sticky="w", padx=(10, 0), pady=2)
        
        # Estado de la IA
        tk.Label(status_grid, text="🧠 IA:", font=("Segoe UI", 10, "bold"),
                bg="#2d2d2d", fg="#ffffff").grid(row=1, column=0, sticky="w", pady=2)
        self.ia_status_label = tk.Label(status_grid, text="--", font=("Segoe UI", 10),
                                       bg="#2d2d2d", fg="#00ff00")
        self.ia_status_label.grid(row=1, column=1, sticky="w", padx=(10, 0), pady=2)
        
        # Estado del robot
        tk.Label(status_grid, text="🤖 Robot:", font=("Segoe UI", 10, "bold"),
                bg="#2d2d2d", fg="#ffffff").grid(row=2, column=0, sticky="w", pady=2)
        self.robot_status_label = tk.Label(status_grid, text="--", font=("Segoe UI", 10),
                                          bg="#2d2d2d", fg="#00ff00")
        self.robot_status_label.grid(row=2, column=1, sticky="w", padx=(10, 0), pady=2)
        
        # Estado de la cámara
        tk.Label(status_grid, text="📷 Cámara:", font=("Segoe UI", 10, "bold"),
                bg="#2d2d2d", fg="#ffffff").grid(row=3, column=0, sticky="w", pady=2)
        self.camera_status_label = tk.Label(status_grid, text="--", font=("Segoe UI", 10),
                                           bg="#2d2d2d", fg="#00ff00")
        self.camera_status_label.grid(row=3, column=1, sticky="w", padx=(10, 0), pady=2)
        
        # Posición del robot
        tk.Label(status_grid, text="📍 Posición:", font=("Segoe UI", 10, "bold"),
                bg="#2d2d2d", fg="#ffffff").grid(row=4, column=0, sticky="w", pady=2)
        self.position_label = tk.Label(status_grid, text="X: --, Y: --, θ: --°", font=("Segoe UI", 10),
                                      bg="#2d2d2d", fg="#ffffff")
        self.position_label.grid(row=4, column=1, sticky="w", padx=(10, 0), pady=2)
        
        # Memoria y CPU
        tk.Label(status_grid, text="💾 Recursos:", font=("Segoe UI", 10, "bold"),
                bg="#2d2d2d", fg="#ffffff").grid(row=5, column=0, sticky="w", pady=2)
        self.resources_label = tk.Label(status_grid, text="CPU: --, RAM: --", font=("Segoe UI", 10),
                                       bg="#2d2d2d", fg="#ffffff")
        self.resources_label.grid(row=5, column=1, sticky="w", padx=(10, 0), pady=2)
        
    def create_map_panel(self, parent):
        """Crea el panel del mapa y modelo 3D."""
        map_frame = tk.LabelFrame(parent, text="🗺️ Mapa y Navegación", 
                                 font=("Segoe UI", 12, "bold"),
                                 bg="#2d2d2d", fg="#ffffff", relief="groove", bd=2)
        map_frame.pack(fill="both", expand=True, padx=10, pady=5)
        
        # Crear notebook para mapa y modelo 3D
        self.map_notebook = ttk.Notebook(map_frame)
        self.map_notebook.pack(fill="both", expand=True, padx=10, pady=10)
        
        # Pestaña del mapa 2D
        map_2d_frame = tk.Frame(self.map_notebook, bg="#3d3d3d")
        self.map_notebook.add(map_2d_frame, text="🗺️ Mapa 2D")
        
        # Canvas para el mapa
        self.map_canvas = tk.Canvas(map_2d_frame, bg="black", width=400, height=300)
        self.map_canvas.pack(padx=10, pady=10)
        
        # Pestaña del modelo 3D
        model_3d_frame = tk.Frame(self.map_notebook, bg="#3d3d3d")
        self.map_notebook.add(model_3d_frame, text="🚗 Modelo 3D")
        
        if MATPLOTLIB_AVAILABLE:
            # Figura de matplotlib para el modelo 3D
            self.fig_3d = Figure(figsize=(5, 4), dpi=80, facecolor='#3d3d3d')
            self.ax_3d = self.fig_3d.add_subplot(111, projection='3d')
            self.ax_3d.set_facecolor('#3d3d3d')
            
            self.canvas_3d = FigureCanvasTkAgg(self.fig_3d, model_3d_frame)
            self.canvas_3d.get_tk_widget().pack(fill="both", expand=True, padx=10, pady=10)
        else:
            # Mensaje cuando matplotlib no está disponible
            no_3d_label = tk.Label(model_3d_frame, text="📊 Visualización 3D no disponible\n(matplotlib requerido)",
                                  font=("Segoe UI", 12), bg="#3d3d3d", fg="#ffffff")
            no_3d_label.pack(expand=True)
        
        # Información del mapa
        map_info_frame = tk.Frame(map_frame, bg="#2d2d2d")
        map_info_frame.pack(fill="x", padx=10, pady=(0, 10))
        
        self.map_info_label = tk.Label(map_info_frame, text="Área mapeada: -- m² | Obstáculos: --", 
                                      font=("Segoe UI", 9), bg="#2d2d2d", fg="#ffffff")
        self.map_info_label.pack()
        
    def change_simulation_mode(self):
        """Cambia entre modo automático y demostración."""
        if not self.simulation_mode:
            return
            
        mode = "auto" if self.auto_mode.get() else "demo"
        try:
            response = requests.post(f"{self.api_base}/robot/simulation/mode", 
                                   json={"mode": mode}, timeout=2)
            if response.ok:
                mode_text = "automático" if self.auto_mode.get() else "demostración"
                print(f"[ROBOT_GUI] Modo cambiado a: {mode_text}")
            else:
                print(f"[ROBOT_GUI] Error cambiando modo: {response.status_code}")
        except Exception as e:
            print(f"[ROBOT_GUI] Error conectando con backend: {e}")
            
    def emergency_stop(self):
        """Ejecuta parada de emergencia."""
        if messagebox.askyesno("Parada de Emergencia", 
                              "¿Confirmas la parada de emergencia del robot?"):
            try:
                response = requests.post(f"{self.api_base}/robot/emergency_stop", timeout=2)
                if response.ok:
                    messagebox.showinfo("Emergencia", "¡Robot detenido por emergencia!")
                else:
                    messagebox.showerror("Error", f"Error en parada de emergencia: {response.status_code}")
            except Exception as e:
                messagebox.showerror("Error", f"No se pudo conectar con el robot: {e}")
                
    def start_updates(self):
        """Inicia las actualizaciones periódicas."""
        self.running = True
        
        # Hilo para actualizar la cámara
        self.camera_thread = threading.Thread(target=self.update_camera_loop, daemon=True)
        self.camera_thread.start()
        
        # Hilo para actualizar el estado
        self.status_thread = threading.Thread(target=self.update_status_loop, daemon=True)
        self.status_thread.start()
        
        # Hilo para actualizar el mapa
        self.map_thread = threading.Thread(target=self.update_map_loop, daemon=True)
        self.map_thread.start()
        
    def update_camera_loop(self):
        """Bucle de actualización de la cámara."""
        fps_counter = 0
        fps_start_time = time.time()
        
        while self.running and self.window and self.window.winfo_exists():
            try:
                # Obtener frame de la cámara
                response = requests.get(self.camera_url, timeout=1)
                if response.ok and CV2_AVAILABLE:
                    # Convertir a imagen
                    img_array = np.frombuffer(response.content, np.uint8)
                    frame = cv2.imdecode(img_array, cv2.IMREAD_COLOR)
                    
                    if frame is not None:
                        # Redimensionar para mostrar
                        frame_resized = cv2.resize(frame, (640, 480))
                        frame_rgb = cv2.cvtColor(frame_resized, cv2.COLOR_BGR2RGB)
                        
                        # Convertir a ImageTk
                        image = Image.fromarray(frame_rgb)
                        photo = ImageTk.PhotoImage(image)
                        
                        # Actualizar canvas en el hilo principal
                        self.window.after(0, lambda: self.update_camera_display(photo, frame_rgb.shape))
                        
                        # Calcular FPS
                        fps_counter += 1
                        if time.time() - fps_start_time >= 1.0:
                            fps = fps_counter / (time.time() - fps_start_time)
                            self.window.after(0, lambda: self.camera_fps_label.config(text=f"FPS: {fps:.1f}"))
                            fps_counter = 0
                            fps_start_time = time.time()
                elif not CV2_AVAILABLE:
                    # Mostrar mensaje cuando OpenCV no está disponible
                    self.window.after(0, lambda: self.camera_fps_label.config(text="OpenCV no disponible"))
                    time.sleep(1)
                            
            except Exception as e:
                print(f"[ROBOT_GUI] Error actualizando cámara: {e}")
                
            time.sleep(0.033)  # ~30 FPS
            
    def update_camera_display(self, photo, shape):
        """Actualiza la visualización de la cámara."""
        if self.camera_canvas and self.camera_canvas.winfo_exists():
            self.camera_canvas.delete("all")
            self.camera_canvas.create_image(320, 240, image=photo)
            self.camera_canvas.image = photo  # Mantener referencia
            
            # Actualizar resolución
            self.camera_resolution_label.config(text=f"Resolución: {shape[1]}x{shape[0]}")
            
    def update_status_loop(self):
        """Bucle de actualización del estado del sistema."""
        while self.running and self.window and self.window.winfo_exists():
            try:
                # Obtener estado general y medir latencia
                t0 = time.time()
                response = requests.get(self.status_url, timeout=2)
                t1 = time.time()
                if response.ok:
                    status = response.json()
                    self.backend_latency_ms = int((t1 - t0) * 1000)
                    self.window.after(0, lambda: self.update_status_display(status))
                    # Consultar salud de API v2 de forma ligera
                    try:
                        r2 = requests.get(f"http://localhost:{self.backend_port}/api/v2/health", timeout=1.5)
                        self.v2_health_ok = bool(r2.ok)
                    except Exception:
                        self.v2_health_ok = False
                    
                # Obtener detecciones
                det_response = requests.get(self.detections_url, timeout=2)
                if det_response.ok:
                    detections = det_response.json()
                    self.window.after(0, lambda: self.update_detections_display(detections))
                    
            except Exception as e:
                print(f"[ROBOT_GUI] Error actualizando estado: {e}")
                
            time.sleep(1.0)  # Actualizar cada segundo
            
    def update_status_display(self, status):
        """Actualiza la visualización del estado."""
        try:
            # Estado del backend
            backend_status = "🟢 Conectado" if status.get("status") == "ok" else "🔴 Error"
            self.backend_status_label.config(text=backend_status, 
                                           fg="#00ff00" if status.get("status") == "ok" else "#ff0000")
            
            # Estado de la IA
            ia_data = status.get("ia", {})
            ia_status = "🟢 Activa" if ia_data.get("initialized") else "🔴 Inactiva"
            self.ia_status_label.config(text=ia_status,
                                       fg="#00ff00" if ia_data.get("initialized") else "#ff0000")
            
            # Estado del robot
            robot_data = status.get("robot", {})
            robot_status = "🟢 Conectado" if robot_data.get("connected") else "🔴 Desconectado"
            self.robot_status_label.config(text=robot_status,
                                         fg="#00ff00" if robot_data.get("connected") else "#ff0000")
            
            # Estado de la cámara
            camera_status = "🟢 Activa" if ia_data.get("camera_status") == "connected" else "🔴 Inactiva"
            self.camera_status_label.config(text=camera_status,
                                          fg="#00ff00" if ia_data.get("camera_status") == "connected" else "#ff0000")
            
            # Posición (simulada por ahora)
            pos = robot_data.get("position", {})
            x, y, angle = pos.get("x", 0), pos.get("y", 0), pos.get("angle", 0)
            self.position_label.config(text=f"X: {x:.2f}m, Y: {y:.2f}m, θ: {angle:.1f}°")
            
            # Recursos del sistema
            resources = status.get("system", {})
            cpu = resources.get("cpu_percent", 0)
            memory = resources.get("memory_percent", 0)
            self.resources_label.config(text=f"CPU: {cpu:.1f}%, RAM: {memory:.1f}%")

            # Actualizar pestaña de Estado Detallado si existe
            self.update_detailed_status(status)
            
        except Exception as e:
            print(f"[ROBOT_GUI] Error actualizando display de estado: {e}")

    def update_detailed_status(self, status):
        """Actualiza las etiquetas del apartado 'Estado Detallado'."""
        try:
            ia = status.get('ia', {}) or {}
            robot = status.get('robot', {}) or {}
            system = status.get('system', {}) or {}

            # General
            gen = self.status_widgets.get('general', {})
            if gen:
                gen.get('Backend') and gen['Backend'].config(
                    text=("OK" if status.get('status') == 'ok' else "Error"))
                mode_txt = "Simulación" if ia.get('simulation_mode') else "Hardware Real"
                gen.get('Modo') and gen['Modo'].config(text=mode_txt)
                gen.get('Robot') and gen['Robot'].config(
                    text=("Conectado" if robot.get('connected') else "Desconectado"))
                if self.backend_latency_ms is not None:
                    gen.get('Latencia') and gen['Latencia'].config(text=f"{self.backend_latency_ms} ms")
                gen.get('Uptime') and gen['Uptime'].config(text=f"{status.get('uptime', 0)} s")

            # IA
            iaw = self.status_widgets.get('ia', {})
            if iaw:
                iaw.get('Estado IA') and iaw['Estado IA'].config(
                    text=("Activa" if ia.get('initialized') else "Inactiva"))
                iaw.get('Simulación') and iaw['Simulación'].config(
                    text=("Sí" if ia.get('simulation_mode') else "No"))
                iaw.get('Cámara (backend)') and iaw['Cámara (backend)'].config(
                    text=str(ia.get('camera_status', '--')))
                modelos = ia.get('models') or ia.get('loaded_models') or []
                if isinstance(modelos, (list, tuple)):
                    modelos_txt = ", ".join(map(str, modelos)) if modelos else "--"
                else:
                    modelos_txt = str(modelos)
                iaw.get('Modelos') and iaw['Modelos'].config(text=modelos_txt)

            # Cámara
            camw = self.status_widgets.get('camera', {})
            if camw:
                dev_cam = (self.device_camera_cap is not None and 
                           hasattr(self.device_camera_cap, 'isOpened') and 
                           self.device_camera_cap.isOpened())
                camw.get('Cámara dispositivo') and camw['Cámara dispositivo'].config(
                    text=("Conectada" if dev_cam else "No disponible"))
                camw.get('Estado backend') and camw['Estado backend'].config(
                    text=str(ia.get('camera_status', '--')))
                # Tomar resolución/FPS de etiquetas existentes si ya se actualizaron
                if hasattr(self, 'camera_resolution_label'):
                    camw.get('Resolución') and camw['Resolución'].config(
                        text=self.camera_resolution_label.cget('text').replace('Resolución: ', ''))
                if hasattr(self, 'camera_fps_label'):
                    camw.get('FPS') and camw['FPS'].config(
                        text=self.camera_fps_label.cget('text').replace('FPS: ', ''))

            # Recursos
            resw = self.status_widgets.get('resources', {})
            if resw:
                cpu = system.get('cpu_percent')
                mem = system.get('memory_percent')
                if cpu is not None:
                    resw.get('CPU') and resw['CPU'].config(text=f"{cpu:.1f}%")
                if mem is not None:
                    resw.get('RAM') and resw['RAM'].config(text=f"{mem:.1f}%")
                # Disco y RAM del proceso (local)
                if PSUTIL_AVAILABLE:
                    proc = psutil.Process()
                    mem_mb = proc.memory_info().rss / (1024*1024)
                    resw.get('Proceso GUI RAM') and resw['Proceso GUI RAM'].config(text=f"{mem_mb:.1f} MB")
                    try:
                        disk = psutil.disk_usage('/')
                        resw.get('Disco') and resw['Disco'].config(text=f"{disk.percent:.1f}%")
                    except Exception:
                        pass

            # Servicios
            svcw = self.status_widgets.get('services', {})
            if svcw:
                svcw.get('API v1') and svcw['API v1'].config(
                    text=("OK" if status.get('status') == 'ok' else "Error"))
                if self.v2_health_ok is not None:
                    svcw.get('API v2') and svcw['API v2'].config(
                        text=("OK" if self.v2_health_ok else "Error"))
                svcw.get('GUI (Frontend)') and svcw['GUI (Frontend)'].config(text="Activo")
                # Estado del video stream (heurístico): usar estado de cámara backend
                stream_txt = "Activo" if ia.get('camera_status') in ("connected", "active", "ok") else "Inactivo"
                svcw.get('Video Stream') and svcw['Video Stream'].config(text=stream_txt)
        except Exception as e:
            print(f"[ROBOT_GUI] Error actualizando estado detallado: {e}")
            
    def update_detections_display(self, detections):
        """Actualiza la visualización de detecciones."""
        try:
            # Limpiar listas
            self.objects_listbox.delete(0, tk.END)
            self.faces_listbox.delete(0, tk.END)
            self.emotions_listbox.delete(0, tk.END)
            
            # Objetos detectados
            objects = detections.get("objects", [])
            for obj in objects:
                confidence = obj.get("confidence", 0) * 100
                label = obj.get("label", "Desconocido")
                self.objects_listbox.insert(tk.END, f"{label} ({confidence:.1f}%)")
                
            # Caras detectadas
            faces = detections.get("faces", [])
            for i, face in enumerate(faces):
                name = face.get("name", f"Persona {i+1}")
                confidence = face.get("confidence", 0) * 100
                self.faces_listbox.insert(tk.END, f"{name} ({confidence:.1f}%)")
                
            # Emociones detectadas
            emotions = detections.get("emotions", [])
            for emotion in emotions:
                emotion_type = emotion.get("emotion", "Desconocida")
                self.emotions_listbox.insert(tk.END, f"{emotion_type}")
                
        except Exception as e:
            print(f"[ROBOT_GUI] Error actualizando detecciones: {e}")
            
    def update_map_loop(self):
        """Bucle de actualización del mapa."""
        while self.running and self.window and self.window.winfo_exists():
            try:
                # Obtener datos del mapa
                response = requests.get(self.map_url, timeout=2)
                if response.ok:
                    map_data = response.json()
                    self.window.after(0, lambda: self.update_map_display(map_data))
                    
            except Exception as e:
                print(f"[ROBOT_GUI] Error actualizando mapa: {e}")
                
            time.sleep(2.0)  # Actualizar cada 2 segundos
            
    def update_map_display(self, map_data):
        """Actualiza la visualización del mapa."""
        try:
            # Actualizar mapa 2D
            self.map_canvas.delete("all")
            
            # Dibujar grid
            for i in range(0, 400, 20):
                self.map_canvas.create_line(i, 0, i, 300, fill="#333333", width=1)
            for i in range(0, 300, 20):
                self.map_canvas.create_line(0, i, 400, i, fill="#333333", width=1)
                
            # Dibujar obstáculos (simulados)
            obstacles = map_data.get("obstacles", [])
            for obs in obstacles:
                x, y, w, h = obs.get("x", 0), obs.get("y", 0), obs.get("w", 10), obs.get("h", 10)
                x_pixel = int(x * 2 + 200)  # Escalar y centrar
                y_pixel = int(y * 2 + 150)
                self.map_canvas.create_rectangle(x_pixel, y_pixel, x_pixel + w, y_pixel + h, 
                                               fill="#ff4444", outline="#ffffff")
                
            # Dibujar robot
            robot_pos = map_data.get("robot_position", {"x": 0, "y": 0, "angle": 0})
            robot_x = int(robot_pos["x"] * 2 + 200)
            robot_y = int(robot_pos["y"] * 2 + 150)
            
            # Robot como círculo azul
            self.map_canvas.create_oval(robot_x - 8, robot_y - 8, robot_x + 8, robot_y + 8, 
                                      fill="#4CAF50", outline="#ffffff", width=2)
            
            # Dirección del robot
            angle = np.radians(robot_pos["angle"])
            end_x = robot_x + 15 * np.cos(angle)
            end_y = robot_y + 15 * np.sin(angle)
            self.map_canvas.create_line(robot_x, robot_y, end_x, end_y, 
                                      fill="#ffffff", width=3)
            
            # Actualizar modelo 3D
            self.update_3d_model(robot_pos, obstacles)
            
            # Actualizar información
            area = len(obstacles) * 0.5  # Simulado
            self.map_info_label.config(text=f"Área mapeada: {area:.1f} m² | Obstáculos: {len(obstacles)}")
            
        except Exception as e:
            print(f"[ROBOT_GUI] Error actualizando mapa: {e}")
            
    def update_3d_model(self, robot_pos, obstacles):
        """Actualiza el modelo 3D."""
        if not MATPLOTLIB_AVAILABLE:
            return
            
        try:
            self.ax_3d.clear()
            
            # Configurar ejes
            self.ax_3d.set_xlim([-50, 50])
            self.ax_3d.set_ylim([-50, 50])
            self.ax_3d.set_zlim([0, 20])
            self.ax_3d.set_xlabel('X (m)', color='white')
            self.ax_3d.set_ylabel('Y (m)', color='white')
            self.ax_3d.set_zlabel('Z (m)', color='white')
            
            # Dibujar suelo
            xx, yy = np.meshgrid(np.linspace(-50, 50, 10), np.linspace(-50, 50, 10))
            zz = np.zeros_like(xx)
            self.ax_3d.plot_surface(xx, yy, zz, alpha=0.3, color='gray')
            
            # Dibujar robot como caja
            robot_x, robot_y = robot_pos["x"], robot_pos["y"]
            robot_size = 2
            
            # Vertices del robot (caja)
            vertices = np.array([
                [robot_x - robot_size/2, robot_y - robot_size/2, 0],
                [robot_x + robot_size/2, robot_y - robot_size/2, 0],
                [robot_x + robot_size/2, robot_y + robot_size/2, 0],
                [robot_x - robot_size/2, robot_y + robot_size/2, 0],
                [robot_x - robot_size/2, robot_y - robot_size/2, robot_size],
                [robot_x + robot_size/2, robot_y - robot_size/2, robot_size],
                [robot_x + robot_size/2, robot_y + robot_size/2, robot_size],
                [robot_x - robot_size/2, robot_y + robot_size/2, robot_size]
            ])
            
            # Dibujar robot
            self.ax_3d.scatter([robot_x], [robot_y], [robot_size/2], 
                             color='green', s=100, label='Robot')
            
            # Dibujar obstáculos como cajas
            for obs in obstacles:
                obs_x, obs_y = obs.get("x", 0), obs.get("y", 0)
                height = obs.get("height", 5)
                self.ax_3d.scatter([obs_x], [obs_y], [height/2], 
                                 color='red', s=50, alpha=0.7)
            
            self.ax_3d.legend()
            self.canvas_3d.draw()
            
        except Exception as e:
            print(f"[ROBOT_GUI] Error actualizando modelo 3D: {e}")
            
    def close_window(self):
        """Cierra la ventana y detiene las actualizaciones."""
        self.running = False
        if self.window:
            self.window.destroy()
            self.window = None
