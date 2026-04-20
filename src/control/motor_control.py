from utils.logger import log

class MotorControl:
    def __init__(self, motor_driver):
        """
        Inicializa el controlador de motores.
        :param motor_driver: Objeto que controla el hardware del motor.
        """
        self.motor_driver = motor_driver

    def move_forward(self, speed):
        """
        Mueve el vehículo hacia adelante.
        :param speed: Velocidad del motor (0-100).
        """
        try:
            speed = max(0, min(100, speed))
            log(f"Moviendo hacia adelante con velocidad {speed}")
            self.motor_driver.set_speed(speed)
        except Exception as e:
            log(f"Error al mover adelante: {e}", level="error")

    def move_backward(self, speed):
        """
        Mueve el vehículo hacia atrás.
        :param speed: Velocidad del motor (0-100).
        """
        try:
            speed = max(0, min(100, speed))
            log(f"Moviendo hacia atrás con velocidad {speed}")
            self.motor_driver.set_speed(-speed)
        except Exception as e:
            log(f"Error al mover atrás: {e}", level="error")

    def stop(self):
        """
        Detiene el vehículo.
        """
        try:
            log("Deteniendo el vehículo")
            self.motor_driver.set_speed(0)
        except Exception as e:
            log(f"Error al detener el vehículo: {e}", level="error")