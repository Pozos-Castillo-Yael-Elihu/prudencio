import pytest
import asyncio
from backend.main import main_async

@pytest.mark.asyncio
async def test_main_async_script_runs_and_shutdown(monkeypatch):
    # Simula KeyboardInterrupt después de un ciclo
    sleep_calls = []

    async def fake_sleep(seconds):
        sleep_calls.append(seconds)
        raise KeyboardInterrupt()

    monkeypatch.setattr("asyncio.sleep", fake_sleep)
    # No debe lanzar excepción, debe ejecutar startup y shutdown
    try:
        await main_async()
    except Exception as e:
        pytest.fail(f"main_async lanzó una excepción inesperada: {e}")
    assert sleep_calls, "main_async no llamó a asyncio.sleep"