"""
Tests básicos de verificación del framework (sin dependencias externas)
"""

import os
import sys
import tempfile
import json
from pathlib import Path


class TestBasicFramework:
    """Tests básicos que no requieren dependencias externas."""
    
    def test_environment_setup(self):
        """Test que verifica la configuración del entorno."""
        assert os.environ.get("TESTING") == "true"
        assert os.environ.get("LOG_LEVEL") == "DEBUG"
    
    def test_python_version(self):
        """Test que verifica la versión de Python."""
        assert sys.version_info >= (3, 7), "Requiere Python 3.7 o superior"
    
    def test_path_configuration(self):
        """Test que verifica la configuración de paths."""
        current_dir = Path(__file__).parent.parent  # Directorio raíz del proyecto
        assert current_dir.exists()
        
        # Verificar estructura básica del proyecto
        assert (current_dir / "backend").exists()
        assert (current_dir / "frontend").exists()
        assert (current_dir / "tests").exists()
    
    def test_temp_directory_creation(self):
        """Test que verifica la creación de directorios temporales."""
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir)
            assert temp_path.exists()
            
            # Crear estructura de prueba
            test_file = temp_path / "test.json"
            test_data = {"test": True, "value": 42}
            
            with open(test_file, 'w') as f:
                json.dump(test_data, f)
            
            assert test_file.exists()
            
            # Leer y verificar
            with open(test_file) as f:
                loaded_data = json.load(f)
            
            assert loaded_data == test_data
    
    def test_environment_variables(self):
        """Test de variables de entorno específicas."""
        required_env_vars = [
            "TESTING",
            "LOG_LEVEL", 
            "CONFIG_FILE",
            "DATA_DIR"
        ]
        
        for var in required_env_vars:
            assert var in os.environ, f"Variable de entorno {var} no está configurada"
    
    def test_json_operations(self):
        """Test de operaciones JSON básicas."""
        test_data = {
            "robot": {
                "name": "Prudencio Test",
                "status": "ready"
            },
            "commands": ["forward", "backward", "left", "right", "stop"],
            "sensors": {
                "ultrasonic": 25.5,
                "line": [100, 200, 300]
            }
        }
        
        # Serializar y deserializar
        json_str = json.dumps(test_data, indent=2)
        assert isinstance(json_str, str)
        
        parsed_data = json.loads(json_str)
        assert parsed_data == test_data
        assert parsed_data["robot"]["name"] == "Prudencio Test"
        assert len(parsed_data["commands"]) == 5
    
    def test_file_operations(self):
        """Test de operaciones de archivos."""
        with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.txt') as f:
            test_content = "Test content for Prudencio\nLine 2\nLine 3"
            f.write(test_content)
            temp_file = f.name
        
        try:
            # Leer archivo
            with open(temp_file, 'r') as f:
                content = f.read()
            
            assert content == test_content
            
            # Verificar líneas
            with open(temp_file, 'r') as f:
                lines = f.readlines()
            
            assert len(lines) == 3
            assert lines[0].strip() == "Test content for Prudencio"
            
        finally:
            # Limpiar
            os.unlink(temp_file)
    
    def test_list_operations(self):
        """Test de operaciones con listas."""
        test_list = [1, 2, 3, 4, 5]
        
        # Operaciones básicas
        assert len(test_list) == 5
        assert test_list[0] == 1
        assert test_list[-1] == 5
        
        # Filtros
        even_numbers = [x for x in test_list if x % 2 == 0]
        assert even_numbers == [2, 4]
        
        # Map
        doubled = [x * 2 for x in test_list]
        assert doubled == [2, 4, 6, 8, 10]
    
    def test_dict_operations(self):
        """Test de operaciones con diccionarios."""
        robot_config = {
            "name": "Prudencio",
            "version": "1.0",
            "features": ["movement", "vision", "audio"],
            "settings": {
                "speed": 100,
                "timeout": 5.0
            }
        }
        
        # Acceso a datos
        assert robot_config["name"] == "Prudencio"
        assert len(robot_config["features"]) == 3
        assert robot_config["settings"]["speed"] == 100
        
        # Modificaciones
        robot_config["status"] = "active"
        assert "status" in robot_config
        
        # Iteración
        keys = list(robot_config.keys())
        assert "name" in keys
        assert "settings" in keys


class TestStringOperations:
    """Tests de operaciones con strings."""
    
    def test_string_formatting(self):
        """Test de formateo de strings."""
        robot_name = "Prudencio"
        status = "ready"
        
        # f-strings
        message = f"Robot {robot_name} is {status}"
        assert message == "Robot Prudencio is ready"
        
        # format()
        template = "Robot {} is {}"
        formatted = template.format(robot_name, status)
        assert formatted == "Robot Prudencio is ready"
        
        # %
        old_style = "Robot %s is %s" % (robot_name, status)
        assert old_style == "Robot Prudencio is ready"
    
    def test_string_methods(self):
        """Test de métodos de strings."""
        test_string = "  Hello Prudencio World  "
        
        assert test_string.strip() == "Hello Prudencio World"
        assert test_string.lower().strip() == "hello prudencio world"
        assert test_string.upper().strip() == "HELLO PRUDENCIO WORLD"
        
        words = test_string.strip().split()
        assert words == ["Hello", "Prudencio", "World"]
        
        joined = "-".join(words)
        assert joined == "Hello-Prudencio-World"
    
    def test_string_validation(self):
        """Test de validación de strings."""
        commands = ["FORWARD", "BACKWARD", "LEFT", "RIGHT", "STOP"]
        
        # Verificar comandos
        for command in commands:
            assert isinstance(command, str)
            assert command.isalpha()
            assert command.isupper()
        
        # Validar formato
        test_command = "MOVE_FORWARD"
        assert "_" in test_command
        parts = test_command.split("_")
        assert len(parts) == 2
        assert parts[0] == "MOVE"
        assert parts[1] == "FORWARD"


class TestMathOperations:
    """Tests de operaciones matemáticas."""
    
    def test_basic_math(self):
        """Test de matemáticas básicas."""
        # Operaciones con enteros
        assert 2 + 3 == 5
        assert 10 - 4 == 6
        assert 6 * 7 == 42
        assert 15 / 3 == 5.0
        assert 17 // 5 == 3  # División entera
        assert 17 % 5 == 2   # Módulo
        
        # Operaciones con flotantes
        assert abs(-3.14 - (-3.14)) < 0.001
        assert round(3.14159, 2) == 3.14
    
    def test_range_operations(self):
        """Test de operaciones con rangos."""
        # Range básico
        numbers = list(range(5))
        assert numbers == [0, 1, 2, 3, 4]
        
        # Range con inicio y fin
        numbers = list(range(2, 8))
        assert numbers == [2, 3, 4, 5, 6, 7]
        
        # Range con paso
        even_numbers = list(range(0, 10, 2))
        assert even_numbers == [0, 2, 4, 6, 8]
    
    def test_sensor_calculations(self):
        """Test de cálculos típicos para sensores."""
        # Simulación de lecturas de sensores de línea
        line_sensors = [100, 200, 800, 200, 100]
        
        # Encontrar sensor con máxima lectura
        max_value = max(line_sensors)
        max_index = line_sensors.index(max_value)
        
        assert max_value == 800
        assert max_index == 2  # Sensor central
        
        # Calcular promedio
        average = sum(line_sensors) / len(line_sensors)
        assert average == 280.0
        
        # Normalizar valores (0-100)
        max_reading = 1000
        normalized = [(reading / max_reading) * 100 for reading in line_sensors]
        expected = [10.0, 20.0, 80.0, 20.0, 10.0]
        
        for actual, exp in zip(normalized, expected):
            assert abs(actual - exp) < 0.001


if __name__ == "__main__":
    # Ejecutar tests manualmente si no hay pytest disponible
    import unittest
    
    # Crear clases que hereden de unittest.TestCase
    class TestBasicFrameworkUnitTest(unittest.TestCase, TestBasicFramework):
        pass
    
    class TestStringOperationsUnitTest(unittest.TestCase, TestStringOperations):
        pass
    
    class TestMathOperationsUnitTest(unittest.TestCase, TestMathOperations):
        pass
    
    # Ejecutar tests
    unittest.main(verbosity=2, exit=False)
    
    print("\n✅ Tests básicos completados!")
