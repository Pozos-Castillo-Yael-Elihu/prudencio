from backend.config import load_config, get_config
from backend.utils.logger import get_logger

def test_load_config():
    config = load_config()
    assert config is not None
    # Verifica que algunos campos clave existan
    assert hasattr(config, "mqtt")
    assert hasattr(config, "robot")
    assert hasattr(config, "debug")

def test_get_config_singleton():
    config1 = get_config()
    config2 = get_config()
    assert config1 is config2  # Debe ser singleton

def test_logger_initialization():
    logger = get_logger("test_logger")
    assert logger is not None
    logger.info("Logger de prueba funcionando correctamente.")