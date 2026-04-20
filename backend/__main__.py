"""
Punto de entrada para ejecutar el backend Prudencio como módulo (python -m backend).
Se encarga de lanzar el backend correctamente, con manejo robusto de errores y logs.
"""

import sys

def main():
    try:
        # Importación diferida para evitar problemas de rutas relativas
        from .main import main_entrypoint
        
        # Ejecuta el entrypoint principal del backend, sys.argv se pasa implícitamente
        main_entrypoint()
    except ImportError as e:
        # Error crítico: no se pudo importar el módulo principal
        print(f"[ERROR] No se pudo importar 'main_entrypoint' desde backend.main: {e}", file=sys.stderr)
        sys.exit(1)
    except Exception as exc:
        # Cualquier otro error durante la ejecución del backend
        print(f"[ERROR] Excepción inesperada al iniciar el backend: {exc}", file=sys.stderr)
        import traceback
        traceback.print_exc()
        sys.exit(2)

if __name__ == "__main__":
    # Solo ejecuta si es el proceso principal
    main()