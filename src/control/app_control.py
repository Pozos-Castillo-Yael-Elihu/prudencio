from src.control.motor_control import MotorControl
from src.control.servo_control import ServoControl
from src.control.pid_controller import PIDController
from utils.logger import log

class AppControl:
    def __init__(self, motor_driver, servo_pin):
        """
        Inicializa el control principal de la aplicación.
        :param motor_driver: Objeto para controlar los motores.
        :param servo_pin: Pin GPIO conectado al servomotor.
        """
        self.motor_control = MotorControl(motor_driver)
        self.servo_control = ServoControl(servo_pin)
        self.pid_controller = PIDController(kp=1.0, ki=0.1, kd=0.05)

    def move_robot(self, speed, angle):
        """
        Mueve el robot con una velocidad y un ángulo específicos.
        :param speed: Velocidad del motor (0-100).
        :param angle: Ángulo del servomotor (0-180).
        """
        try:
            log(f"Moviendo el robot con velocidad {speed} y ángulo {angle}")
            self.motor_control.move_forward(speed)
            self.servo_control.set_angle(angle)
        except Exception as e:
            log(f"Error al mover el robot: {e}", level="error")

    def stop_robot(self):
        """
        Detiene el robot.
        """
        try:
            log("Deteniendo el robot")
            self.motor_control.stop()
            self.servo_control.stop()
        except Exception as e:
            log(f"Error al detener el robot: {e}", level="error")