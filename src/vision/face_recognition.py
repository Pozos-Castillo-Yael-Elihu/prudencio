import cv2
import face_recognition
import os
import logging

class FaceRecognition:
    """
    Sistema robusto de reconocimiento facial usando face_recognition y OpenCV.
    Permite agregar caras conocidas y reconocerlas en tiempo real.
    """

    def __init__(self, logger=None):
        """
        Inicializa el sistema de reconocimiento facial.
        """
        self.known_faces = []
        self.known_names = []
        self.logger = logger or logging.getLogger("FaceRecognition")
        if not self.logger.handlers:
            handler = logging.StreamHandler()
            formatter = logging.Formatter('[%(levelname)s] %(message)s')
            handler.setFormatter(formatter)
            self.logger.addHandler(handler)
        self.logger.setLevel(logging.INFO)

    def add_known_face(self, image_path, name):
        """
        Agrega una cara conocida al sistema.
        :param image_path: Ruta de la imagen de la cara.
        :param name: Nombre asociado a la cara.
        """
        if not os.path.isfile(image_path):
            self.logger.error(f"Archivo de imagen no encontrado: {image_path}")
            return False
        try:
            image = face_recognition.load_image_file(image_path)
            encodings = face_recognition.face_encodings(image)
            if not encodings:
                self.logger.error(f"No se detectó ninguna cara en {image_path}")
                return False
            self.known_faces.append(encodings[0])
            self.known_names.append(name)
            self.logger.info(f"Cara agregada: {name} ({image_path})")
            return True
        except Exception as e:
            self.logger.error(f"Error al agregar cara '{name}': {e}")
            return False

    def recognize_faces(self, frame, tolerance=0.45):
        """
        Reconoce caras en un fotograma.
        :param frame: Fotograma de entrada (imagen BGR).
        :param tolerance: Tolerancia para coincidencia de caras.
        :return: Lista de dicts con nombre y bounding box.
        """
        results = []
        try:
            if frame is None or not hasattr(frame, "shape"):
                self.logger.error("Frame inválido o vacío para reconocimiento facial")
                return results

            rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            face_locations = face_recognition.face_locations(rgb_frame)
            face_encodings = face_recognition.face_encodings(rgb_frame, face_locations)

            for encoding, location in zip(face_encodings, face_locations):
                name = "Desconocido"
                if self.known_faces:
                    distances = face_recognition.face_distance(self.known_faces, encoding)
                    if len(distances) > 0:
                        min_distance = min(distances)
                        if min_distance < tolerance:
                            idx = distances.tolist().index(min_distance)
                            name = self.known_names[idx]
                results.append({"name": name, "location": location})
            return results
        except Exception as e:
            self.logger.error(f"Error en reconocimiento facial: {e}")
            return results

    def draw_faces(self, frame, faces):
        """
        Dibuja los resultados del reconocimiento sobre el frame.
        :param frame: Imagen BGR.
        :param faces: Lista de dicts con 'name' y 'location'.
        :return: Imagen con anotaciones.
        """
        for face in faces:
            top, right, bottom, left = face["location"]
            name = face["name"]
            color = (0, 255, 0) if name != "Desconocido" else (0, 0, 255)
            cv2.rectangle(frame, (left, top), (right, bottom), color, 2)
            cv2.putText(frame, name, (left, top - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.7, color, 2)
        return frame

if __name__ == "__main__":
    import sys

    logging.basicConfig(level=logging.INFO)
    fr = FaceRecognition()
    # Ejemplo: cargar caras conocidas desde un directorio
    known_dir = "data/known_faces"
    if os.path.isdir(known_dir):
        for fname in os.listdir(known_dir):
            if fname.lower().endswith((".jpg", ".png", ".jpeg")):
                name = os.path.splitext(fname)[0]
                fr.add_known_face(os.path.join(known_dir, fname), name)

    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print("No se pudo abrir la cámara.")
        sys.exit(1)

    print("Presiona 'q' para salir.")
    while True:
        ret, frame = cap.read()
        if not ret:
            print("No se pudo capturar frame.")
            break
        faces = fr.recognize_faces(frame)
        frame = fr.draw_faces(frame, faces)
        cv2.imshow("Reconocimiento Facial", frame)
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break
    cap.release()
    cv2.destroyAllWindows()