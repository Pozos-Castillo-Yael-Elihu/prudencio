"""
Configuración simplificada de pytest para tests básicos
"""

import pytest
import os
import tempfile
from pathlib import Path

# Configurar variables de entorno para tests
os.environ.update({
    "TESTING": "true",
    "LOG_LEVEL": "DEBUG",
    "CONFIG_FILE": "test_config.json",
    "DATA_DIR": "/tmp/prudencio_test_data",
})


@pytest.fixture
def test_data_dir():
    """Directorio temporal para datos de test."""
    temp_dir = tempfile.mkdtemp(prefix="prudencio_test_")
    yield Path(temp_dir)
    # Limpiar después
    import shutil
    shutil.rmtree(temp_dir, ignore_errors=True)


@pytest.fixture
def sample_test_data():
    """Datos de ejemplo para tests."""
    return {
        "robot_commands": [
            {"command": "move_forward", "speed": 100},
            {"command": "turn_right", "speed": 80},
            {"command": "stop"}
        ],
        "sensor_readings": {
            "line_sensors": [100, 200, 300, 400, 500],
            "ultrasonic": 25.5,
            "compass": 180,
            "accelerometer": {"x": 0.1, "y": 0.2, "z": 9.8}
        },
        "ai_detections": {
            "faces": [
                {"x": 100, "y": 150, "width": 50, "height": 60, "confidence": 0.95}
            ],
            "objects": [
                {"class": "person", "confidence": 0.87, "bbox": [10, 20, 100, 200]}
            ]
        }
    }


def pytest_configure(config):
    """Configuración inicial de pytest."""
    # Registrar markers personalizados
    markers = [
        "unit: Unit tests",
        "integration: Integration tests", 
        "e2e: End-to-end tests",
        "hardware: Hardware dependent tests",
        "slow: Slow running tests"
    ]
    
    for marker in markers:
        config.addinivalue_line("markers", marker)


def pytest_sessionstart(session):
    """Ejecutar al inicio de la sesión de tests."""
    print("\n🤖 Iniciando tests básicos de Prudencio...")


def pytest_sessionfinish(session, exitstatus):
    """Ejecutar al final de la sesión de tests."""
    if exitstatus == 0:
        print("\n✅ Todos los tests pasaron correctamente!")
    else:
        print(f"\n❌ Tests fallaron con código: {exitstatus}")
