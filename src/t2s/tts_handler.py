import pyttsx3
import logging
import threading
import sys
import traceback

class TTSHandler:
    """
    Manejador robusto de texto a voz usando pyttsx3.
    Permite configurar idioma, voz, velocidad y volumen.
    Soporta ejecución en hilo separado para no bloquear la interfaz.
    """

    def __init__(self, rate=150, volume=1.0, lang="es", voice_name=None, logger=None):
        """
        Inicializa el sistema de texto a voz.
        :param rate: Velocidad del habla.
        :param volume: Volumen (0.0 a 1.0).
        :param lang: Idioma preferido (ej: 'es' para español).
        :param voice_name: Nombre de la voz preferida (opcional).
        :param logger: Logger opcional.
        """
        self.logger = logger or logging.getLogger("TTSHandler")
        if not self.logger.handlers:
            handler = logging.StreamHandler()
            formatter = logging.Formatter('[%(levelname)s] %(message)s')
            handler.setFormatter(formatter)
            self.logger.addHandler(handler)
        self.logger.setLevel(logging.INFO)

        self.engine = None
        self.voice_id = None
        self._init_engine(rate, volume, lang, voice_name)

    def _init_engine(self, rate, volume, lang, voice_name):
        try:
            self.engine = pyttsx3.init()
            self.engine.setProperty("rate", rate)
            self.engine.setProperty("volume", volume)
            self.voice_id = self._select_voice(lang, voice_name)
            if self.voice_id:
                self.engine.setProperty("voice", self.voice_id)
                self.logger.info(f"Voz TTS seleccionada: {self.voice_id}")
            else:
                self.logger.warning("No se encontró una voz en español, usando la predeterminada.")
        except Exception as e:
            self.logger.error(f"Error inicializando pyttsx3: {e}\n{traceback.format_exc()}")
            self.engine = None

    def _select_voice(self, lang, voice_name):
        """
        Selecciona la voz según idioma y nombre preferido.
        """
        try:
            voices = self.engine.getProperty("voices")
            # Prioridad: nombre explícito > idioma exacto > idioma en nombre
            if voice_name:
                for v in voices:
                    if voice_name.lower() in v.name.lower():
                        return v.id
            if lang:
                for v in voices:
                    langs = []
                    # pyttsx3 puede devolver bytes o str
                    for l in v.languages:
                        if isinstance(l, bytes):
                            try:
                                langs.append(l.decode("utf-8"))
                            except Exception:
                                continue
                        else:
                            langs.append(str(l))
                    if any(lang in l for l in langs):
                        return v.id
                for v in voices:
                    if lang in v.name.lower():
                        return v.id
        except Exception as e:
            self.logger.error(f"Error seleccionando voz: {e}\n{traceback.format_exc()}")
        return None

    def speak(self, text, async_mode=True):
        """
        Convierte texto a voz.
        :param text: Texto a convertir.
        :param async_mode: Si True, habla en un hilo separado.
        """
        if not self.engine:
            self.logger.error("Motor TTS no inicializado.")
            return
        if not text or not isinstance(text, str) or not text.strip():
            self.logger.warning("Texto vacío o inválido para TTS.")
            return
        if async_mode:
            try:
                threading.Thread(target=self._speak_blocking, args=(text,), daemon=True).start()
            except Exception as e:
                self.logger.error(f"Error lanzando hilo de TTS: {e}\n{traceback.format_exc()}")
        else:
            self._speak_blocking(text)

    def _speak_blocking(self, text):
        try:
            self.engine.say(text)
            self.engine.runAndWait()
            self.logger.info(f"TTS: '{text}'")
        except Exception as e:
            self.logger.error(f"Error en TTS: {e}\n{traceback.format_exc()}")

    def stop(self):
        """
        Detiene cualquier reproducción de voz en curso.
        """
        try:
            if self.engine:
                self.engine.stop()
                self.logger.info("TTS detenido.")
        except Exception as e:
            self.logger.error(f"Error al detener TTS: {e}\n{traceback.format_exc()}")

    def set_rate(self, rate):
        try:
            if self.engine:
                self.engine.setProperty("rate", rate)
                self.logger.info(f"Velocidad TTS ajustada a {rate}")
        except Exception as e:
            self.logger.error(f"Error ajustando velocidad TTS: {e}\n{traceback.format_exc()}")

    def set_volume(self, volume):
        try:
            if self.engine:
                self.engine.setProperty("volume", volume)
                self.logger.info(f"Volumen TTS ajustado a {volume}")
        except Exception as e:
            self.logger.error(f"Error ajustando volumen TTS: {e}\n{traceback.format_exc()}")

    def set_voice(self, lang=None, voice_name=None):
        """
        Cambia la voz activa.
        """
        try:
            if not self.engine:
                self.logger.error("Motor TTS no inicializado.")
                return
            voice_id = self._select_voice(lang, voice_name)
            if voice_id:
                self.engine.setProperty("voice", voice_id)
                self.voice_id = voice_id
                self.logger.info(f"Voz TTS cambiada a {voice_id}")
            else:
                self.logger.warning("No se encontró la voz solicitada.")
        except Exception as e:
            self.logger.error(f"Error cambiando la voz TTS: {e}\n{traceback.format_exc()}")

    def list_voices(self):
        """
        Lista todas las voces disponibles.
        """
        try:
            if not self.engine:
                self.logger.error("Motor TTS no inicializado.")
                return []
            voices = self.engine.getProperty("voices")
            voice_list = []
            for v in voices:
                langs = []
                for l in v.languages:
                    if isinstance(l, bytes):
                        try:
                            langs.append(l.decode("utf-8"))
                        except Exception:
                            continue
                    else:
                        langs.append(str(l))
                voice_list.append({
                    "id": v.id,
                    "name": v.name,
                    "languages": langs,
                    "gender": getattr(v, "gender", "unknown"),
                    "age": getattr(v, "age", "unknown"),
                })
            return voice_list
        except Exception as e:
            self.logger.error(f"Error listando voces: {e}\n{traceback.format_exc()}")
            return []

    def is_ready(self):
        """
        Verifica si el motor TTS está listo.
        """
        return self.engine is not None

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    tts = TTSHandler()
    if not tts.is_ready():
        print("No se pudo inicializar el motor TTS.", file=sys.stderr)
        sys.exit(1)
    print("Voces disponibles:")
    for v in tts.list_voices():
        print(f"- {v['name']} ({v['id']}) [{', '.join(v['languages'])}]")
    tts.speak("Hola, soy Prudencio. Estoy listo para ayudarte.", async_mode=False)