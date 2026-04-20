import cv2
import os
import sys

# Importa el logger del proyecto, ajustando la ruta si es necesario
try:
    from backend.utils.logger import log
except ImportError:
    # Fallback si se ejecuta como script directo
    import logging
    def log(msg, level="info"):
        lvl = getattr(logging, level.upper(), logging.INFO)
        logging.basicConfig(level=logging.DEBUG)
        logging.log(lvl, msg)

class CameraHandler:
    """
    Maneja la inicialización y captura de frames de la cámara de forma robusta.
    Busca automáticamente una cámara disponible si la predeterminada falla.
    """

    def __init__(self, camera_index=0, search_range=(0, 5)):
        """
        Inicializa la cámara. Si el índice dado no funciona, busca una disponible.
        :param camera_index: Índice inicial de la cámara (por defecto 0).
        :param search_range: Rango de índices a probar si falla el inicial.
        """
        self.camera_index = int(os.environ.get("CAMERA_INDEX", camera_index))
        self.cap = None
        self.opened_index = None
        self._init_camera(search_range)

    def _init_camera(self, search_range):
        """
        Intenta abrir la cámara en el índice dado, si falla busca en el rango.
        """
        indices = [self.camera_index] + [i for i in range(*search_range) if i != self.camera_index]
        for idx in indices:
            cap = cv2.VideoCapture(idx)
            if cap.isOpened():
                self.cap = cap
                self.opened_index = idx
                log(f"Cámara abierta en el índice {idx}", level="info")
                return
            else:
                cap.release()
        log("No se pudo abrir ninguna cámara disponible", level="error")
        self.cap = None
        self.opened_index = None

    def get_frame(self):
        """
        Captura un fotograma de la cámara.
        :return: Fotograma capturado o None si falla.
        """
        if not self.cap or not self.cap.isOpened():
            log("La cámara no está inicializada o fue liberada", level="error")
            return None
        ret, frame = self.cap.read()
        if not ret or frame is None:
            log("No se pudo capturar el fotograma", level="error")
            return None
        return frame

    def is_opened(self):
        """
        Verifica si la cámara está abierta y disponible.
        """
        return self.cap is not None and self.cap.isOpened()

    def release(self):
        """
        Libera la cámara de forma segura.
        """
        if self.cap:
            try:
                self.cap.release()
                log("Cámara liberada", level="info")
            except Exception as e:
                log(f"Error al liberar la cámara: {e}", level="error")
            self.cap = None
            self.opened_index = None

    def __del__(self):
        self.release()

if __name__ == "__main__":
    # Prueba rápida de funcionamiento
    cam = CameraHandler()
    if not cam.is_opened():
        print("No se encontró ninguna cámara disponible.")
        sys.exit(1)
    print(f"Cámara abierta en el índice {cam.opened_index}. Presiona 'q' para salir.")
    while True:
        frame = cam.get_frame()
        if frame is None:
            print("No se pudo capturar frame.")
            break
        cv2.imshow("CameraHandler Test", frame)
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break
    cam.release()
    cv2.destroyAllWindows()