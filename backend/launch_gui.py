import tkinter as tk
from tkinter import messagebox, scrolledtext
import subprocess
import sys
import os
import threading
import time
import requests
import webbrowser
import json
import traceback

def get_backend_port():
    """Lee el puerto del backend desde config/config.json o usa 8000 por defecto."""
    config_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "../config/config.json"))
    try:
        with open(config_path, "r", encoding="utf-8") as f:
            config = json.load(f)
        return config.get("websocket", {}).get("port", 8000)
    except Exception:
        return 8000

BACKEND_PORT = get_backend_port()
LOG_PATH = os.path.abspath(os.path.join(os.path.dirname(__file__), "../logs/debug.log"))
LAUNCHER_LOGS_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "../logs")) # Directorio para logs del backend
API_STATUS_URL = f"http://localhost:{BACKEND_PORT}/api/v1/status"
FRONTEND_URL = f"http://localhost:{BACKEND_PORT}/frontend/index.html"

class PrudencioLauncher(tk.Tk):
    """GUI para lanzar y monitorear el backend de Prudencio."""

    def __init__(self):
        super().__init__()
        self.title("🤖 Prudencio - Control de Robot")
        self.geometry("800x600")
        self.resizable(False, False)
        self.backend_proc = None
        self.polling = False

        # Barra superior
        topbar = tk.Frame(self, bg="#181a20", highlightbackground="#444", highlightthickness=1)
        topbar.pack(fill="x", side="top")
        finalizar_btn = tk.Button(
            topbar, text="⏹ Finalizar Proyecto", bg="#e53935", fg="white",
            font=("Segoe UI", 13, "bold"), padx=18, pady=6, borderwidth=0,
            activebackground="#b71c1c", activeforeground="#fff",
            cursor="hand2", command=self.finalizar_proyecto
        )
        finalizar_btn.pack(side="right", padx=18, pady=10)

        # Estilos visuales
        self.configure(bg="#23272e")
        style = {"font": ("Segoe UI", 14, "bold"), "bg": "#23272e", "fg": "#ff8c00"}

        # Título principal
        title_label = tk.Label(self, text="🤖 PRUDENCIO - Control de Robot", 
                              font=("Segoe UI", 18, "bold"), bg="#23272e", fg="#fff")
        title_label.pack(pady=(10, 5))

        label = tk.Label(self, text="Selecciona el modo de operación:", **style)
        label.pack(pady=18)

        # Frame para los botones de selección
        btn_frame = tk.Frame(self, bg="#23272e")
        btn_frame.pack(pady=15)
        
        # Botón Hardware Real con descripción
        hw_frame = tk.Frame(btn_frame, bg="#23272e")
        hw_frame.pack(side="left", padx=20)
        
        self.btn_hw = tk.Button(hw_frame, text="🔧 Hardware Real", width=20, height=3, 
                                bg="#43A047", fg="white", font=("Segoe UI", 12, "bold"), 
                                command=lambda: self.start_backend(False))
        self.btn_hw.pack()
        
        hw_desc = tk.Label(hw_frame, text="Controla el robot físico\ncon componentes reales", 
                          font=("Segoe UI", 9), bg="#23272e", fg="#bdbdbd")
        hw_desc.pack(pady=(5, 0))
        
        # Botón Simulación con descripción
        sim_frame = tk.Frame(btn_frame, bg="#23272e")
        sim_frame.pack(side="left", padx=20)
        
        self.btn_sim = tk.Button(sim_frame, text="💻 Simulación", width=20, height=3, 
                                bg="#1976D2", fg="white", font=("Segoe UI", 12, "bold"), 
                                command=lambda: self.start_backend(True))
        self.btn_sim.pack()
        
        sim_desc = tk.Label(sim_frame, text="Simula el robot virtualmente\nsin hardware físico", 
                           font=("Segoe UI", 9), bg="#23272e", fg="#bdbdbd")
        sim_desc.pack(pady=(5, 0))

        self.status_label = tk.Label(self, text="🔴 Estado: Backend no iniciado", font=("Segoe UI", 12, "bold"),
                                    bg="#23272e", fg="#bdbdbd")
        self.status_label.pack(pady=15)

        # Indicador del modo actual
        self.mode_label = tk.Label(self, text="", font=("Segoe UI", 10, "italic"),
                                   bg="#23272e", fg="#888")
        self.mode_label.pack(pady=(0, 10))

        # Frame para botones de control
        control_frame = tk.Frame(self, bg="#23272e")
        control_frame.pack(pady=10)

        self.open_frontend_btn = tk.Button(control_frame, text="🎮 Abrir Control Principal", font=("Segoe UI", 11, "bold"),
                                           bg="#ff8c00", fg="white", state="disabled", command=self.open_frontend)
        self.open_frontend_btn.pack(side="left", padx=10)

        tk.Button(control_frame, text="🔍 Verificar Estado", font=("Segoe UI", 11),
                  bg="#666", fg="white", command=self.check_backend_status).pack(side="left", padx=10)

        log_label = tk.Label(self, text="📝 Últimos logs:", font=("Segoe UI", 11, "bold"),
                             bg="#23272e", fg="#ff8c00")
        log_label.pack(pady=(15, 0))
        self.log_text = scrolledtext.ScrolledText(self, width=80, height=10, font=("Consolas", 10),
                                                  state="disabled", bg="#181a20", fg="#fff", insertbackground="#fff")
        self.log_text.pack(padx=10, pady=5)

        tk.Button(self, text="Actualizar logs", font=("Segoe UI", 10),
                  command=self.update_logs).pack(pady=2)

        self.protocol("WM_DELETE_WINDOW", self.on_close)

    def finalizar_proyecto(self):
        if messagebox.askyesno("Finalizar", "¿Deseas finalizar el proyecto y cerrar todo?"):
            self.on_close()

    def start_backend(self, sim_mode: bool):
        """Lanza el backend en modo hardware o simulación."""
        if self.backend_proc and self.backend_proc.poll() is None:
            # Si hay un backend corriendo, preguntar si quiere cambiarlo
            current_mode = "Simulación" if os.environ.get("PRUDENCIO_SIM") == "true" else "Hardware Real"
            new_mode = "Simulación" if sim_mode else "Hardware Real"
            
            if current_mode != new_mode:
                if messagebox.askyesno("Cambiar Modo", 
                                     f"Backend activo en modo {current_mode}.\n"
                                     f"¿Deseas cambiar a modo {new_mode}?\n"
                                     f"(Esto reiniciará el backend)"):
                    self.backend_proc.terminate()
                    time.sleep(2)  # Esperar a que termine
                else:
                    return
            else:
                messagebox.showinfo("Backend ya iniciado", f"El backend ya está ejecutándose en modo {current_mode}.")
                return
                
        env = os.environ.copy()
        env["PRUDENCIO_SIM"] = "true" if sim_mode else "false"
        env["PRUDENCIO_GUI_SKIP"] = "1" # Asegura que el subproceso no lance otra GUI

        # Preparar archivos de log para el backend
        os.makedirs(LAUNCHER_LOGS_DIR, exist_ok=True)
        backend_stdout_log = os.path.join(LAUNCHER_LOGS_DIR, "backend_launcher_stdout.log")
        backend_stderr_log = os.path.join(LAUNCHER_LOGS_DIR, "backend_launcher_stderr.log")

        try:
            self.config(cursor="watch")
            mode_text = "🔧 HARDWARE REAL" if not sim_mode else "💻 SIMULACIÓN"
            self.status_label.config(text=f"🟡 Iniciando backend en modo {mode_text}...", fg="#ffa000")
            self.mode_label.config(text=f"Modo seleccionado: {mode_text}", fg="#ff8c00")
            self.btn_hw.config(state="disabled")
            self.btn_sim.config(state="disabled")
            self.open_frontend_btn.config(state="disabled")

            # Comando para lanzar el backend como módulo, asegurando que se ejecute __main__.py del paquete
            self.backend_proc = subprocess.Popen(
                [sys.executable, "-m", "backend", "--backend-only"], # Usar "backend" para __main__.py, pasar flag
                env=env,
                stdout=open(backend_stdout_log, "w", encoding="utf-8"),
                stderr=open(backend_stderr_log, "w", encoding="utf-8"),
                cwd=os.path.abspath(os.path.join(os.path.dirname(__file__), "..")), # Directorio raíz del proyecto
                start_new_session=True # Para un manejo de señales más limpio si es necesario
            )
            print(f"[GUI_LAUNCHER] Proceso backend (PID: {self.backend_proc.pid}) logs: STDOUT='{backend_stdout_log}', STDERR='{backend_stderr_log}'")
            self.polling = True
            threading.Thread(target=self.poll_backend_ready, daemon=True).start()
        except Exception as e:
            tb = traceback.format_exc()
            print(f"[ERROR][GUI] Error al iniciar backend: {e}\n{tb}", file=sys.stderr)
            error_msg = f"Error al iniciar backend: {e}. Revise {backend_stderr_log}"
            self.status_label.config(text=error_msg, fg="#e53935")
            messagebox.showerror("Error de Lanzamiento", f"{error_msg}\n\nConsulte los archivos de log para más detalles:\n{backend_stdout_log}\n{backend_stderr_log}")
            self.btn_hw.config(state="normal")
            self.btn_sim.config(state="normal")
        finally:
            self.config(cursor="")

    def poll_backend_ready(self):
        """Espera a que el backend esté listo, con reintentos y feedback."""
        for _ in range(40):  # Hasta 20 segundos
            try:
                resp = requests.get(API_STATUS_URL, timeout=0.5)
                if resp.ok:
                    self.after(0, self.on_backend_ready)
                    return
            except Exception:
                pass # El error se maneja abajo si el proceso termina o no responde
            
            # Verificar si el proceso del backend ha terminado inesperadamente
            if self.backend_proc and self.backend_proc.poll() is not None:
                exit_code = self.backend_proc.poll()
                error_msg = f"Backend terminó inesperadamente (código: {exit_code}). Revise logs."
                print(f"[GUI_LAUNCHER] {error_msg}")
                self.after(0, lambda: self.status_label.config(text=error_msg, fg="#e53935"))
                self.after(0, lambda: messagebox.showerror("Error del Backend", f"{error_msg}\n\nConsulte los archivos de log (STDERR) para más detalles."))
                self.polling = False
                return
            time.sleep(0.5)
        self.after(0, lambda: self.status_label.config(text="No se pudo conectar al backend tras 20s. Revise logs.", fg="#e53935"))
        self.after(0, lambda: [self.btn_hw.config(state="normal"), self.btn_sim.config(state="normal")])
        self.polling = False

    def on_backend_ready(self):
        # Determinar el modo actual consultando al backend
        current_sim_mode = False  # valor por defecto
        try:
            resp = requests.get(API_STATUS_URL, timeout=2)
            if resp.ok:
                data = resp.json()
                current_sim_mode = data.get("ia", {}).get("simulation_mode", False)
                print(f"[GUI_LAUNCHER] Backend ready - Modo detectado: {'Simulación' if current_sim_mode else 'Hardware Real'}")
            else:
                print(f"[GUI_LAUNCHER] Backend ready pero no se pudo obtener estado")
        except Exception as e:
            print(f"[GUI_LAUNCHER] Error al consultar estado en backend ready: {e}")
            
        mode_text = "💻 SIMULACIÓN" if current_sim_mode else "🔧 HARDWARE REAL"
        
        self.status_label.config(text=f"🟢 Backend activo en modo {mode_text}", fg="#43a047")
        self.mode_label.config(text=f"Modo activo: {mode_text} | Puerto: {BACKEND_PORT}", fg="#43a047")
        self.open_frontend_btn.config(state="normal")
        self.update_logs()
        self.btn_hw.config(state="normal")
        self.btn_sim.config(state="normal")
        self.polling = False

    def open_frontend(self):
        """Abre la interfaz principal de control del robot."""
        try:
            # Determinar el modo actual consultando al backend
            current_sim_mode = False  # valor por defecto
            try:
                resp = requests.get(API_STATUS_URL, timeout=2)
                if resp.ok:
                    data = resp.json()
                    current_sim_mode = data.get("ia", {}).get("simulation_mode", False)
                    print(f"[GUI_LAUNCHER] Modo obtenido del backend: {'Simulación' if current_sim_mode else 'Hardware Real'}")
                else:
                    print(f"[GUI_LAUNCHER] No se pudo obtener estado del backend, usando modo por defecto")
            except Exception as e:
                print(f"[GUI_LAUNCHER] Error al consultar estado del backend: {e}")
                
            mode_text = "Simulación" if current_sim_mode else "Hardware Real"
            
            # Crear y mostrar la ventana de control principal
            # Añadir el directorio padre al path para poder importar
            parent_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
            if parent_dir not in sys.path:
                sys.path.insert(0, parent_dir)
                
            from backend.robot_control_gui import RobotControlWindow
            self.control_window = RobotControlWindow(self, current_sim_mode, BACKEND_PORT)
            self.control_window.show()
            
            self.status_label.config(text=f"🎮 Interfaz de control abierta - Modo: {mode_text}", fg="#ff8c00")
        except Exception as e:
            tb = traceback.format_exc()
            print(f"[ERROR][GUI] No se pudo abrir la interfaz de control: {e}\n{tb}", file=sys.stderr)
            self.status_label.config(text=f"No se pudo abrir la interfaz de control: {e}", fg="#e53935")

    def check_backend_status(self):
        """Verifica el estado del backend y actualiza la GUI."""
        self.status_label.config(text="Verificando estado...", fg="#ffa000")

        def _do_check():
            try:
                resp = requests.get(API_STATUS_URL, timeout=2)
                if resp.ok:
                    data = resp.json()
                    if data.get("status") == "ok":
                        robot_status = data.get("robot", {}).get("connected", "N/A")
                        ia_status = data.get("ia", {}).get("status", "N/A")
                        sim_mode = data.get("ia", {}).get("simulation_mode", False)
                        mode_text = "💻 SIM" if sim_mode else "🔧 HW"
                        msg = f"🟢 Backend OK | {mode_text} | Robot: {robot_status} | IA: {ia_status}"
                        self.after(0, lambda: self.status_label.config(text=msg, fg="#43a047"))
                        self.after(0, lambda: self.open_frontend_btn.config(state="normal"))
                    else:
                        self.after(0, lambda: self.status_label.config(text="Backend responde pero con errores", fg="#ffa000"))
                        self.after(0, lambda: self.open_frontend_btn.config(state="disabled"))
                else:
                    self.after(0, lambda: self.status_label.config(text="Backend no responde (HTTP error)", fg="#e53935"))
                    self.after(0, lambda: self.open_frontend_btn.config(state="disabled"))
            except Exception as e:
                tb = traceback.format_exc()
                print(f"[ERROR][GUI] Error al verificar estado backend: {e}\n{tb}", file=sys.stderr)
                self.after(0, lambda: self.status_label.config(text=f"Backend no responde: {e}", fg="#e53935"))
                self.after(0, lambda: self.open_frontend_btn.config(state="disabled"))

        threading.Thread(target=_do_check, daemon=True).start()

    def update_logs(self):
        """Actualiza la vista de logs desde logs/debug.log."""
        
        def _do_update_logs():
            log_content = []
            error_occurred = None
            try:
                if not os.path.exists(LOG_PATH):
                    log_content.append(("No hay logs disponibles aún.", None))
                else:
                    with open(LOG_PATH, "r", encoding="utf-8", errors="ignore") as f:
                        lines = f.readlines()[-25:]
                    for line in lines:
                        if "ERROR" in line or "Exception" in line:
                            log_content.append((line, "error"))
                        elif "WARNING" in line:
                            log_content.append((line, "warn"))
                        else:
                            log_content.append((line, None))
            except Exception as e:
                tb = traceback.format_exc()
                print(f"[ERROR][GUI] No se pudieron leer los logs: {e}\n{tb}", file=sys.stderr)
                error_occurred = e

            def _update_gui():
                self.log_text.config(state="normal")
                self.log_text.delete(1.0, tk.END)
                if error_occurred:
                    self.log_text.insert(tk.END, f"No se pudieron leer los logs: {error_occurred}")
                else:
                    for line, tag in log_content:
                        if tag:
                            self.log_text.insert(tk.END, line, tag)
                        else:
                            self.log_text.insert(tk.END, line)
                self.log_text.tag_config("error", foreground="#e53935", font=("Consolas", 10, "bold"))
                self.log_text.tag_config("warn", foreground="#ffa000", font=("Consolas", 10, "bold"))
                self.log_text.config(state="disabled")

            self.after(0, _update_gui)

        threading.Thread(target=_do_update_logs, daemon=True).start()

    def on_close(self):
        if self.backend_proc and self.backend_proc.poll() is None:
            if messagebox.askyesno("Salir", "¿Deseas cerrar también el backend?"):
                self.backend_proc.terminate()
        self.destroy()

if __name__ == "__main__":
    app = PrudencioLauncher()
    app.mainloop()
