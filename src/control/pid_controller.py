class PIDController:
    """
    Controlador PID simple.
    """
    def __init__(self, kp, ki, kd):
        """
        Inicializa el controlador PID.
        :param kp: Ganancia proporcional.
        :param ki: Ganancia integral.
        :param kd: Ganancia derivativa.
        """
        self.kp = kp
        self.ki = ki
        self.kd = kd
        self.prev_error = 0
        self.integral = 0

    def compute(self, setpoint, current_value):
        """
        Calcula la señal de control basada en el error.
        :param setpoint: Valor objetivo.
        :param current_value: Valor actual.
        :return: Señal de control.
        """
        error = setpoint - current_value
        self.integral += error
        derivative = error - self.prev_error
        self.prev_error = error
        return self.kp * error + self.ki * self.integral + self.kd * derivative