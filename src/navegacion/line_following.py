import logging

class LineFollowingError(Exception):
    """Excepción personalizada para errores en el seguidor de líneas."""
    pass

class LineFollower:
    def __init__(self, sensor_data, motor_control):
        """
        Inicializa el seguidor de líneas.
        :param sensor_data: Función que devuelve datos de sensores de línea.
        :param motor_control: Objeto para controlar los motores.
        """
        if not callable(sensor_data):
            raise LineFollowingError("sensor_data debe ser una función que retorne los datos de los sensores.")
        if not hasattr(motor_control, "move_forward") or not hasattr(motor_control, "turn_left") or not hasattr(motor_control, "turn_right") or not hasattr(motor_control, "stop"):
            raise LineFollowingError("motor_control debe implementar los métodos move_forward, turn_left, turn_right y stop.")
        self.sensor_data = sensor_data
        self.motor_control = motor_control

    def follow_line(self):
        """
        Sigue una línea basada en los datos de los sensores.
        """
        try:
            sensors = self.sensor_data()  # [izquierda, centro, derecha]
            if not isinstance(sensors, (list, tuple)) or len(sensors) != 3:
                raise LineFollowingError("Los sensores deben ser una lista/tupla de 3 valores [izquierda, centro, derecha].")

            # Normaliza los valores a 0 o 1
            sensors = [1 if int(v) else 0 for v in sensors]

            if sensors == [0, 1, 0]:  # Línea recta
                self.motor_control.move_forward(50)
            elif sensors == [1, 1, 0] or sensors == [1, 0, 0]:  # Curva a la derecha
                self.motor_control.turn_right(30)
            elif sensors == [0, 1, 1] or sensors == [0, 0, 1]:  # Curva a la izquierda
                self.motor_control.turn_left(30)
            else:  # Línea perdida
                self.motor_control.stop()
                logging.warning(f"Línea perdida: sensores={sensors}")
        except Exception as e:
            logging.error(f"Error en follow_line: {e}")
            try:
                self.motor_control.stop()
            except Exception:
                pass
            raise LineFollowingError(f"Error en follow_line: {e}")

    def get_status(self):
        """
        Devuelve el estado actual de los sensores y la acción sugerida.
        :return: dict con sensores y acción recomendada.
        """
        try:
            sensors = self.sensor_data()
            if not isinstance(sensors, (list, tuple)) or len(sensors) != 3:
                raise LineFollowingError("Los sensores deben ser una lista/tupla de 3 valores [izquierda, centro, derecha].")
            sensors = [1 if int(v) else 0 for v in sensors]
            if sensors == [0, 1, 0]:
                action = "forward"
            elif sensors == [1, 1, 0] or sensors == [1, 0, 0]:
                action = "right"
            elif sensors == [0, 1, 1] or sensors == [0, 0, 1]:
                action = "left"
            else:
                action = "stop"
            return {
                "sensors": {
                    "left": sensors[0],
                    "center": sensors[1],
                    "right": sensors[2]
                },
                "action": action
            }
        except Exception as e:
            logging.error(f"get_status: {e}")
            return {
                "sensors": None,
                "action": "stop",
                "error": str(e)
            }