from backend.utils.logger import get_logger, configure_from_config

def test_get_logger_returns_logger():
    logger = get_logger("test_logger")
    assert logger is not None
    logger.info("Logger de prueba funcionando correctamente.")

def test_configure_from_config_runs():
    # Debe ejecutarse sin lanzar excepción (usa configuración por defecto)
    try:
        configure_from_config()
    except Exception as e:
        assert False, f"configure_from_config lanzó una excepción: {e}"