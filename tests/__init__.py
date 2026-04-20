"""
Prudencio Test Suite

Este módulo contiene todas las pruebas del proyecto Prudencio.
Incluye tests unitarios, de integración y end-to-end.

Estructura de tests:
- test_*.py: Tests unitarios básicos
- integration/: Tests de integración entre componentes
- e2e/: Tests end-to-end completos
- hardware/: Tests específicos de hardware
- fixtures/: Datos de prueba y fixtures compartidos

Para ejecutar todos los tests:
    pytest

Para ejecutar tests específicos:
    pytest tests/test_main.py
    pytest tests/integration/
    pytest -m "not slow"

Para generar reporte de cobertura:
    pytest --cov=backend --cov-report=html
"""

import os
import sys
from pathlib import Path

# Agregar el directorio raíz al path para imports
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

# Configuración de pytest
pytest_plugins = [
    "tests.fixtures.common_fixtures",
    "tests.fixtures.robot_fixtures", 
    "tests.fixtures.api_fixtures"
]

# Configuración de logging para tests
import logging
logging.getLogger("backend").setLevel(logging.WARNING)
logging.getLogger("uvicorn").setLevel(logging.WARNING)

# Variables de entorno para tests
os.environ.setdefault("PRUDENCIO_SIM", "true")
os.environ.setdefault("LOG_LEVEL", "WARNING")
os.environ.setdefault("DEBUG", "false")