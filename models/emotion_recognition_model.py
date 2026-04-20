class EmotionRecognizer:
    def __init__(self, simulation: bool = False, model_name: str = "Emotion"):
        self.simulation = simulation
        self.model_name = model_name
        if not simulation:
            try:
                from deepface import DeepFace
                self.DeepFace = DeepFace
            except ImportError:
                print("[EmotionRecognizer] DeepFace no está instalado. Ejecuta: pip install deepface")
                self.DeepFace = None
        else:
            self.DeepFace = None

    def detect(self, frame, faces):
        """
        Detecta emociones en los rostros proporcionados usando DeepFace o modo simulado.
        :param frame: Imagen BGR (numpy array)
        :param faces: Lista de dicts con clave "box" (x, y, w, h)
        :return: Lista de dicts {"emotion": str, "box": [x, y, w, h]}
        """
        if self.simulation or frame is None or not faces or self.DeepFace is None:
            return [{"emotion": "Feliz", "box": face["box"]} for face in faces] if faces else []
        emotions = []
        for face in faces:
            x, y, w, h = face["box"]
            try:
                face_img = frame[y:y+h, x:x+w]
                result = self.DeepFace.analyze(face_img, actions=['emotion'], enforce_detection=False)
                emotion = result["dominant_emotion"] if "dominant_emotion" in result else "Desconocida"
            except Exception as e:
                print(f"[EmotionRecognizer] Error analizando emoción: {e}")
                emotion = "Desconocida"
            emotions.append({"emotion": emotion, "box": face["box"]})
        return emotions

# Función de utilidad para integración sencilla con el backend
def detect_emotions(frame, faces, simulation=False):
    """
    Detecta emociones en una imagen BGR y lista de caras (cada una con 'box').
    :param frame: Imagen BGR (numpy array)
    :param faces: Lista de dicts con clave "box" (x, y, w, h)
    :param simulation: Si True, usa modo simulado
    :return: Lista de dicts {"emotion": str, "box": [x, y, w, h]}
    """
    recognizer = EmotionRecognizer(simulation=simulation)
    return recognizer.detect(frame, faces)