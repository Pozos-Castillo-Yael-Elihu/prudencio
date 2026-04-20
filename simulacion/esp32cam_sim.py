import cv2
import os
import numpy as np
import threading
import time


class ESP32CamSim:
    """
    Simulador avanzado de la ESP32-CAM.
    Simula streaming, captura de imagen, control de resolución, FPS, y parámetros básicos.
    Usa la cámara local como fuente real de datos con fallback a frames sintéticos.
    """

    def __init__(self, camera_index: int = 0, width: int = 320, height: int = 240, fps: int = 15):
        self.streaming = False
        self.frame_count = 0
        self.cap = None
        self.camera_index = int(os.environ.get("CAMERA_INDEX", camera_index))
        self.width = width
        self.height = height
        self.fps = fps
        self._frame = None
        self._lock = threading.Lock()
        self._stream_thread = None
        self._lockfile = "/tmp/esp32cam_sim.lock"
        self._has_lock = False
        self._no_camera_mode = False
        self._consecutive_failures = 0
        self._stream_start_time = 0.0
        self._last_frame_time = 0.0

    def start_stream(self):
        """Inicia el stream: intenta cámara real y cae a modo simulado si no es posible."""
        # Lock para acceso exclusivo a la cámara
        if os.path.exists(self._lockfile):
            print("[ESP32CamSim] La cámara está en uso por otro proceso. Usando modo simulado sin cámara.")
            self._no_camera_mode = True
            self.cap = None
            self.streaming = True
            return
        try:
            with open(self._lockfile, "w") as f:
                f.write(str(os.getpid()))
            self._has_lock = True
        except Exception as e:
            print(f"[ESP32CamSim] Error creando lockfile: {e}")
            self.streaming = False
            self._no_camera_mode = True
            return

        if self.streaming:
            return
        self.streaming = True
        self._stream_start_time = time.time()
        found = False
        for idx in [self.camera_index, 0, 1, 2, 3]:
            cap = cv2.VideoCapture(idx)
            print(f"Intentando abrir cámara en el índice {idx}: {'OK' if cap.isOpened() else 'FAIL'}")
            if cap.isOpened():
                print(f"[ESP32CamSim] Cámara encontrada en el índice {idx}")
                cap.set(cv2.CAP_PROP_FRAME_WIDTH, self.width)
                cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self.height)
                cap.set(cv2.CAP_PROP_FPS, self.fps)
                self.cap = cap
                found = True
                break
            else:
                print(f"[ESP32CamSim] No se pudo abrir la cámara en el índice {idx}")
        if not found:
            print("[ESP32CamSim] No se pudo abrir ninguna cámara local. Usando modo simulado.")
            self.cap = None
            self._no_camera_mode = True
        else:
            print("[ESP32CamSim] Video stream started (local camera)")
            self._no_camera_mode = False
            self._stream_thread = threading.Thread(target=self._update_frame, daemon=True)
            self._stream_thread.start()

    def _update_frame(self):
        while self.streaming and self.cap:
            ret, frame = self.cap.read()
            if ret and frame is not None:
                frame = cv2.resize(frame, (self.width, self.height))
                with self._lock:
                    self._frame = frame.copy()
                self._consecutive_failures = 0
                self._last_frame_time = time.time()
            else:
                self._consecutive_failures += 1
                if self._consecutive_failures % 5 == 0:
                    print("[ESP32CamSim] No se pudo leer un frame de la cámara.")
                if self._consecutive_failures >= 10:
                    print("[ESP32CamSim] Fallas consecutivas al leer la cámara. Cambiando a modo simulado.")
                    try:
                        if self.cap:
                            self.cap.release()
                    except Exception:
                        pass
                    self.cap = None
                    self._no_camera_mode = True
                    break
            time.sleep(1.0 / max(1, self.fps))

    def stop_stream(self):
        self.streaming = False
        if self._stream_thread and self._stream_thread.is_alive():
            self._stream_thread.join(timeout=1)
        if self.cap:
            self.cap.release()
            self.cap = None
        print("[ESP32CamSim] Video stream stopped")

        # Libera el lockfile si corresponde
        if self._has_lock and os.path.exists(self._lockfile):
            try:
                os.remove(self._lockfile)
                self._has_lock = False
            except Exception as e:
                print(f"[ESP32CamSim] Error eliminando lockfile: {e}")
        self._no_camera_mode = False

    def get_frame(self):
        """
        Devuelve el último frame capturado (numpy array BGR).
        Si no hay cámara o aún no hay frames, genera un frame simulado.
        """
        if self.streaming:
            if self.cap:
                with self._lock:
                    if self._frame is not None:
                        self.frame_count += 1
                        return self._frame.copy()
                # Fallback temporal si no llegan frames a tiempo
                if (time.time() - self._stream_start_time) > 0.5:
                    frame = np.zeros((self.height, self.width, 3), dtype=np.uint8)
                    cv2.putText(frame, "Sin frames de camara - fallback", (10, self.height // 2),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 255), 1)
                    self.frame_count += 1
                    return frame
            if self._no_camera_mode:
                frame = np.zeros((self.height, self.width, 3), dtype=np.uint8)
                t = int(time.time() * 10) % max(1, (self.width - 40))
                cv2.rectangle(frame, (t, 50), (min(self.width - 1, t + 40), self.height - 50), (0, 255, 0), 2)
                cv2.putText(frame, "Simulacion Prudencio", (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 0), 2)
                self.frame_count += 1
                return frame
        return None

    def is_streaming(self):
        return self.streaming

    def capture(self, filename=None):
        frame = self.get_frame()
        if frame is not None and filename:
            cv2.imwrite(filename, frame)
            print(f"[ESP32CamSim] Imagen capturada y guardada en {filename}")
        return frame

    def set_resolution(self, width, height):
        self.width = width
        self.height = height
        if self.cap:
            self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, width)
            self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, height)

    def set_fps(self, fps):
        self.fps = fps
        if self.cap:
            self.cap.set(cv2.CAP_PROP_FPS, fps)

    def is_opened(self):
        return (self.cap is not None and self.cap.isOpened()) or self._no_camera_mode

    def get_status(self):
        return {
            "streaming": self.streaming,
            "frame_count": self.frame_count,
            "resolution": (self.width, self.height),
            "fps": self.fps,
            "opened": self.is_opened(),
        }