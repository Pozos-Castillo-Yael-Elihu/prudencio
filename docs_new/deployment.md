# Despliegue de Prudencio con Docker

Esta guía describe cómo desplegar el sistema Prudencio usando Docker y Docker Compose para un entorno reproducible, portable y fácil de administrar. Incluye detalles sobre la configuración de volúmenes, variables de entorno, persistencia, buenas prácticas y comandos útiles para administración y monitoreo.

---

## Requisitos

- **Docker** 20.10+ y **Docker Compose** 1.29+ instalados.
- Acceso a los siguientes puertos:
  - **8000**: Backend FastAPI (API y frontend)
  - **1883**: MQTT Broker (opcional, solo si usas MQTT)
  - **5000**: Video streaming (opcional, si usas ESP32-CAM o similar)
- Permisos para montar volúmenes locales si deseas persistencia de logs, configuración y modelos.
- Recomendado: Familiaridad básica con Docker y administración de contenedores.

---

## Estructura de Archivos Relacionados

- [`Dockerfile`](../Dockerfile): Define la imagen Docker del backend (FastAPI, controladores, IA).
- [`docker-compose.yml`](../docker-compose.yml): Orquesta servicios, volúmenes y variables de entorno.
- [`config/`](../config/): Configuración global y de hardware, montada como volumen.
- [`logs/`](../logs/): Logs de ejecución y errores, montados como volumen.
- [`models/`](../models/): Modelos de IA, puede montarse para persistencia o personalización.
- [`.env`](../.env): Variables de entorno para configuración rápida.

---

## Pasos de Despliegue

1. **Clona el repositorio:**
   ```bash
   git clone https://github.com/usuario/prudencio.git
   cd prudencio
   ```

2. **Construye la imagen Docker del backend:**
   ```bash
   docker build -t prudencio-backend -f Dockerfile .
   ```

3. **(Opcional) Levanta servicios con Docker Compose:**
   ```bash
   docker-compose up -d
   ```
   Esto levantará el backend y cualquier servicio adicional definido en [`docker-compose.yml`](../docker-compose.yml) (por ejemplo, un broker MQTT, Prometheus, etc.).

4. **Accede al sistema:**
   - **Backend/API:** [http://localhost:8000/api/docs](http://localhost:8000/api/docs)
   - **Frontend:** [http://localhost:8000/frontend/index.html](http://localhost:8000/frontend/index.html)

---

## Variables de Entorno

Puedes personalizar el despliegue usando variables de entorno, ya sea en [`docker-compose.yml`](../docker-compose.yml) o en [`.env`](../.env):

- `CONFIG_PATH`: Ruta al archivo de configuración (por defecto: `/app/config/config.json`)
- `PORT`: Puerto de escucha del backend (por defecto: 8000)
- `PRUDENCIO_SIM`: `true` para modo simulación, `false` para hardware real
- `LOG_LEVEL`: Nivel de log para el backend (`info`, `debug`, `warning`, etc.)
- `SENTRY_DSN`: DSN para monitoreo de errores con Sentry (opcional)
- `TZ`: Zona horaria del contenedor (ejemplo: `America/Mexico_City`)

**Ejemplo de uso en `docker-compose.yml`:**
```yaml
services:
  backend:
    image: prudencio-backend
    environment:
      - CONFIG_PATH=/app/config/config.json
      - PRUDENCIO_SIM=true
      - TZ=America/Mexico_City
    ports:
      - "8000:8000"
    volumes:
      - ./config:/app/config
      - ./logs:/app/logs
      - ./models:/app/models
```

---

## Persistencia y Volúmenes

- **Configuración:**  
  Monta la carpeta [`config/`](../config/) como volumen para que los cambios en configuración persistan.
- **Logs:**  
  Monta la carpeta [`logs/`](../logs/) para conservar los registros entre reinicios del contenedor.
- **Modelos y datos:**  
  Si usas modelos personalizados o datos de entrenamiento, monta también [`models/`](../models/) y/o [`data/`](../data/).

---

## Notas y Buenas Prácticas

- Para producción, elimina `reload=True` en el arranque de Uvicorn para evitar reinicios innecesarios.
- Puedes agregar servicios adicionales (por ejemplo, un broker MQTT, base de datos, Prometheus, Grafana) en [`docker-compose.yml`](../docker-compose.yml).
- Si necesitas acceso a dispositivos físicos (ej. puertos serie para Arduino), agrega la opción `devices` en el servicio correspondiente:
  ```yaml
  devices:
    - "/dev/ttyUSB0:/dev/ttyUSB0"
  ```
- Revisa los logs del contenedor con:
  ```bash
  docker logs -f <nombre_del_contenedor>
  ```
- Para actualizar la imagen, reconstruye con `docker build` y reinicia los servicios.
- Consulta la [Guía de Arquitectura](architecture.md) para entender la integración de cada servicio.

---

## Ejemplo de Comandos Útiles

- **Ver contenedores activos:**
  ```bash
  docker ps
  ```
- **Detener todos los servicios:**
  ```bash
  docker-compose down
  ```
- **Reiniciar solo el backend:**
  ```bash
  docker-compose restart backend
  ```
- **Acceder a una terminal dentro del contenedor:**
  ```bash
  docker exec -it <nombre_del_contenedor> /bin/bash
  ```
- **Ver logs en tiempo real:**
  ```bash
  tail -f logs/debug.log
  ```

---

## Integración con Otros Servicios

- **MQTT Broker:**  
  Puedes agregar un servicio de broker MQTT (ejemplo: Eclipse Mosquitto) en `docker-compose.yml` para integración IoT.
- **Prometheus y Grafana:**  
  Añade servicios para monitoreo y visualización de métricas expuestas por el backend en `/metrics`.
- **Base de datos:**  
  Si necesitas persistencia avanzada, puedes añadir un servicio de base de datos (ejemplo: PostgreSQL).

---

## Resolución de Problemas

- Si el backend no arranca, revisa los logs en `logs/debug.log` y `logs/errorctl.txt`.
- Verifica permisos de carpetas montadas y variables de entorno.
- Si usas hardware físico, asegúrate de mapear correctamente los dispositivos en Docker.
- Consulta la [Guía de Uso](usage_guide.md) y la [Guía de Instalación](setup_guide.md) para más detalles.

---

## Recursos

- [Documentación oficial de Docker](https://docs.docker.com/)
- [Documentación de Docker Compose](https://docs.docker.com/compose/)
- [Guía de Arquitectura](architecture.md)
- [Guía de Instalación](setup_guide.md)
- [Guía de Uso](usage_guide.md)

---