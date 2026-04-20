import speech_recognition as sr

class VoiceRecognition:
    def __init__(self, language="es-ES", timeout=5):
        """
        Inicializa el sistema de reconocimiento de voz.
        :param language: Idioma para el reconocimiento (por defecto español).
        :param timeout: Tiempo máximo de espera para escuchar (segundos).
        """
        self.recognizer = sr.Recognizer()
        self.language = language
        self.timeout = timeout

    def recognize_from_microphone(self):
        """
        Reconoce comandos de voz desde el micrófono.
        :return: Texto reconocido o None si no se reconoce nada.
        """
        with sr.Microphone() as source:
            print("Escuchando...")
            try:
                audio = self.recognizer.listen(source, timeout=self.timeout)
                text = self.recognizer.recognize_google(audio, language=self.language)
                print(f"Texto reconocido: {text}")
                return text
            except sr.WaitTimeoutError:
                print("Tiempo de espera agotado, no se detectó audio.")
            except sr.UnknownValueError:
                print("No se pudo entender el audio.")
            except sr.RequestError as e:
                print(f"Error con el servicio de reconocimiento: {e}")
            except Exception as e:
                print(f"Error inesperado: {e}")
        return None