# Guía de Uso de Prudencio

Esta guía describe en profundidad cómo utilizar todas las funcionalidades del sistema Prudencio, tanto desde el frontend como mediante la API. Incluye rutas de archivos relevantes, opciones de personalización, ejemplos y buenas prácticas para sacar el máximo provecho al sistema.

---

## 1. Control del Robot

### Acceso al Panel de Control

- **Frontend web:**  
  Abre [`frontend/index.html`](../frontend/index.html) directamente o accede vía backend en [http://localhost:8000/frontend/index.html](http://localhost:8000/frontend/index.html).
- **Archivo principal:**  
  [`frontend/app.js`](../frontend/app.js) y [`frontend/control.js`](../frontend/control.js) gestionan la lógica de control y comunicación con la API.

### Opciones de Control

- **Botones de dirección:**  
  Permiten mover el robot adelante, atrás, izquierda, derecha y detenerlo.  
  Puedes personalizar los comandos en [`frontend/control.js`](../frontend/control.js), función `sendCommand`.
- **Control de velocidad:**  
  Ajusta la velocidad del robot con el control deslizante. El valor se envía como parámetro en el comando.
- **Modos de operación:**  
  Cambia entre modo manual, automático y demostración desde el dashboard (ver sección "Modos de Navegación").
- **Estado en tiempo real:**  
  El frontend muestra batería, conexión, pose, modo y otros datos en la sección de estado.  
  La obtención de datos se realiza vía `/api/v1/system/status` y `/api/v1/robot/status`.

### Personalización

- **Agregar nuevos comandos:**  
  Modifica [`frontend/control.js`](../frontend/control.js) y el backend en [`backend/main.py`](../backend/main.py) para soportar nuevos comandos.
- **Cambiar layout o controles:**  
  Edita [`frontend/index.html`](../frontend/index.html) y [`frontend/control.html`](../frontend/control.html).

---

## 2. Comandos de Voz

### Uso

- Haz clic en el botón de comando de voz en el frontend.
- Habla claramente el comando deseado.
- El sistema reconoce y ejecuta comandos válidos (mover, detener, girar, cambiar de modo, etc.).

### Personalización y Extensión

- **Archivo relevante:**  
  [`frontend/app.js`](../frontend/app.js) y [`frontend/control.js`](../frontend/control.js) gestionan la captura y envío de comandos de voz.
- **Agregar nuevos comandos de voz:**  
  Modifica la lógica de reconocimiento en el frontend y asegúrate de que el backend acepte el nuevo comando en [`backend/main.py`](../backend/main.py).

---

## 3. Texto a Voz (TTS)

### Uso

- Escribe el texto en el área correspondiente del frontend y pulsa "Hablar".
- El robot reproducirá el mensaje usando su sistema de TTS.

### Personalización

- **Backend:**  
  El procesamiento de TTS se realiza en [`backend/tts_handler.py`](../backend/tts_handler.py).
- **Cambiar motor de TTS:**  
  Puedes modificar o reemplazar el motor de TTS en ese archivo para usar otro sistema (por ejemplo, Google TTS, espeak, etc.).
- **Ajustar idioma o voz:**  
  Edita los parámetros en [`backend/tts_handler.py`](../backend/tts_handler.py) según la documentación del motor de TTS elegido.

---

## 4. Monitoreo del Sistema

### Visualización

- Consulta el estado de CPU, memoria y disco en tiempo real desde el dashboard del frontend.
- Si hay errores, aparecerán banners de advertencia en la interfaz.

### API de Monitoreo

- **Endpoint:**  
  `/api/v1/system/status` (ver ejemplo más abajo).
- **Archivo backend:**  
  Implementado en [`backend/main.py`](../backend/main.py).

### Personalización

- **Agregar nuevas métricas:**  
  Modifica la función correspondiente en [`backend/main.py`](../backend/main.py) para exponer más información.
- **Frontend:**  
  Edita [`frontend/app.js`](../frontend/app.js) para mostrar nuevas métricas.

---

## 5. Transmisión de Video

### Visualización

- Visualiza la transmisión en vivo desde la ESP32-CAM o cámara compatible en la sección de video del frontend.
- El video puede ser accedido desde el frontend o directamente desde la IP de la cámara.

### Configuración

- **Archivo de configuración:**  
  Ajusta la IP de la cámara en [`config/config.json`](../config/config.json) bajo la clave correspondiente.
- **Backend:**  
  El streaming puede ser gestionado por [`backend/video_stream.py`](../backend/video_stream.py) si se requiere procesamiento adicional.

### Personalización

- **Agregar soporte para nuevas cámaras:**  
  Modifica [`backend/video_stream.py`](../backend/video_stream.py) para integrar nuevos protocolos o fuentes de video.

---

## 6. Modos de Navegación y Demostración

### Modos Disponibles

- **Manual:**  
  Control total desde el frontend.
- **Automático:**  
  El robot navega de forma autónoma usando sensores y visión.  
  Algoritmo en [`src/navegacion/automatico.py`](../src/navegacion/automatico.py).
- **Demostración:**  
  Ejecuta secuencias predefinidas para presentaciones.  
  Algoritmo en [`src/navegacion/demostracion.py`](../src/navegacion/demostracion.py).

### Activación y Personalización

- Cambia de modo desde el dashboard o vía API.
- Puedes modificar los algoritmos de navegación en los archivos mencionados.
- Para agregar nuevos modos, crea un archivo en [`src/navegacion/`](../src/navegacion/) y expón el endpoint correspondiente en [`backend/main.py`](../backend/main.py).

---

## 7. Inteligencia Artificial (IA)

### Funcionalidades

- **Reconocimiento facial:**  
  Implementado en [`models/face_recognition_model.py`](../models/face_recognition_model.py).
- **Detección de objetos:**  
  Implementado en [`models/object_detection_model.py`](../models/object_detection_model.py).
- **Reconocimiento de emociones:**  
  Implementado en [`models/emotion_recognition_model.py`](../models/emotion_recognition_model.py).

### Personalización

- **Agregar nuevos modelos:**  
  Añade archivos en [`models/`](../models/) siguiendo la interfaz estándar (`detect(frame)`).
- **Configurar parámetros de IA:**  
  Edita [`config/config.json`](../config/config.json) para ajustar umbrales, rutas de modelos, etc.

---

## 8. Resolución de Problemas Avanzada

### Logs estructurados

- Si activas la variable de entorno `LOG_JSON=true`, los logs se generarán en formato JSON, facilitando su análisis con herramientas como ELK o Datadog.
- Los logs se encuentran en [`logs/debug.log`](../logs/debug.log) y [`logs/errorctl.txt`](../logs/errorctl.txt).

### Métricas Prometheus

- Accede a `/metrics` en el backend para ver métricas en tiempo real.
- La métrica `prudencio_commands_executed_total` indica cuántos comandos ha ejecutado el robot, segmentados por tipo.

### Errores frecuentes

- **`ModuleNotFoundError: No module named 'httpx'`**  
  Solución: `pip install httpx`
- **`ModuleNotFoundError: No module named 'cv2'`**  
  Solución: `pip install opencv-python`
- **`Robot controller not available`**  
  Verifica la conexión física y la configuración del puerto serie en [`config/config.json`](../config/config.json).

### Debugging en producción

- Consulta los logs en tiempo real con:
  ```bash
  tail -f logs/debug.log
  ```
- Para errores críticos, revisa [`logs/errorctl.txt`](../logs/errorctl.txt).

### Reporte de errores

- Si encuentras un bug, adjunta el fragmento relevante del log y la salida de `/metrics` en tu reporte.

---

## 9. Personalización y Extensión

- **Frontend:**  
  Modifica [`frontend/index.html`](../frontend/index.html), [`frontend/control.html`](../frontend/control.html), [`frontend/app.js`](../frontend/app.js) y [`frontend/control.js`](../frontend/control.js) para cambiar la interfaz, agregar controles o nuevas vistas.
- **Backend:**  
  Agrega endpoints o lógica en [`backend/main.py`](../backend/main.py), controladores en [`backend/robot_controller.py`](../backend/robot_controller.py) o simuladores en [`backend/robot_controller_sim.py`](../backend/robot_controller_sim.py).
- **Arduino:**  
  Modifica [`arduino/main.ino`](../arduino/main.ino) y módulos relacionados para cambiar la lógica de bajo nivel.
- **Configuración:**  
  Ajusta [`config/config.json`](../config/config.json) para puertos, IPs, parámetros de IA, rutas de logs y datos.
- **Pruebas:**  
  Añade o ejecuta pruebas en [`tests/`](../tests/).

---

## 10. Recursos

- [Guía de Instalación](setup_guide.md)
- [Guía de Arquitectura](architecture.md)
- [Despliegue con Docker](deployment.md)
- [README general](README.md)

---

## 11. Ejemplos de uso de la API

### Enviar un comando de movimiento

Ver endpoint en [Swagger UI](http://localhost:8000/api/docs#/Robot%20Control/send_command_api_v1_robot_command_post)

**Request:**
```http
POST /api/v1/robot/command
Content-Type: application/json

{
    "command": "move_forward",
    "parameters": {"speed": 60}
}
```

**Respuesta:**
```json
{
    "@type": "ActuatorCommand",
    "commandType": "move_forward",
    "parameters": {"speed": 60},
    "issuedBy": "User",
    "issuedAt": "2024-05-01T12:00:00Z",
    "status": "success",
    "message": "Command move_forward executed successfully",
    "command_id": "cmd_...",
    "timestamp": "2024-05-01T12:00:00Z"
}
```

---

### Activar modo automático

**Request:**
```http
POST /api/v1/robot/mode/automatic
Content-Type: application/json

{
    "active": true
}
```

**Respuesta:**
```json
{
    "status": "ok",
    "message": "Modo automático activado"
}
```

---

### Obtener estado del sistema

**Request:**
```http
GET /api/v1/system/status
```

**Respuesta:**
```json
{
    "@type": "ieee1872:SystemState",
    "cpu_usage": 12.5,
    "memory_usage": 43.2,
    "disk_usage": 60.1,
    "uptime_seconds": 12345.6,
    "hostname": "raspberrypi",
    "version": "1.0.0",
    "python_version": "3.11.3",
    "observedAt": "2024-05-01T12:00:00Z"
}
```

---

### Consultar estado de la IA

**Request:**
```http
GET /api/v1/ia/status
```

**Respuesta:**
```json
{
    "faces": [
        {"name": "Juan", "box": [120, 80, 60, 60]}
    ],
    "obstacles": [
        {"box": [200, 250, 80, 40], "label": "obstacle", "score": 0.99}
    ],
    "emotions": [
        {"emotion": "Feliz", "box": [120, 80, 60, 60]}
    ],
    "extra": "Detectadas 1 cara, 1 obstáculo"
}
```

---

### Más endpoints y ejemplos

- Consulta la documentación interactiva en [Swagger UI](http://localhost:8000/api/docs) y [ReDoc](http://localhost:8000/api/redoc) para ver todos los endpoints disponibles, sus parámetros y respuestas.
- Para agregar nuevos endpoints, modifica [`backend/main.py`](../backend/main.py) y sigue la estructura de los controladores existentes.

---