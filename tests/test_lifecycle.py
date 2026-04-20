import pytest
import asyncio
from backend.main import startup_event, shutdown_event

@pytest.mark.asyncio
async def test_startup_event_runs():
    # No debe lanzar excepción
    try:
        await startup_event()
    except Exception as e:
        pytest.fail(f"startup_event lanzó una excepción: {e}")

@pytest.mark.asyncio
async def test_shutdown_event_runs():
    # No debe lanzar excepción
    try:
        await shutdown_event()
    except Exception as e:
        pytest.fail(f"shutdown_event lanzó una excepción: {e}")