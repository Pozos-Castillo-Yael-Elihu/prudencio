FROM python:3.11-slim

WORKDIR /app

# Instala dependencias del sistema necesarias para OpenCV, audio, etc.
RUN apt-get update && apt-get install -y \
    build-essential ffmpeg libopencv-dev libasound2-dev libgl1 libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/*

# Copia requirements y código
COPY requirements/requirements.txt requirements/dev.txt ./requirements/
RUN pip install --upgrade pip && pip install -r requirements/requirements.txt

# Copia el resto del código del proyecto
COPY . .

# Crear usuario no-root para ejecutar la app de forma más segura
RUN useradd -m -u 1000 appuser && \
    chown -R appuser:appuser /app
USER appuser

# Expone el puerto del backend (debe coincidir con config/config.json y docker-compose.yml)
EXPOSE 8000

# Comando de arranque (puedes cambiar --workers según tus necesidades)
CMD ["uvicorn", "backend.main:app", "--host", "0.0.0.0", "--port", "8000", "--log-level", "info"]

# Healthcheck simple para contenedor
HEALTHCHECK --interval=30s --timeout=5s --retries=3 CMD wget -qO- http://localhost:8000/health || exit 1