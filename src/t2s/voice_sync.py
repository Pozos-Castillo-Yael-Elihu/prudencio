import threading
import time
import logging

class VoiceSync:
    """
    Sincroniza el movimiento mandibular del robot con el texto hablado.
    El movimiento se realiza en un hilo separado para no bloquear el TTS.
    Permite sincronización simple por carácter o fonética si se provee un estimador.
    """

    def __init__(self, servo_control, open_angle=45, close_angle=0, logger=None, phoneme_estimator=None):
        """
        Inicializa la sincronización de voz con el movimiento mandibular.
        :param servo_control: Objeto para controlar el servomotor de la mandíbula.
        :param open_angle: Ángulo para abrir la mandíbula.
        :param close_angle: Ángulo para cerrar la mandíbula.
        :param logger: Logger opcional.
        :param phoneme_estimator: Función opcional que recibe texto y retorna lista de fonemas.
        """
        if servo_control is None or not hasattr(servo_control, "set_angle"):
            raise ValueError("servo_control debe tener un método set_angle(angle)")
        self.servo_control = servo_control
        self.open_angle = open_angle
        self.close_angle = close_angle
        self.logger = logger or logging.getLogger("VoiceSync")
        if not self.logger.handlers:
            handler = logging.StreamHandler()
            formatter = logging.Formatter('[%(levelname)s] %(message)s')
            handler.setFormatter(formatter)
            self.logger.addHandler(handler)
        self.logger.setLevel(logging.INFO)
        self._sync_thread = None
        self._stop_event = threading.Event()
        self.phoneme_estimator = phoneme_estimator

    def sync_with_voice(self, text, char_time=0.07):
        """
        Sincroniza el movimiento mandibular con el texto hablado.
        :param text: Texto que se está hablando.
        :param char_time: Tiempo (segundos) que la mandíbula permanece abierta por carácter/fonema.
        """
        if not self.servo_control:
            self.logger.error("No se proporcionó servo_control para VoiceSync.")
            return
        if not isinstance(text, str) or not text.strip():
            self.logger.warning("Texto vacío o inválido para sincronización mandibular.")
            return

        def _sync():
            try:
                sequence = []
                if self.phoneme_estimator:
                    try:
                        sequence = self.phoneme_estimator(text)
                        self.logger.debug(f"Secuencia fonética estimada: {sequence}")
                    except Exception as e:
                        self.logger.warning(f"Error en estimador fonético: {e}, usando modo carácter.")
                        sequence = list(text)
                else:
                    sequence = list(text)

                for unit in sequence:
                    if self._stop_event.is_set():
                        break
                    if isinstance(unit, str) and (unit.isalpha() or unit in "áéíóúüÁÉÍÓÚÜ"):
                        self.servo_control.set_angle(self.open_angle)
                        time.sleep(char_time)
                        self.servo_control.set_angle(self.close_angle)
                        time.sleep(char_time * 0.5)
                    elif isinstance(unit, str) and unit in ",.;:!?":
                        self.servo_control.set_angle(self.close_angle)
                        time.sleep(char_time * 2)
                    else:
                        self.servo_control.set_angle(self.close_angle)
                        time.sleep(char_time * 0.5)
                self.servo_control.set_angle(self.close_angle)
            except Exception as e:
                self.logger.error(f"Error en VoiceSync: {e}\n{getattr(e, 'traceback', '')}")

        self.stop_sync()
        self._stop_event.clear()
        self._sync_thread = threading.Thread(target=_sync, daemon=True)
        self._sync_thread.start()
        self.logger.info("Sincronización mandibular iniciada.")

    def stop_sync(self):
        """
        Detiene la sincronización mandibular si está en curso.
        """
        self._stop_event.set()
        if self._sync_thread and self._sync_thread.is_alive():
            self._sync_thread.join(timeout=1)
        try:
            self.servo_control.set_angle(self.close_angle)
        except Exception as e:
            self.logger.warning(f"No se pudo cerrar la mandíbula al detener: {e}")
        self.logger.info("Sincronización mandibular detenida.")

    def is_syncing(self):
        """
        Retorna True si la sincronización está en curso.
        """
        return self._sync_thread is not None and self._sync_thread.is_alive()

if __name__ == "__main__":
    class DummyServo:
        def set_angle(self, angle):
            print(f"Servo a {angle} grados")

    logging.basicConfig(level=logging.INFO)
    vs = VoiceSync(DummyServo())
    vs.sync_with_voice("Hola, soy Prudencio. ¿Cómo estás?")
    time.sleep(3)
    vs.stop_sync()