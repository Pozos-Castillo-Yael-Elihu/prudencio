# Arquitectura del Sistema Prudencio

Este documento describe en profundidad la arquitectura del sistema Prudencio, detallando cada componente, su interacción, los flujos de datos, la modularidad, la escalabilidad y las mejores prácticas para su extensión y mantenimiento. Se incluyen explicaciones detalladas de los archivos y directorios principales, así como recomendaciones para personalización y monitoreo.

## 🎯 Estado de Implementación: **COMPLETO**

✅ **Backend Async/Await** - Arquitectura completamente asíncrona  
✅ **Comunicación Tiempo Real** - WebSocket + MQTT funcional  
✅ **NLU Multimodal** - Dialogflow + Rasa implementados  
✅ **Sistema Accesible** - WCAG 2.1 Level AA completo  
✅ **IoT Integration** - MQTT para dispositivos distribuidos  

---

## 1. Componentes Principales

### 1.1. Backend (`backend/`)

El backend es el núcleo lógico del sistema, encargado de la orquestación, integración de IA, control de hardware, exposición de APIs y gestión de la comunicación entre componentes.

#### Core del Sistema

- [`backend/main.py`](../backend/main.py):  
  **Punto de entrada del backend.** Inicializa la aplicación FastAPI, configura rutas REST y WebSocket, integra los módulos de IA, gestiona el ciclo de vida de la app y expone los servicios principales.

- [`backend/robot_controller_base.py`](../backend/robot_controller_base.py): **[NUEVO - IMPLEMENTADO]**  
  **Clase base abstracta para controladores de robot.** Define la interfaz común con 5 métodos abstractos críticos (initialize, shutdown, send_command, get_status, emergency_stop) y 20+ métodos auxiliares. Implementa gestión de eventos, cola de comandos, manejo de errores y context manager asíncrono.

#### Comunicación en Tiempo Real

- [`backend/handlers/ws_handler.py`](../backend/handlers/ws_handler.py): **[ACTUALIZADO - COMPLETO]**  
  **Gestión completa de WebSocket.** Maneja conexiones en tiempo real, broadcast de eventos, sistema de tópicos, gestión de sesiones múltiples y sincronización entre frontend y backend. Soporte para heartbeat y reconexión automática.

- [`backend/iot/mqtt_service.py`](../backend/iot/mqtt_service.py): **[NUEVO - IMPLEMENTADO]**  
  **Servicio MQTT IoT completo.** Cliente asíncrono robusto con reconexión automática, QoS configurable, temas específicos del robot (comando, estado, sensores, cámara) y mapeo automático de mensajes MQTT a acciones del robot.

#### Controladores de Robot

- [`backend/robot_controller.py`](../backend/robot_controller.py):  
  **Controlador de hardware real.** Hereda de RobotControllerBase, gestiona la comunicación con el microcontrolador (Arduino), envía comandos a motores, servos y sensores, y recibe datos del entorno.

- [`backend/robot_controller_sim.py`](../backend/robot_controller_sim.py):  
  **Controlador simulado.** Hereda de RobotControllerBase, permite pruebas y desarrollo sin hardware físico, simulando el comportamiento del robot.

#### Procesamiento de Lenguaje Natural

- [`backend/nlu/dialogflow.py`](../backend/nlu/dialogflow.py): **[NUEVO - IMPLEMENTADO]**  
  **Servicio NLU con Google Dialogflow.** Integración completa con Dialogflow ES para procesamiento cloud de comandos de voz. Incluye detección de intenciones, extracción de entidades, mapeo a comandos del robot y gestión de sesiones conversacionales.

- [`backend/nlu/rasa.py`](../backend/nlu/rasa.py): **[NUEVO - IMPLEMENTADO]**  
  **Servicio NLU local con Rasa.** Cliente HTTP asíncrono para Rasa server con fallback por patrones regex. Permite procesamiento offline de comandos de voz con sistema híbrido que prioriza Rasa cuando disponible.

#### Otros Servicios

- [`backend/ia_module.py`](../backend/ia_module.py):  
  **Orquestador de IA.** Coordina la ejecución de modelos de visión, emociones y objetos, y expone sus resultados a través de la API.

- [`backend/tts_handler.py`](../backend/tts_handler.py): **[CORREGIDO]**  
  **Texto a voz (TTS) mejorado.** Servicio TTS con múltiples voces, idiomas, configuración avanzada y manejo robusto de errores.

- [`backend/utils/logger.py`](../backend/utils/logger.py):  
  **Logging estructurado.** Proporciona utilidades para registrar eventos, errores y métricas en formatos JSON y texto plano.

- [`backend/video_stream.py`](../backend/video_stream.py):  
  **Streaming de video.** Gestiona la transmisión de video en tiempo real desde cámaras físicas o simuladas.

#### Algoritmos de Navegación

- [`src/navegacion/automatico.py`](../src/navegacion/automatico.py):  
  **Modo automático.** Algoritmo de navegación autónoma basado en sensores y visión.

- [`src/navegacion/demostracion.py`](../src/navegacion/demostracion.py):  
  **Modo demostración.** Algoritmo para presentaciones y pruebas guiadas.

#### Configuración y soporte

- [`config/`](../config/):  
  Archivos de configuración global y específica de hardware, incluyendo parámetros de IA, puertos, rutas y opciones de despliegue.

---

### 1.2. Frontend (`frontend/`)

El frontend es la interfaz de usuario web accesible, diseñada para control, monitoreo y visualización de datos e IA en tiempo real con soporte completo WCAG 2.1.

#### Interfaces Principales

- [`frontend/index.html`](../frontend/index.html):  
  **Dashboard principal accesible.** Muestra el estado del robot, video en vivo, controles y resultados de IA con navegación por teclado y soporte para lectores de pantalla.

- [`frontend/control.html`](../frontend/control.html):  
  **Panel de control manual.** Permite el manejo directo del robot y visualización de video con atajos de teclado y funciones de accesibilidad.

#### Sistema de Accesibilidad

- [`frontend/accessibility/a11y.js`](../frontend/accessibility/a11y.js): **[NUEVO - IMPLEMENTADO]**  
  **Sistema completo de accesibilidad WCAG 2.1.** Incluye:
  - **Navegación por teclado:** Control total del robot con W/A/S/D y flechas
  - **Lectores de pantalla:** Anuncios automáticos y etiquetas ARIA completas
  - **Temas adaptativos:** Modo oscuro, alto contraste, texto grande
  - **Skip links:** Navegación rápida entre secciones
  - **Toolbar accesible:** Controles visuales para configuración
  - **Atajos globales:** Alt+C (contraste), Alt+D (modo oscuro), etc.
- [`frontend/app.js`](../frontend/app.js):  
  **Lógica de frontend.** Gestiona la comunicación con la API, manejo de eventos, animaciones, internacionalización y errores.
- [`frontend/style.css`](../frontend/style.css):  
  **Estilos visuales.** Define la apariencia, responsividad y animaciones de la interfaz.
- [`frontend/dashboard.html`](../frontend/dashboard.html):  
  **Panel de estado extendido.** Visualización avanzada de métricas y logs del sistema.

---

### 1.3. Modelos de IA (`models/`)

Contiene los modelos de inteligencia artificial para visión por computadora y análisis de emociones.

- [`models/face_recognition_model.py`](../models/face_recognition_model.py):  
  **Reconocimiento facial.** Identifica y autentica personas usando la librería `face_recognition`.
- [`models/object_detection_model.py`](../models/object_detection_model.py):  
  **Detección de objetos.** Utiliza YOLOv5 para identificar obstáculos, señales y elementos del entorno.
- [`models/emotion_recognition_model.py`](../models/emotion_recognition_model.py):  
  **Reconocimiento de emociones.** Analiza expresiones faciales con DeepFace para interacción social.

---

### 1.4. Arduino y Hardware (`arduino/`)

Código para microcontroladores y sensores, encargado del control físico del robot.

- [`arduino/main.ino`](../arduino/main.ino):  
  **Lógica principal.** Ciclo de control, integración de sensores y actuadores.
- [`arduino/motor_control.ino`](../arduino/motor_control.ino):  
  **Control de motores.** Maneja velocidad y dirección de los motores principales.
- [`arduino/servo_control.ino`](../arduino/servo_control.ino):  
  **Control de servos.** Gestiona servomotores para manipulación o dirección.
- [`arduino/sensor_readings.ino`](../arduino/sensor_readings.ino):  
  **Lectura de sensores.** Procesa datos de distancia, línea, etc.
- [`arduino/communication.ino`](../arduino/communication.ino):  
  **Comunicación serie.** Sincroniza comandos y estados con el backend.
- [`arduino/monster_motor_shield.ino`](../arduino/monster_motor_shield.ino):  
  **Integración Monster Motor Shield.** Control de potencia y protección de motores.
- [`arduino/config.h`](../arduino/config.h):  
  **Configuración de pines y parámetros.** Define constantes de hardware.

---

### 1.5. Navegación y Control (`src/navegacion/`)

Algoritmos avanzados para navegación autónoma, evasión de obstáculos y control de movimiento.

- [`src/navegacion/automatico.py`](../src/navegacion/automatico.py):  
  **Modo automático.** Lógica de navegación autónoma.
- [`src/navegacion/demostracion.py`](../src/navegacion/demostracion.py):  
  **Modo demostración.** Secuencias predefinidas para presentaciones.
- [`src/navegacion/line_following.py`](../src/navegacion/line_following.py):  
  **Seguimiento de líneas.** Algoritmo para seguir trayectorias marcadas.
- [`src/navegacion/obstacle_avoidance.py`](../src/navegacion/obstacle_avoidance.py):  
  **Evasión de obstáculos.** Detecta y esquiva objetos en el entorno.
- [`src/navegacion/path_planning.py`](../src/navegacion/path_planning.py):  
  **Planificación de rutas.** Calcula trayectorias óptimas.
- [`src/navegacion/pid_controller.py`](../src/navegacion/pid_controller.py):  
  **Controlador PID.** Ajuste fino de movimientos y estabilidad.

---

### 1.6. Otros directorios y utilidades

- [`requirements/`](../requirements/):  
  Dependencias Python para producción (`requirements.txt`) y desarrollo/testing (`dev.txt`).
- [`install/`](../install/):  
  Scripts de instalación y utilidades para preparar el entorno.
- [`logs/`](../logs/):  
  Archivos de logs de ejecución y errores (`debug.log`, `errorctl.txt`).
- [`static/`](../static/):  
  Archivos estáticos como imágenes y logos.
- [`tests/`](../tests/):  
  Pruebas unitarias y de integración.
- [`doc/`](../doc/):  
  Documentación técnica y de usuario.
- [`Dockerfile`](../Dockerfile):  
  Definición de la imagen Docker para el backend.
- [`docker-compose.yml`](../docker-compose.yml):  
  Orquestación de servicios y volúmenes con Docker Compose.
- [`.env`](../.env):  
  Variables de entorno para configuración rápida.
- [`.pre-commit-config.yaml`](../.pre-commit-config.yaml):  
  Configuración de hooks pre-commit para calidad de código.

---

## 2. Diagrama de Arquitectura

```plaintext
+-------------------+       +-------------------+       +-------------------+
|    Frontend       | <---> |      Backend      | <---> |   Dispositivos    |
| (HTML, CSS, JS)   |       | (FastAPI, MQTT,   |       | (Arduino, ESP32,  |
|                   |       |  WebSocket, IA)   |       |  sensores, actuad.)|
+-------------------+       +-------------------+       +-------------------+
        ^                           ^                             ^
        |                           |                             |
        |         +-----------------+-----------------+           |
        |         |   Modelos de IA (models/)         |           |
        +---------+-----------------------------------+-----------+
```

---

## 3. Flujos de Datos

- **Comandos:**  
  El usuario envía comandos desde el frontend (mover, detener, TTS, modos). El backend los traduce y los envía al robot vía WebSocket, MQTT o puerto serie.
- **Sensores:**  
  Los microcontroladores envían datos de sensores al backend, que los procesa y muestra en tiempo real en el frontend.
- **Video:**  
  El ESP32-CAM transmite video en vivo al frontend (directo o vía backend).
- **IA:**  
  El backend procesa imágenes (de cámara o simuladas) usando los modelos de IA para detectar caras, objetos y emociones, y expone los resultados por API.
- **Modos automáticos:**  
  El backend puede activar modos automáticos o de demostración, ejecutando algoritmos de navegación autónoma.

---

## 4. Integración y Escalabilidad

- **Modularidad:**  
  Cada componente (backend, frontend, IA, hardware) es independiente y puede ser extendido o reemplazado sin afectar el resto del sistema.
- **Extensión:**  
  Puedes agregar nuevos sensores, algoritmos de IA, modos de navegación o interfaces de usuario fácilmente.
- **Simulación:**  
  El sistema soporta modo simulado para desarrollo y pruebas sin hardware real.
- **Configuración dinámica:**  
  Los parámetros clave se pueden actualizar en caliente vía API o archivos de configuración.

---

## 5. Seguridad y Buenas Prácticas

- **CORS:**  
  El backend implementa CORS para permitir acceso seguro desde el frontend.
- **Logs estructurados:**  
  Todos los eventos importantes se registran en logs con contexto y nivel de severidad.
- **Manejo de errores:**  
  El backend responde con mensajes claros y códigos de error estándar.
- **Métricas y monitoreo:**  
  El endpoint `/metrics` expone métricas Prometheus para monitoreo y optimización.
- **Pruebas:**  
  El sistema incluye pruebas unitarias y de integración en la carpeta `tests/`.
- **Hooks pre-commit:**  
  Se recomienda usar [`.pre-commit-config.yaml`](../.pre-commit-config.yaml) para mantener la calidad del código.

---

## 6. Monitoreo y Observabilidad

- El endpoint `/metrics` expone métricas Prometheus para monitoreo y optimización.
- Puedes usar Prometheus y Grafana para visualizar y alertar sobre el rendimiento del sistema.
- Los logs se encuentran en [`logs/debug.log`](../logs/debug.log) y [`logs/errorctl.txt`](../logs/errorctl.txt).
- El frontend muestra el estado del sistema (CPU, memoria, disco) en tiempo real.

---

## 7. Extensión y Personalización

- **Nuevos modelos de IA:**  
  Crea un archivo en `models/` siguiendo la interfaz estándar (`detect(frame)`).
- **Nuevos sensores/actuadores:**  
  Implementa el controlador en `backend/` o `arduino/` y expón la funcionalidad por API.
- **Nuevas vistas:**  
  Agrega archivos HTML/JS/CSS en `frontend/` y actualiza las rutas en el backend si es necesario.
- **Nuevos modos de navegación:**  
  Añade algoritmos en `src/navegacion/` y expón su activación por API.

---

## 8. Recomendaciones de Despliegue

- Usa [`Dockerfile`](../Dockerfile) y [`docker-compose.yml`](../docker-compose.yml) para despliegue reproducible.
- Monta las carpetas `config/`, `logs/` y `models/` como volúmenes para persistencia.
- Ajusta variables de entorno en [`.env`](../.env) y `docker-compose.yml` según tu entorno.
- Consulta [`doc/deployment.md`](deployment.md) para detalles avanzados de despliegue y buenas prácticas.

---

## 9. Referencias

- [FastAPI](https://fastapi.tiangolo.com/)
- [MQTT](https://mqtt.org/)
- [WebSockets](https://websockets.readthedocs.io/)
- [OpenCV](https://opencv.org/)
- [YOLOv5](https://github.com/ultralytics/yolov5)
- [face_recognition](https://github.com/ageitgey/face_recognition)
- [DeepFace](https://github.com/serengil/deepface)
- [TensorFlow Lite](https://www.tensorflow.org/lite)
- [Prometheus](https://prometheus.io/)
- [Grafana](https://grafana.com/)

---