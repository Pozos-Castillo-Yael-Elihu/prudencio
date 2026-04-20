# Prudencio: Vehículo Autónomo con Robot Integrado Multimodal e Interactivo

Prudencio es un sistema robótico avanzado basado en un vehículo eléctrico modificado para operar de forma autónoma o remota. El proyecto combina hardware, software, inteligencia artificial y robótica para crear una plataforma interactiva, educativa y funcional. Está diseñado para ser modular, escalable y fácilmente extensible, orientado tanto a la educación como a la investigación.

---

## Tabla de Contenidos

- [Propósito del Proyecto](#propósito-del-proyecto)
- [Arquitectura General](#arquitectura-general)
- [Estructura del Proyecto y Archivos Principales](#estructura-del-proyecto-y-archivos-principales)
- [Componentes Detallados](#componentes-detallados)
- [Instalación](#instalación)
- [Ejecución](#ejecución)
- [Despliegue con Docker](#despliegue-con-docker)
- [Principales Rutas de la API](#principales-rutas-de-la-api)
- [Buenas Prácticas](#buenas-prácticas)
- [Resolución de Problemas](#resolución-de-problemas)
- [Recursos y Enlaces Rápidos](#recursos-y-enlaces-rápidos)
- [Créditos](#créditos)
- [Licencia](#licencia)

---

## Propósito del Proyecto

Desarrollar un vehículo autónomo capaz de navegar en entornos controlados, reconocer objetos y personas, interactuar mediante comandos de voz y transmitir video en tiempo real. El sistema es modular, escalable y orientado a la educación y la investigación.

---

## Arquitectura General

El sistema está compuesto por los siguientes bloques principales:

- **Backend:** API REST y WebSocket (FastAPI), integración de IA, control de hardware, logging, métricas y modos de operación.
- **Frontend:** Interfaz web (HTML, CSS, JS) para control, monitoreo y visualización.
- **Arduino y Hardware:** Microcontroladores y sensores para control físico del robot.
- **Modelos de IA:** Detección de objetos, reconocimiento facial y de emociones.
- **Configuración y Logs:** Archivos de configuración y registro estructurado.
- **Scripts y Herramientas:** Instalación, simulación y utilidades.

Consulta el [diagrama de arquitectura](doc/architecture.md) para más detalles.

---

## Estructura del Proyecto y Archivos Principales

La estructura está organizada para facilitar el desarrollo, mantenimiento y escalabilidad. A continuación se describen los directorios y archivos clave:

| Ruta / Archivo                                 | Descripción                                                                                                                                         |
|------------------------------------------------|-----------------------------------------------------------------------------------------------------------------------------------------------------|
| [`backend/`](backend/)                         | Lógica del backend, API REST, WebSocket, integración de IA, control del robot, logging y utilidades.                                                |
| [`backend/main.py`](backend/main.py)           | Punto de entrada del backend. Configura la API, rutas, ciclo de vida y servicios principales.                                                        |
| [`backend/handlers/ws_handler.py`](backend/handlers/ws_handler.py) | Manejo de conexiones WebSocket, broadcast y tópicos para comunicación en tiempo real.                                                               |
| [`backend/handlers/mqtt_handler.py`](backend/handlers/mqtt_handler.py) | Comunicación con broker MQTT, suscripción y publicación de mensajes para integración IoT.                                                           |
| [`backend/robot_controller.py`](backend/robot_controller.py) | Controlador de hardware real del robot (motores, sensores, actuadores).                                                                             |
| [`backend/robot_controller_sim.py`](backend/robot_controller_sim.py) | Controlador simulado para pruebas y desarrollo sin hardware físico.                                                                                 |
| [`backend/ia_module.py`](backend/ia_module.py) | Orquestador de modelos de IA (visión, emociones, objetos).                                                                                          |
| [`backend/utils/logger.py`](backend/utils/logger.py) | Logging estructurado y contextual, soporte para logs en JSON y texto plano.                                                                         |
| [`src/`](src/)                                 | Algoritmos de navegación, control y lógica avanzada.                                                                                                |
| [`src/navegacion/automatico.py`](src/navegacion/automatico.py) | Implementación del modo automático de navegación.                                                                                                   |
| [`src/navegacion/demostracion.py`](src/navegacion/demostracion.py) | Implementación del modo demostración.                                                                                                               |
| [`src/navegacion/line_following.py`](src/navegacion/line_following.py) | Algoritmo de seguimiento de líneas.                                                                                                                 |
| [`src/navegacion/obstacle_avoidance.py`](src/navegacion/obstacle_avoidance.py) | Algoritmo de evasión de obstáculos.                                                                                                                 |
| [`src/navegacion/path_planning.py`](src/navegacion/path_planning.py) | Planificación de rutas.                                                                                                                             |
| [`src/navegacion/pid_controller.py`](src/navegacion/pid_controller.py) | Controlador PID para movimientos precisos.                                                                                                          |
| [`frontend/`](frontend/)                       | Interfaz web para control y monitoreo.                                                                                                              |
| [`frontend/index.html`](frontend/index.html)   | Dashboard principal: estado del robot, video, controles y visualización de IA.                                                                     |
| [`frontend/control.html`](frontend/control.html) | Panel de control manual y visualización de video.                                                                                                   |
| [`frontend/app.js`](frontend/app.js)           | Lógica principal del frontend: comunicación con la API, manejo de eventos, animaciones, internacionalización y errores.                            |
| [`frontend/style.css`](frontend/style.css)     | Estilos visuales y responsividad de la interfaz.                                                                                                   |
| [`arduino/`](arduino/)                         | Código para microcontroladores Arduino y sensores.                                                                                                  |
| [`arduino/main.ino`](arduino/main.ino)         | Lógica principal de Arduino: ciclo de control, integración de sensores y actuadores.                                                               |
| [`arduino/motor_control.ino`](arduino/motor_control.ino) | Control de motores y velocidad.                                                                                                                     |
| [`arduino/servo_control.ino`](arduino/servo_control.ino) | Control de servomotores.                                                                                                                            |
| [`arduino/sensor_readings.ino`](arduino/sensor_readings.ino) | Lectura y procesamiento de sensores.                                                                                                                |
| [`arduino/communication.ino`](arduino/communication.ino) | Comunicación serie con el backend.                                                                                                                  |
| [`arduino/monster_motor_shield.ino`](arduino/monster_motor_shield.ino) | Integración con Monster Motor Shield para control de potencia.                                                                                      |
| [`arduino/config.h`](arduino/config.h)         | Configuración de pines y parámetros de hardware.                                                                                                    |
| [`models/`](models/)                           | Modelos de IA para visión, emociones y objetos.                                                                                                     |
| [`models/face_recognition_model.py`](models/face_recognition_model.py) | Reconocimiento facial avanzado usando `face_recognition`.                                                                                           |
| [`models/object_detection_model.py`](models/object_detection_model.py) | Detección de objetos avanzada (YOLOv5).                                                                                                             |
| [`models/emotion_recognition_model.py`](models/emotion_recognition_model.py) | Reconocimiento de emociones (DeepFace).                                                                                                             |
| [`config/`](config/)                           | Archivos de configuración global y de hardware.                                                                                                     |
| [`config/config.json`](config/config.json)     | Configuración principal: puertos, IPs, parámetros de IA, rutas de logs y datos.                                                                    |
| [`logs/`](logs/)                               | Archivos de logs de ejecución y errores.                                                                                                            |
| [`logs/debug.log`](logs/debug.log)             | Log principal de depuración y eventos.                                                                                                              |
| [`logs/errorctl.txt`](logs/errorctl.txt)       | Log de errores críticos y control.                                                                                                                  |
| [`requirements/`](requirements/)               | Requerimientos Python para producción y desarrollo.                                                                                                 |
| [`requirements/requirements.txt`](requirements/requirements.txt) | Dependencias principales del sistema.                                                                                                               |
| [`requirements/dev.txt`](requirements/dev.txt) | Dependencias de desarrollo y testing.                                                                                                               |
| [`install/`](install/)                         | Scripts de instalación y utilidades.                                                                                                                |
| [`install/setup.sh`](install/setup.sh)         | Script principal de instalación del entorno.                                                                                                        |
| [`install/install_dependencies.sh`](install/install_dependencies.sh) | Instalación de dependencias del sistema.                                                                                                            |
| [`static/`](static/)                           | Archivos estáticos (imágenes, logos, etc).                                                                                                          |
| [`tests/`](tests/)                             | Pruebas unitarias y de integración.                                                                                                                 |
| [`doc/`](doc/)                                 | Documentación técnica y de usuario.                                                                                                                 |
| [`doc/architecture.md`](doc/architecture.md)   | Arquitectura detallada del sistema.                                                                                                                 |
| [`doc/setup_guide.md`](doc/setup_guide.md)     | Guía de instalación paso a paso.                                                                                                                    |
| [`doc/usage_guide.md`](doc/usage_guide.md)     | Guía de uso del sistema y ejemplos de la API.                                                                                                       |
| [`doc/deployment.md`](doc/deployment.md)       | Despliegue con Docker y buenas prácticas.                                                                                                           |
| [`README.md`](doc/README.md)                   | Este archivo: introducción, estructura y recursos rápidos.                                                                                          |
| [`Dockerfile`](Dockerfile)                     | Definición de la imagen Docker para el backend.                                                                                                     |
| [`docker-compose.yml`](docker-compose.yml)     | Orquestación de servicios y volúmenes con Docker Compose.                                                                                           |
| [`.env`](.env)                                 | Variables de entorno para configuración rápida.                                                                                                     |
| [`.pre-commit-config.yaml`](.pre-commit-config.yaml) | Configuración de hooks pre-commit para calidad de código.                                                                                           |

---

## Componentes Detallados

### Backend (`backend/`)

- **API REST y WebSocket:** Implementado con FastAPI, expone endpoints para control, monitoreo y comunicación en tiempo real.
- **Controladores:** Permite operar el robot en modo real o simulado, integrando sensores y actuadores.
- **Integración de IA:** Orquesta modelos de visión, emociones y objetos, exponiendo resultados por API.
- **Logging y Métricas:** Soporta logs estructurados (texto/JSON) y métricas Prometheus para monitoreo.
- **Configuración Dinámica:** Permite cambiar parámetros en caliente mediante archivos o variables de entorno.

### Frontend (`frontend/`)

- **Dashboard Web:** Control manual y automático, visualización de video, estado del sistema y resultados de IA.
- **Internacionalización:** Soporte multilenguaje mediante archivos de traducción.
- **Animaciones y UX:** Interfaz responsiva, animaciones y manejo avanzado de errores.

### Arduino y Hardware (`arduino/`)

- **Control de Motores y Servos:** Maneja la locomoción y manipulación física del robot.
- **Lectura de Sensores:** Recoge datos de entorno (distancia, línea, etc.) y los envía al backend.
- **Comunicación Serie:** Sincroniza el estado y comandos entre el microcontrolador y el backend.

### Modelos de IA (`models/`)

- **Reconocimiento Facial:** Identifica y autentica personas.
- **Detección de Objetos:** Reconoce obstáculos, señales y elementos del entorno.
- **Reconocimiento de Emociones:** Analiza expresiones faciales para interacción social.

### Configuración y Logs

- **`config/config.json`:** Define puertos, IPs, parámetros de IA y rutas de logs/datos.
- **Logs estructurados:** Facilitan el análisis y monitoreo en producción.

### Scripts y Utilidades

- **Instalación y Setup:** Scripts para preparar el entorno, instalar dependencias y configurar el sistema.
- **Simulación:** Permite ejecutar el sistema sin hardware real para pruebas y desarrollo.

---

## Instalación

### 1. Requisitos Previos

- Python 3.8 o superior
- Git
- Dependencias del sistema: `python3-pip`, `python3-venv`, `libopencv-dev`, `cmake`, `ffmpeg`, `arduino`, etc.
- Docker y Docker Compose (opcional, para despliegue en contenedores)

### 2. Instalación de dependencias

```bash
git clone https://github.com/usuario/prudencio.git
cd prudencio
bash install/setup.sh
pip install -r requirements/requirements.txt
pip install -r requirements/dev.txt
```

### 3. Instalación de modelos IA avanzados (opcional pero recomendado)

```bash
pip install torch torchvision opencv-python face_recognition deepface
```

---

## Ejecución

### Modo Hardware Real

```bash
source venv/bin/activate
python -m backend.main
```

### Modo Simulación

```bash
export PRUDENCIO_SIM=true
source venv/bin/activate
python -m backend.main
```

### Acceso al Frontend

Abre en tu navegador:  
[http://localhost:8000/frontend/index.html](http://localhost:8000/frontend/index.html)

---

## Despliegue con Docker

```bash
docker build -t prudencio-backend -f Dockerfile .
docker-compose up -d
```

Variables de entorno y volúmenes pueden configurarse en `docker-compose.yml` y `.env`. Consulta [doc/deployment.md](doc/deployment.md) para detalles avanzados.

---

## Principales Rutas de la API

| Método | Ruta                              | Descripción                        |
|--------|-----------------------------------|------------------------------------|
| GET    | `/api/v1/system/status`           | Estado del sistema                 |
| POST   | `/api/v1/robot/command`           | Enviar comando al robot            |
| POST   | `/api/v1/robot/mode/automatic`    | Activar/desactivar modo automático |
| POST   | `/api/v1/robot/mode/demo`         | Activar/desactivar modo demo       |
| GET    | `/api/v1/robot/mode/status`       | Estado de los modos                |
| POST   | `/api/v1/robot/tts`               | Texto a voz                        |
| GET    | `/api/v1/robot/status`            | Estado del robot                   |
| GET    | `/api/v1/ia/status`               | Estado de la IA (caras, objetos, emociones) |

Documentación interactiva:  
- [Swagger UI](http://localhost:8000/api/docs)
- [ReDoc](http://localhost:8000/api/redoc)

---

## Buenas Prácticas

- Todas las llamadas a la API deben pasar por la función `apiRequest` en el frontend para manejo uniforme de errores.
- Los mensajes de error y éxito se muestran al usuario mediante burbujas animadas.
- El sistema es modular: puedes agregar nuevos sensores, algoritmos o interfaces fácilmente.
- Los logs se encuentran en `logs/debug.log` y `logs/errorctl.txt`.
- Usa variables de entorno y archivos de configuración para personalizar el despliegue.

---

## Resolución de Problemas

- **El backend no arranca:**  
  Asegúrate de haber instalado todas las dependencias y que tu entorno virtual esté activado.
- **El frontend no muestra datos:**  
  Verifica que el backend esté corriendo en `localhost:8000` y revisa la consola del navegador.
- **Errores de módulos faltantes:**  
  Instala dependencias con `pip install -r requirements/requirements.txt` y los extras de IA.
- **El robot no responde:**  
  Verifica la conexión física y la configuración del puerto serie en `config/config.json`.
- **Consulta los logs:**  
  Usa `tail -f logs/debug.log` para monitoreo en tiempo real.
- **Debugging avanzado:**  
  Consulta `logs/errorctl.txt` y el endpoint `/metrics` para monitoreo y diagnóstico.

---

## Recursos y Enlaces Rápidos

- [Guía de Arquitectura](doc/architecture.md)
- [Guía de Instalación](doc/setup_guide.md)
- [Guía de Uso](doc/usage_guide.md)
- [Despliegue con Docker](doc/deployment.md)
- [backend/main.py](backend/main.py): Punto de entrada y definición de la API.
- [frontend/app.js](frontend/app.js): Lógica principal del frontend.
- [frontend/index.html](frontend/index.html): Dashboard principal.
- [frontend/control.html](frontend/control.html): Control manual del robot.
- [arduino/main.ino](arduino/main.ino): Lógica principal de Arduino.

---

## Créditos

Desarrollado por YoyobubuXD (Yael Elihu Pozos Castillo).  
Para más información, consulta la documentación o contacta al equipo de desarrollo.

---

## Licencia

Este proyecto se distribuye bajo la licencia MIT. Consulta el archivo `LICENSE` para más detalles.