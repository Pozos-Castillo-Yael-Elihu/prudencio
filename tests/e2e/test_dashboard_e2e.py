import httpx
import pytest

BASE_URL = "http://localhost:8000"

@pytest.mark.asyncio
async def test_dashboard_status_endpoint():
    async with httpx.AsyncClient(base_url=BASE_URL) as client:
        response = await client.get("/system-status")
        assert response.status_code == 200
        data = response.json()
        assert "cpu" in data
        assert "memory" in data
        assert "disk" in data

@pytest.mark.asyncio
async def test_api_docs_accessible():
    async with httpx.AsyncClient(base_url=BASE_URL) as client:
        response = await client.get("/api/docs")
        assert response.status_code == 200
        assert "Swagger UI" in response.text or "<title>Swagger UI" in response.text