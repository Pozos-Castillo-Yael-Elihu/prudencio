from fastapi import FastAPI
import psutil

app = FastAPI()

@app.get("/status")
def get_status():
    """Devuelve el estado del sistema."""
    return {
        "cpu_usage": psutil.cpu_percent(),
        "memory_usage": psutil.virtual_memory().percent,
        "disk_usage": psutil.disk_usage("/").percent
    }