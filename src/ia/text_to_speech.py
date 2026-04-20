import pyttsx3

class TextToSpeech:
    def __init__(self, rate=150, volume=1.0, voice_id=None):
        """
        Inicializa el sistema de texto a voz.
        :param rate: Velocidad del habla.
        :param volume: Volumen (0.0 a 1.0).
        :param voice_id: ID de la voz (opcional).
        """
        self.engine = pyttsx3.init()
        self.engine.setProperty("rate", rate)
        self.engine.setProperty("volume", volume)
        if voice_id is not None:
            self.engine.setProperty("voice", voice_id)

    def speak(self, text):
        """
        Convierte texto a voz.
        :param text: Texto a convertir.
        :return: True si se pudo hablar, False si hubo error.
        """
        try:
            self.engine.say(text)
            self.engine.runAndWait()
            return True
        except Exception as e:
            print(f"[TextToSpeech] Error al convertir texto a voz: {e}")
            return False

    def set_rate(self, rate):
        self.engine.setProperty("rate", rate)

    def set_volume(self, volume):
        self.engine.setProperty("volume", volume)

    def set_voice(self, voice_id):
        self.engine.setProperty("voice", voice_id)

    def get_voices(self):
        """
        Devuelve la lista de voces disponibles.
        :return: Lista de diccionarios con información de las voces.
        """
        return self.engine.getProperty("voices")