import vosk
import pyaudio
import json

class VoiceRecognitionModel:
    def __init__(self, model_path):
        """
        Inicializa el modelo de reconocimiento de voz.
        :param model_path: Ruta al modelo Vosk.
        """
        self.model = vosk.Model(model_path)
        self.recognizer = vosk.KaldiRecognizer(self.model, 16000)
        self.audio = pyaudio.PyAudio()
        self.stream = self.audio.open(format=pyaudio.paInt16, channels=1, rate=16000, input=True, frames_per_buffer=8192)
        self.stream.start_stream()

    def listen(self):
        """
        Escucha y reconoce comandos de voz.
        :return: Texto reconocido o None si no se reconoce nada.
        """
        data = self.stream.read(4096, exception_on_overflow=False)
        if self.recognizer.AcceptWaveform(data):
            result = json.loads(self.recognizer.Result())
            return result.get("text", None)
        return None