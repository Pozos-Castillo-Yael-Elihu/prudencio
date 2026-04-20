import RPi.GPIO as GPIO
from utils.logger import log

class ServoControl:
    def __init__(self, pin):
        """
        Inicializa el control del servomotor.
        :param pin: Pin GPIO conectado al servomotor.
        """
        self.pin = pin
        GPIO.setmode(GPIO.BCM)
        GPIO.setup(self.pin, GPIO.OUT)
        self.pwm = GPIO.PWM(self.pin, 50)  # Frecuencia de 50 Hz
        self.pwm.start(0)

    def set_angle(self, angle):
        """
        Establece el ángulo del servomotor.
        :param angle: Ángulo en grados (0-180).
        """
        try:
            angle = max(0, min(180, angle))
            duty_cycle = 2 + (angle / 18)
            log(f"Estableciendo ángulo del servomotor a {angle} grados")
            self.pwm.ChangeDutyCycle(duty_cycle)
        except Exception as e:
            log(f"Error al establecer ángulo del servo: {e}", level="error")

    def stop(self):
        """
        Detiene el servomotor.
        """
        try:
            log("Deteniendo el servomotor")
            self.pwm.stop()
            GPIO.cleanup()
        except Exception as e:
            log(f"Error al detener el servomotor: {e}", level="error")