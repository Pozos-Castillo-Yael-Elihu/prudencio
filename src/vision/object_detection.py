import cv2
import numpy as np
import tensorflow as tf
import logging
import os

class ObjectDetection:
    """
    Sistema robusto de detección de objetos usando TensorFlow Lite.
    """

    def __init__(self, model_path, label_map, logger=None):
        """
        Inicializa el sistema de detección de objetos.
        :param model_path: Ruta al modelo TensorFlow Lite.
        :param label_map: Diccionario de etiquetas {id: nombre}.
        :param logger: Logger opcional.
        """
        self.logger = logger or logging.getLogger("ObjectDetection")
        if not self.logger.handlers:
            handler = logging.StreamHandler()
            formatter = logging.Formatter('[%(levelname)s] %(message)s')
            handler.setFormatter(formatter)
            self.logger.addHandler(handler)
        self.logger.setLevel(logging.INFO)

        if not os.path.isfile(model_path):
            self.logger.error(f"Modelo no encontrado: {model_path}")
            raise FileNotFoundError(f"Modelo no encontrado: {model_path}")

        try:
            self.interpreter = tf.lite.Interpreter(model_path=model_path)
            self.interpreter.allocate_tensors()
            self.label_map = label_map
            self.input_details = self.interpreter.get_input_details()
            self.output_details = self.interpreter.get_output_details()
            self.logger.info(f"Modelo cargado correctamente: {model_path}")
        except Exception as e:
            self.logger.error(f"Error al cargar el modelo TFLite: {e}")
            raise

    def detect_objects(self, frame, conf_threshold=0.5):
        """
        Detecta objetos en un fotograma.
        :param frame: Fotograma de entrada (imagen BGR).
        :param conf_threshold: Umbral de confianza.
        :return: Lista de objetos detectados con sus etiquetas, score y coordenadas.
        """
        results = []
        try:
            if frame is None or not hasattr(frame, "shape"):
                self.logger.error("Frame inválido o vacío para detección de objetos")
                return results

            input_shape = self.input_details[0]['shape']
            h_in, w_in = input_shape[1], input_shape[2]
            resized_frame = cv2.resize(frame, (w_in, h_in))
            input_data = np.expand_dims(resized_frame, axis=0).astype(np.float32)

            # Normalización si el modelo lo requiere
            if 'quantization' in self.input_details[0] and self.input_details[0]['quantization'][0] > 0:
                scale, zero_point = self.input_details[0]['quantization']
                input_data = (input_data / scale + zero_point).astype(np.uint8)

            self.interpreter.set_tensor(self.input_details[0]['index'], input_data)
            self.interpreter.invoke()

            boxes = self.interpreter.get_tensor(self.output_details[0]['index'])[0]
            classes = self.interpreter.get_tensor(self.output_details[1]['index'])[0]
            scores = self.interpreter.get_tensor(self.output_details[2]['index'])[0]

            h_orig, w_orig = frame.shape[:2]
            for i in range(len(scores)):
                if scores[i] > conf_threshold:
                    class_id = int(classes[i])
                    label = self.label_map.get(class_id, f"clase_{class_id}")
                    box = boxes[i]
                    # box: [ymin, xmin, ymax, xmax] normalizado
                    ymin, xmin, ymax, xmax = box
                    x1, y1 = int(xmin * w_orig), int(ymin * h_orig)
                    x2, y2 = int(xmax * w_orig), int(ymax * h_orig)
                    results.append({
                        "label": label,
                        "score": float(scores[i]),
                        "box": [x1, y1, x2, y2]
                    })
            return results
        except Exception as e:
            self.logger.error(f"Error en la detección de objetos: {e}")
            return results

    def draw_detections(self, frame, detections):
        """
        Dibuja los resultados de la detección sobre el frame.
        :param frame: Imagen BGR.
        :param detections: Lista de dicts con 'label', 'score', 'box'.
        :return: Imagen con anotaciones.
        """
        for det in detections:
            x1, y1, x2, y2 = det["box"]
            label = det["label"]
            score = det["score"]
            color = (0, 255, 0)
            cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)
            text = f"{label}: {score:.2f}"
            cv2.putText(frame, text, (x1, y1 - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)
        return frame

if __name__ == "__main__":
    import sys

    logging.basicConfig(level=logging.INFO)
    # Ejemplo de uso rápido
    model_path = "models/model.tflite"
    label_map = {0: "objeto"}
    detector = ObjectDetection(model_path, label_map)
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
        detections = detector.detect_objects(frame)
        frame = detector.draw_detections(frame, detections)
        cv2.imshow("Object Detection", frame)
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break
    cap.release()
    cv2.destroyAllWindows()