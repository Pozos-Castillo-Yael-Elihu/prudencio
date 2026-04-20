import psutil
import time
import threading

# Contador global de comandos ejecutados (protegido por lock para concurrencia)
prudencio_commands_executed_total = 0
_commands_lock = threading.Lock()

def increment_commands_executed(count=1):
    """Incrementa el contador global de comandos ejecutados."""
    global prudencio_commands_executed_total
    with _commands_lock:
        prudencio_commands_executed_total += count

def get_metrics():
    """
    Devuelve métricas en formato Prometheus.
    Incluye uso de CPU, memoria, disco, uptime y comandos ejecutados.
    Maneja errores para evitar que una métrica falle todo el endpoint.
    """
    lines = []
    # CPU usage
    try:
        cpu = psutil.cpu_percent()
    except Exception:
        cpu = -1
    lines.append("# HELP prudencio_cpu_usage Porcentaje de uso de CPU")
    lines.append("# TYPE prudencio_cpu_usage gauge")
    lines.append(f"prudencio_cpu_usage {cpu}")

    # Memory usage
    try:
        mem = psutil.virtual_memory().percent
    except Exception:
        mem = -1
    lines.append("# HELP prudencio_memory_usage Porcentaje de uso de memoria RAM")
    lines.append("# TYPE prudencio_memory_usage gauge")
    lines.append(f"prudencio_memory_usage {mem}")

    # Disk usage
    try:
        disk = psutil.disk_usage('/').percent
    except Exception:
        disk = -1
    lines.append("# HELP prudencio_disk_usage Porcentaje de uso de disco")
    lines.append("# TYPE prudencio_disk_usage gauge")
    lines.append(f"prudencio_disk_usage {disk}")

    # Uptime
    try:
        uptime = int(time.time() - psutil.boot_time())
    except Exception:
        uptime = -1
    lines.append("# HELP prudencio_uptime_seconds Tiempo desde el arranque del sistema (segundos)")
    lines.append("# TYPE prudencio_uptime_seconds counter")
    lines.append(f"prudencio_uptime_seconds {uptime}")

    # Timestamp
    lines.append("# HELP prudencio_metrics_timestamp Timestamp de generación de métricas")
    lines.append("# TYPE prudencio_metrics_timestamp gauge")
    lines.append(f"prudencio_metrics_timestamp {int(time.time())}")

    # Commands executed
    try:
        with _commands_lock:
            commands = prudencio_commands_executed_total
    except Exception:
        commands = -1
    lines.append("# HELP prudencio_commands_executed_total Total de comandos ejecutados por el robot")
    lines.append("# TYPE prudencio_commands_executed_total counter")
    lines.append(f"prudencio_commands_executed_total {commands}")

    return "\n".join(lines) + "\n"