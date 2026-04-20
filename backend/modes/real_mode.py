import os
import asyncio
from backend.robot_controller import RobotController
from backend.tts_handler import shutdown_tts
from backend.utils.logger import log_error, debug_print

# Instancia global de PrudencioIA para evitar múltiples conexiones a la cámara (solo simulado)
_camera_instance = None

def get_real_robot_controller():
    """
    Inicializa y retorna el controlador del robot para hardware real.
    """
    return RobotController()

def setup_real_modes(robot_controller):
    """
    Inicializa los modos de navegación para hardware real.
    """
    from src.navegacion.automatico.automatic_mode import AutomaticMode, AutomaticModeError
    from src.navegacion.demostracion.demo_mode import DemoMode, DemoModeError
    automatic_mode = AutomaticMode(robot_controller)
    demo_mode = DemoMode(robot_controller)
    return automatic_mode, demo_mode

def shutdown_event(robot_controller=None):
    """
    Evento de apagado para liberar recursos y detener el robot de forma segura.
    """
    debug_print("Evento de apagado recibido. Deteniendo robot y liberando recursos...")
    try:
        if robot_controller and hasattr(robot_controller, "stop"):
            if asyncio.iscoroutinefunction(robot_controller.stop):
                loop = asyncio.get_event_loop()
                if loop.is_running():
                    asyncio.ensure_future(robot_controller.stop())
                else:
                    loop.run_until_complete(robot_controller.stop())
            else:
                robot_controller.stop()
    except Exception as e:
        log_error("Error al detener el robot durante el apagado", e)
    try:
        # Liberar recursos de TTS si aplica
        shutdown_tts()
    except Exception as e:
        log_error("Error al liberar recursos de TTS", e)
    try:
        # Liberar recursos de cámara si aplica
        global _camera_instance
        if _camera_instance and hasattr(_camera_instance, "release"):
            _camera_instance.release()
            debug_print("Cámara liberada correctamente.")
    except Exception as e:
        log_error("Error al liberar recursos de cámara", e)
    debug_print("Apagado limpio completado.")

def handle_signal(sig, frame, robot_controller=None):
    """
    Maneja señales del sistema para apagado limpio.
    """
    debug_print(f"Señal recibida: {sig}. Iniciando apagado limpio...")
    shutdown_event(robot_controller)
    os._exit(0)