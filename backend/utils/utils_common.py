from utils.logger import log

def handle_exception(exc_type, exc_value, exc_traceback):
    """Manejador global de excepciones."""
    if issubclass(exc_type, KeyboardInterrupt):
        # Permitir que Ctrl+C termine el programa
        return
    log(f"Excepción no manejada: {exc_value}", level="error")

# Configurar el manejador global
import sys
sys.excepthook = handle_exception