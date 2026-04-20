import pytest
from playwright.sync_api import sync_playwright

def test_dashboard_status():
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()
        page.goto("http://localhost:8000/frontend/index.html")
        # Espera a que se cargue el dashboard y verifica elementos clave
        page.wait_for_selector("#cpu")
        cpu = page.inner_text("#cpu")
        memory = page.inner_text("#memory")
        disk = page.inner_text("#disk")
        assert cpu != "-"
        assert memory != "-"
        assert disk != "-"
        browser.close()