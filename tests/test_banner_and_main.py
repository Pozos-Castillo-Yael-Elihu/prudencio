import pytest
from backend.main import print_banner

def test_print_banner_runs(capsys):
    # Debe imprimir el banner sin lanzar excepción
    try:
        print_banner()
        out, err = capsys.readouterr()
        assert "Prudencio" in out or "Prudencio" in err
    except Exception as e:
        pytest.fail(f"print_banner lanzó una excepción: {e}")

def test_main_entrypoint_importable():
    # Verifica que el entrypoint principal es importable y no lanza errores al importar
    try:
        import backend.main
    except Exception as e:
        pytest.fail(f"El entrypoint principal no es importable: {e}")