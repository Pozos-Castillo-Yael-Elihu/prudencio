# filepath: backend/__main__.py
"""
Módulo de inicialización para el paquete backend de Prudencio.

- Permite importar el entrypoint principal (`main_entrypoint`) desde otros módulos.
- Si se ejecuta como script (`python -m backend`), lanza el backend de forma robusta.
- Incluye manejo de errores detallado para facilitar el diagnóstico de problemas de arranque.
"""

import sys

try:
    # Importación explícita del entrypoint principal del backend
    from .main import main_entrypoint
except ImportError as e:
    # Error crítico: no se pudo importar el entrypoint principal
    print(f"[ERROR] No se pudo importar 'main_entrypoint' desde backend.main: {e}", file=sys.stderr)
    sys.exit(1)
except Exception as exc:
    # Cualquier otro error durante la importación
    print(f"[ERROR] Excepción inesperada al importar backend.main: {exc}", file=sys.stderr)
    import traceback
    traceback.print_exc()
    sys.exit(2)

def run_backend():
    """
    Ejecuta el entrypoint principal del backend Prudencio.
    Maneja errores y muestra trazas detalladas en caso de fallo.
    """
    try:
        main_entrypoint()
    except Exception as exc:
        print(f"[ERROR] Excepción inesperada al ejecutar el backend: {exc}", file=sys.stderr)
        import traceback
        traceback.print_exc()
        sys.exit(3)

if __name__ == "__main__":
    # Si se ejecuta como script, lanza el backend con manejo robusto de errores
    run_backend()