import psutil
from utils.logger import log

def monitor_resources():
    """Monitorea el uso de recursos del sistema."""
    cpu_usage = psutil.cpu_percent(interval=1)
    memory = psutil.virtual_memory()
    log(f"Uso de CPU: {cpu_usage}%, Memoria: {memory.percent}%")