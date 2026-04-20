"""
Configuración principal de pytest para Prudencio
"""

import pytest
import asyncio
import os
import sys
import tempfile
import shutil
from pathlib import Path
from unittest.mock import Mock, AsyncMock, patch

# Agregar el directorio raíz al path
ROOT_DIR = Path(__file__).parent
sys.path.insert(0, str(ROOT_DIR))
sys.path.insert(0, str(ROOT_DIR / "backend"))

# Configurar variables de entorno para tests
os.environ.update({
    "TESTING": "true",
    "LOG_LEVEL": "DEBUG",
    "CONFIG_FILE": "test_config.json",
    "DATA_DIR": "/tmp/prudencio_test_data",
    "ROBOT_SERIAL_PORT": "/dev/null",
    "MQTT_ENABLED": "false",
    "TTS_ENABLED": "false",
    "CAMERA_ENABLED": "false",
    "AI_ENABLED": "false",
    "ARDUINO_SIMULATION": "true"
})


@pytest.fixture(scope="session")
def event_loop():
    """Crear event loop para tests asyncio."""
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()


@pytest.fixture(scope="session")
def test_data_dir():
    """Directorio temporal para datos de test."""
    temp_dir = tempfile.mkdtemp(prefix="prudencio_test_")
    yield Path(temp_dir)
    shutil.rmtree(temp_dir, ignore_errors=True)


@pytest.fixture(scope="session")
def test_config_file(test_data_dir):
    """Archivo de configuración para tests."""
    config_file = test_data_dir / "test_config.json"
    config_data = {
        "robot": {
            "name": "Prudencio Test",
            "serial_port": "/dev/null",
            "baud_rate": 115200,
            "timeout": 1.0
        },
        "mqtt": {
            "enabled": False,
            "broker": "localhost",
            "port": 1883
        },
        "tts": {
            "enabled": False,
            "engine": "pyttsx3"
        },
        "camera": {
            "enabled": False,
            "device": 0
        },
        "ai": {
            "enabled": False,
            "models_path": str(test_data_dir / "models")
        },
        "paths": {
            "data": str(test_data_dir),
            "logs": str(test_data_dir / "logs"),
            "models": str(test_data_dir / "models")
        }
    }
    
    import json
    with open(config_file, 'w') as f:
        json.dump(config_data, f, indent=2)
    
    yield config_file


@pytest.fixture(autouse=True)
def setup_test_environment(test_config_file, test_data_dir):
    """Configurar el entorno de pruebas."""
    # Crear directorios necesarios
    (test_data_dir / "logs").mkdir(exist_ok=True)
    (test_data_dir / "models").mkdir(exist_ok=True)
    (test_data_dir / "data").mkdir(exist_ok=True)
    
    # Actualizar variables de entorno
    os.environ["CONFIG_FILE"] = str(test_config_file)
    os.environ["DATA_DIR"] = str(test_data_dir)
    
    yield
    
    # Limpiar después del test
    for log_file in (test_data_dir / "logs").glob("*.log"):
        log_file.unlink(missing_ok=True)


@pytest.fixture
def mock_serial():
    """Mock para comunicación serial."""
    with patch('serial.Serial') as mock:
        serial_instance = Mock()
        serial_instance.is_open = True
        serial_instance.read_all.return_value = b''
        serial_instance.readline.return_value = b'OK\n'
        serial_instance.write.return_value = None
        serial_instance.close.return_value = None
        mock.return_value = serial_instance
        yield serial_instance


@pytest.fixture
def mock_gpio():
    """Mock para GPIO (si se usa RPi.GPIO)."""
    with patch.dict(sys.modules, {'RPi': Mock(), 'RPi.GPIO': Mock()}):
        yield Mock()


@pytest.fixture
def mock_opencv():
    """Mock para OpenCV."""
    mock_cv2 = Mock()
    mock_cv2.VideoCapture.return_value = Mock()
    mock_cv2.CAP_PROP_FRAME_WIDTH = 3
    mock_cv2.CAP_PROP_FRAME_HEIGHT = 4
    
    with patch.dict(sys.modules, {'cv2': mock_cv2}):
        yield mock_cv2


@pytest.fixture
def mock_pygame():
    """Mock para pygame (audio)."""
    mock_pygame = Mock()
    mock_pygame.mixer = Mock()
    mock_pygame.mixer.init.return_value = None
    mock_pygame.mixer.quit.return_value = None
    
    with patch.dict(sys.modules, {'pygame': mock_pygame}):
        yield mock_pygame


@pytest.fixture
def mock_pyttsx3():
    """Mock para pyttsx3 (TTS)."""
    mock_engine = Mock()
    mock_engine.say.return_value = None
    mock_engine.runAndWait.return_value = None
    mock_engine.setProperty.return_value = None
    
    mock_pyttsx3 = Mock()
    mock_pyttsx3.init.return_value = mock_engine
    
    with patch.dict(sys.modules, {'pyttsx3': mock_pyttsx3}):
        yield mock_pyttsx3


@pytest.fixture
def mock_mqtt():
    """Mock para cliente MQTT."""
    mock_client = Mock()
    mock_client.connect.return_value = None
    mock_client.disconnect.return_value = None
    mock_client.publish.return_value = Mock(rc=0)
    mock_client.subscribe.return_value = None
    mock_client.loop_start.return_value = None
    mock_client.loop_stop.return_value = None
    
    with patch('paho.mqtt.client.Client', return_value=mock_client):
        yield mock_client


@pytest.fixture
def mock_fastapi_app():
    """Mock para la aplicación FastAPI."""
    from fastapi import FastAPI
    from fastapi.testclient import TestClient
    
    app = FastAPI(title="Prudencio Test API")
    
    @app.get("/health")
    async def health():
        return {"status": "healthy"}
    
    client = TestClient(app)
    yield client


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


@pytest.fixture
def temp_files(test_data_dir):
    """Archivos temporales para tests."""
    files = {
        "config": test_data_dir / "temp_config.json",
        "log": test_data_dir / "temp.log",
        "data": test_data_dir / "temp_data.txt"
    }
    
    # Crear archivos vacíos
    for file_path in files.values():
        file_path.touch()
    
    yield files
    
    # Limpiar archivos
    for file_path in files.values():
        file_path.unlink(missing_ok=True)


# Hooks de pytest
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


def pytest_collection_modifyitems(config, items):
    """Modificar items de la colección de tests."""
    for item in items:
        # Agregar marker 'unit' por defecto si no hay otros markers
        if not any(marker.name in ['integration', 'e2e', 'hardware', 'slow'] 
                  for marker in item.iter_markers()):
            item.add_marker(pytest.mark.unit)
        
        # Agregar skip para tests de hardware si no está disponible
        if item.get_closest_marker("hardware"):
            if not os.environ.get("HARDWARE_AVAILABLE"):
                item.add_marker(pytest.mark.skip(reason="Hardware not available"))


def pytest_sessionstart(session):
    """Ejecutar al inicio de la sesión de tests."""
    print("\n🤖 Iniciando tests de Prudencio...")
    
    # Verificar que estamos en modo test
    assert os.environ.get("TESTING") == "true", "TESTING environment variable not set"


def pytest_sessionfinish(session, exitstatus):
    """Ejecutar al final de la sesión de tests."""
    if exitstatus == 0:
        print("\n✅ Todos los tests pasaron correctamente!")
    else:
        print(f"\n❌ Tests fallaron con código: {exitstatus}")


# Importar fixtures de otros módulos
pytest_plugins = [
    "tests.fixtures.common_fixtures",
    "tests.fixtures.robot_fixtures", 
    "tests.fixtures.api_fixtures"
]
