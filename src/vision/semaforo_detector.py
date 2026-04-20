import cv2
import numpy as np
import logging

class SemaforoDetectorError(Exception):
    pass

class SemaforoDetector:
    """
    Detector robusto de semáforos y su color (rojo, amarillo, verde) en imágenes.
    Utiliza segmentación por color en HSV y heurísticas geométricas.
    """

    def __init__(self, debug=False):
        self.debug = debug
        self.logger = logging.getLogger("SemaforoDetector")
        if not self.logger.handlers:
            handler = logging.StreamHandler()
            formatter = logging.Formatter('[%(levelname)s] %(message)s')
            handler.setFormatter(formatter)
            self.logger.addHandler(handler)
        self.logger.setLevel(logging.DEBUG if debug else logging.INFO)

    def detectar(self, frame):
        """
        Detecta el color del semáforo en el frame dado.
        Retorna: {"color": "rojo"/"amarillo"/"verde"/"desconocido", "bbox": (x, y, w, h) o None}
        """
        try:
            if frame is None or not hasattr(frame, "shape"):
                raise SemaforoDetectorError("Frame inválido o vacío")

            # Redimensionar para acelerar procesamiento
            h, w = frame.shape[:2]
            scale = 400.0 / max(h, w)
            if scale < 1.0:
                frame = cv2.resize(frame, (int(w * scale), int(h * scale)))

            hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)

            # Rangos HSV para cada color (ajustados para robustez)
            color_ranges = {
                "rojo": [
                    ((0, 70, 80), (10, 255, 255)),
                    ((160, 70, 80), (180, 255, 255))
                ],
                "amarillo": [((15, 80, 80), (35, 255, 255))],
                "verde": [((36, 70, 80), (90, 255, 255))]
            }

            detecciones = {}
            for color, ranges in color_ranges.items():
                mask = None
                for lower, upper in ranges:
                    m = cv2.inRange(hsv, np.array(lower), np.array(upper))
                    mask = m if mask is None else cv2.bitwise_or(mask, m)
                # Filtrar ruido
                mask = cv2.medianBlur(mask, 7)
                mask = cv2.dilate(mask, np.ones((5, 5), np.uint8), iterations=2)
                # Buscar contornos
                contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
                max_area = 0
                best_bbox = None
                for cnt in contours:
                    area = cv2.contourArea(cnt)
                    if area < 80:  # Ignora manchas pequeñas
                        continue
                    x, y, w, h = cv2.boundingRect(cnt)
                    aspect = h / float(w) if w > 0 else 0
                    # Heurística: semáforo suele ser vertical y no muy ancho
                    if 1.0 < aspect < 5.5 and w > 8 and h > 15:
                        if area > max_area:
                            max_area = area
                            best_bbox = (x, y, w, h)
                if best_bbox:
                    detecciones[color] = (max_area, best_bbox)
                    if self.debug:
                        self.logger.debug(f"Detectado {color} en {best_bbox} (área={max_area})")

            # Selecciona el color con mayor área detectada
            if not detecciones:
                return {"color": "desconocido", "bbox": None}

            color_detectado = max(detecciones.items(), key=lambda x: x[1][0])[0]
            bbox = detecciones[color_detectado][1]
            return {"color": color_detectado, "bbox": bbox}

        except Exception as e:
            self.logger.error(f"Error en la detección de semáforo: {e}")
            return {"color": "desconocido", "bbox": None, "error": str(e)}

    def draw_detection(self, frame, detection):
        """
        Dibuja la detección sobre el frame.
        """
        if detection and detection.get("bbox"):
            x, y, w, h = detection["bbox"]
            color_map = {"rojo": (0, 0, 255), "amarillo": (0, 255, 255), "verde": (0, 255, 0)}
            color = color_map.get(detection["color"], (255, 255, 255))
            cv2.rectangle(frame, (x, y), (x + w, y + h), color, 2)
            cv2.putText(frame, detection["color"], (x, y - 8), cv2.FONT_HERSHEY_SIMPLEX, 0.7, color, 2)
        return frame

    def respetar_semaforo(self, detection):
        """
        Lógica de tráfico: decide acción según color detectado.
        Retorna: "parar", "precaucion", "avanzar", "desconocido"
        """
        color = detection.get("color", "desconocido")
        if color == "rojo":
            return "parar"
        elif color == "amarillo":
            return "precaucion"
        elif color == "verde":
            return "avanzar"
        else:
            return "desconocido"

# Ejemplo de uso
if __name__ == "__main__":
    import sys
    import time

    detector = SemaforoDetector(debug=True)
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
        detection = detector.detectar(frame)
        action = detector.respetar_semaforo(detection)
        frame = detector.draw_detection(frame, detection)
        cv2.putText(frame, f"Accion: {action}", (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)
        cv2.imshow("Semaforo Detector", frame)
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

    cap.release()
    cv2.destroyAllWindows()