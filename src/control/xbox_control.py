import pygame
import time
from backend.robot_controller import RobotController  # Asegúrate de que este archivo exista y maneje los motores

class XboxController:
    """
    Controlador para manejar un robot usando un control de Xbox One S.
    """
    def __init__(self):
        pygame.init()
        pygame.joystick.init()
        if pygame.joystick.get_count() == 0:
            raise RuntimeError("No se detectó ningún joystick. Conecta el control de Xbox One S.")
        self.joystick = pygame.joystick.Joystick(0)
        self.joystick.init()
        self.robot = RobotController()

    def get_axis(self, axis):
        """
        Obtiene el valor de un eje del joystick.
        :param axis: Índice del eje.
        :return: Valor flotante entre -1 y 1.
        """
        value = self.joystick.get_axis(axis)
        return round(value, 2)  # Redondear para evitar ruido

    def get_button(self, button):
        """
        Obtiene el estado de un botón.
        :param button: Índice del botón.
        :return: True si está presionado, False si no.
        """
        return self.joystick.get_button(button)

    def control_loop(self):
        """
        Bucle principal de control del robot usando el control de Xbox.
        """
        print("Iniciando control con Xbox One S...")
        try:
            while True:
                pygame.event.pump()

                # Ejes del joystick
                left_stick_y = self.get_axis(1)  # Eje vertical del stick izquierdo
                right_stick_x = self.get_axis(3)  # Eje horizontal del stick derecho

                # Botones
                a_button = self.get_button(0)  # Botón A
                b_button = self.get_button(1)  # Botón B

                # Control del movimiento
                if abs(left_stick_y) > 0.1:  # Movimiento hacia adelante/atrás
                    self.robot.move_forward(left_stick_y)
                elif abs(right_stick_x) > 0.1:  # Giro
                    self.robot.turn(right_stick_x)
                else:
                    self.robot.stop()

                # Acciones adicionales
                if a_button:
                    print("Botón A presionado: Activando modo autónomo")
                    self.robot.activate_autonomous_mode()
                if b_button:
                    print("Botón B presionado: Deteniendo robot")
                    self.robot.stop()

                time.sleep(0.1)  # Reducir la carga del bucle
        except KeyboardInterrupt:
            print("Control terminado por el usuario.")
            self.robot.stop()
        except Exception as e:
            print(f"Error en el control de Xbox: {e}")
            self.robot.stop()