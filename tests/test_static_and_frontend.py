from fastapi.testclient import TestClient
from backend.main import app

client = TestClient(app)

def test_root_redirects_to_frontend():
    response = client.get("/", allow_redirects=False)
    # Debe redirigir a /frontend/index.html
    assert response.status_code in (302, 307)
    assert response.headers["location"].endswith("/frontend/index.html")

def test_frontend_index_served():
    response = client.get("/frontend/index.html")
    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]
    assert "<!DOCTYPE html" in response.text

def test_static_logo_served():
    # Si tienes un logo en /static/logo.png, prueba que se sirva correctamente
    response = client.get("/static/logo.png")
    # Puede ser 200 o 404 si el archivo no existe, pero nunca debe lanzar error 500
    assert response.status_code in (200, 404)