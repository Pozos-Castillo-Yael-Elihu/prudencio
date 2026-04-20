import cv2
import face_recognition

class FaceRecognition:
    def __init__(self):
        """
        Inicializa el sistema de reconocimiento facial.
        """
        self.known_faces = []
        self.known_names = []

    def add_known_face(self, image_path, name):
        """
        Agrega una o varias caras conocidas al sistema desde una imagen.
        :param image_path: Ruta de la imagen de la cara.
        :param name: Nombre asociado a la(s) cara(s).
        """
        try:
            image = face_recognition.load_image_file(image_path)
            encodings = face_recognition.face_encodings(image)
            if not encodings:
                print(f"[FaceRecognition] No se detectaron caras en {image_path}")
                return False
            for encoding in encodings:
                self.known_faces.append(encoding)
                self.known_names.append(name)
            return True
        except Exception as e:
            print(f"[FaceRecognition] Error al agregar cara: {e}")
            return False

    def recognize_faces(self, frame):
        """
        Reconoce caras en un fotograma.
        :param frame: Fotograma de entrada (imagen BGR).
        :return: Lista de nombres reconocidos.
        """
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        face_locations = face_recognition.face_locations(rgb_frame)
        face_encodings = face_recognition.face_encodings(rgb_frame, face_locations)

        names = []
        for encoding in face_encodings:
            matches = face_recognition.compare_faces(self.known_faces, encoding)
            name = "Desconocido"
            # Si hay varias coincidencias, toma la primera
            if True in matches:
                match_indexes = [i for i, matched in enumerate(matches) if matched]
                # Puedes mejorar usando la distancia más baja
                if match_indexes:
                    name = self.known_names[match_indexes[0]]
            names.append(name)
        return names