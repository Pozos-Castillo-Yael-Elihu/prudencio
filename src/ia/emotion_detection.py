import cv2
import numpy as np
from tensorflow.keras.models import load_model

class EmotionDetection:
    def __init__(self, model_path):
        """
        Inicializa el sistema de detección de emociones.
        :param model_path: Ruta al modelo preentrenado.
        """
        self.model = load_model(model_path)
        self.emotions = ["Enojo", "Disgusto", "Miedo", "Felicidad", "Neutral", "Tristeza", "Sorpresa"]
        self.face_cascade = cv2.CascadeClassifier(
            cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
        )

    def detect_emotion(self, frame):
        """
        Detecta emociones en una imagen.
        :param frame: Fotograma de entrada (BGR).
        :return: (emoción, probabilidad) o mensaje de error si no hay rostro.
        """
        try:
            gray_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            faces = self.face_cascade.detectMultiScale(gray_frame, scaleFactor=1.3, minNeighbors=5)

            for (x, y, w, h) in faces:
                face = gray_frame[y:y + h, x:x + w]
                face = cv2.resize(face, (48, 48))
                face = face / 255.0
                face = np.expand_dims(face, axis=0)
                face = np.expand_dims(face, axis=-1)
                prediction = self.model.predict(face)
                emotion_index = int(np.argmax(prediction))
                probability = float(np.max(prediction))
                return self.emotions[emotion_index], probability
            return "No se detectó rostro", None
        except Exception as e:
            return f"Error en la detección: {e}", None