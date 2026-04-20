import cv2
from backend.utils.logger import get_logger

logger = get_logger(__name__)

class VideoStreamError(Exception):
    """Excepción personalizada para errores de transmisión de video."""

class VideoStream:
    def __init__(self, camera_url):
        """
        Inicializa la transmisión de video.
        :param camera_url: URL o índice de la cámara (ej: 'http://...', 0).
        """
        self.camera_url = camera_url
        self.cap = None
        self.active = False

    def start(self):
        """
        Inicia la transmisión de video.
        """
        if self.cap is not None and self.cap.isOpened():
            logger.warning("La transmisión de video ya está activa")
            return
        logger.info(f"Iniciando transmisión de video desde {self.camera_url}")
        try:
            self.cap = cv2.VideoCapture(self.camera_url)
            if not self.cap.isOpened():
                raise VideoStreamError(f"No se pudo abrir la cámara: {self.camera_url}")
            self.active = True
            logger.info("Transmisión de video iniciada correctamente")
        except Exception as e:
            logger.error(f"Error al iniciar la transmisión de video: {e}")
            self.cap = None
            self.active = False
            raise

    def get_frame(self, retry_on_fail=True):
        """
        Obtiene un fotograma de la transmisión.
        :param retry_on_fail: Si True, intenta reconectar una vez si falla.
        :return: Fotograma capturado o None.
        """
        if self.cap is None or not self.cap.isOpened():
            logger.error("La transmisión de video no está activa")
            if retry_on_fail:
                logger.warning("Intentando reconectar la cámara...")
                try:
                    self.start()
                except Exception as e:
                    logger.error(f"Reconexión fallida: {e}")
                    return None
                return self.get_frame(retry_on_fail=False)
            return None
        ret, frame = self.cap.read()
        if not ret or frame is None:
            logger.error("No se pudo capturar el fotograma")
            if retry_on_fail:
                logger.warning("Reintentando captura tras error...")
                self.stop()
                try:
                    self.start()
                except Exception as e:
                    logger.error(f"Reconexión fallida tras error de frame: {e}")
                    return None
                return self.get_frame(retry_on_fail=False)
            return None
        return frame

    def stop(self):
        """
        Detiene la transmisión de video y libera recursos.
        """
        if self.cap:
            try:
                self.cap.release()
                logger.info("Transmisión de video detenida")
            except Exception as e:
                logger.error(f"Error al liberar la cámara: {e}")
            finally:
                self.cap = None
        self.active = False