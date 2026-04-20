import cv2
import numpy as np
import tensorflow as tf

class ObjectDetection:
    def __init__(self, model_path, label_map):
        """
        Inicializa el sistema de detección de objetos.
        :param model_path: Ruta al modelo TensorFlow Lite.
        :param label_map: Diccionario de etiquetas {id: nombre}.
        """
        self.interpreter = tf.lite.Interpreter(model_path=model_path)
        self.interpreter.allocate_tensors()
        self.label_map = label_map

    def detect_objects(self, frame, score_threshold=0.5):
        """
        Detecta objetos en un fotograma.
        :param frame: Fotograma de entrada (imagen BGR).
        :param score_threshold: Umbral de confianza para filtrar detecciones.
        :return: Lista de objetos detectados con sus etiquetas y coordenadas.
        """
        try:
            input_details = self.interpreter.get_input_details()
            output_details = self.interpreter.get_output_details()

            # Preprocesar la imagen
            input_shape = input_details[0]['shape']
            resized_frame = cv2.resize(frame, (input_shape[1], input_shape[2]))
            # Normaliza si el modelo lo requiere (ajusta según tu modelo)
            input_data = np.expand_dims(resized_frame, axis=0).astype(np.float32)
            if 'quantization' in input_details[0] and input_details[0]['quantization'] != (0.0, 0):
                # Si el modelo es cuantizado, ajusta el tipo de dato
                input_data = input_data.astype(np.uint8)

            self.interpreter.set_tensor(input_details[0]['index'], input_data)
            self.interpreter.invoke()

            # Obtener resultados
            boxes = self.interpreter.get_tensor(output_details[0]['index'])[0]
            classes = self.interpreter.get_tensor(output_details[1]['index'])[0]
            scores = self.interpreter.get_tensor(output_details[2]['index'])[0]

            results = []
            for i in range(len(scores)):
                if scores[i] > score_threshold:
                    class_id = int(classes[i])
                    label = self.label_map.get(class_id, f"clase_{class_id}")
                    results.append({
                        "label": label,
                        "box": boxes[i].tolist(),
                        "score": float(scores[i])
                    })
            return results
        except Exception as e:
            print(f"[ObjectDetection] Error en la detección: {e}")
            return []