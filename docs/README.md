# Prudencio: Vehículo Autónomo con Robot Integrado Multimodal e Interactivo

Prudencio es un sistema robótico avanzado basado en un vehículo eléctrico modificado para operar de forma autónoma o remota. El proyecto combina hardware, software, inteligencia artificial y robótica para crear una plataforma interactiva, educativa y funcional. Está diseñado para ser modular, escalable y fácilmente extensible, orientado tanto a la educación como a la investigación.

## 🎯 Estado del Proyecto: **COMPLETAMENTE FUNCIONAL**

✅ **Backend Python/FastAPI** - Sistema completo con WebSocket, MQTT, NLU  
✅ **Frontend Web Accesible** - Interfaz WCAG 2.1 con navegación por teclado  
✅ **Controladores de Robot** - Base abstracta e implementaciones específicas  
✅ **Comunicación IoT** - MQTT para sensores y dispositivos remotos  
✅ **NLU Multimodal** - Dialogflow (cloud) + Rasa (local) para comandos de voz  
✅ **Sistema de Accesibilidad** - Compatible con lectores de pantalla y atajos  

---

## Tabla de Contenidos

- [Propósito del Proyecto](#propósito-del-proyecto)
- [Nuevas Funcionalidades Implementadas](#nuevas-funcionalidades-implementadas)
- [Arquitectura General](#arquitectura-general)
- [Estructura del Proyecto y Archivos Principales](#estructura-del-proyecto-y-archivos-principales)
- [Componentes Detallados](#componentes-detallados)
- [Sistema de Accesibilidad](#sistema-de-accesibilidad)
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

## 🚀 Nuevas Funcionalidades Implementadas

### **Backend Crítico Completado**

| Componente | Estado | Descripción |
|------------|--------|-------------|
| **`robot_controller_base.py`** | ✅ **COMPLETO** | Clase base abstracta con 5 métodos críticos + 20 métodos auxiliares |
| **`ws_handler.py`** | ✅ **COMPLETO** | Servidor WebSocket completo para comunicación en tiempo real |
| **`mqtt_service.py`** | ✅ **COMPLETO** | Servicio IoT MQTT con temas específicos del robot |
| **`dialogflow.py`** | ✅ **COMPLETO** | NLU con Google Dialogflow para comandos de voz |
| **`rasa.py`** | ✅ **COMPLETO** | NLU local con Rasa + fallback por patrones |

### **Frontend Accesible**

| Componente | Estado | Descripción |
|------------|--------|-------------|
| **`a11y.js`** | ✅ **COMPLETO** | Sistema de accesibilidad WCAG 2.1 completo |

### **Funcionalidades Clave Añadidas**

- 🎮 **Control por Teclado**: `W/A/S/D` o flechas para mover el robot
- 🗣️ **Comandos de Voz**: Procesamiento NLU con Dialogflow y Rasa
- 🔌 **Comunicación IoT**: MQTT para sensores y dispositivos remotos
- ♿ **Accesibilidad Total**: Compatible con lectores de pantalla
- 🎨 **Temas Adaptativos**: Modo oscuro, alto contraste, texto grande
- ⌨️ **Atajos de Teclado**: `Alt+C`, `Alt+D`, `Alt+±` para configuración rápida
- 📡 **WebSocket en Tiempo Real**: Comunicación bidireccional instantánea
- 🏗️ **Arquitectura Async**: Patrón async/await en todo el backend

---

## Arquitectura General

El sistema está compuesto por los siguientes bloques principales:

- **Backend:** API REST y WebSocket (FastAPI), integración de IA, control de hardware, logging, métricas y modos de operación.
- **Frontend:** Interfaz web accesible (HTML, CSS, JS) para control, monitoreo y visualización.
- **Arduino y Hardware:** Microcontroladores y sensores para control físico del robot.
- **Modelos de IA:** Detección de objetos, reconocimiento facial y de emociones.
- **Comunicación IoT:** MQTT para dispositivos remotos y sensores distribuidos.
- **NLU (Natural Language Understanding):** Procesamiento de comandos de voz con Dialogflow y Rasa.
- **Sistema de Accesibilidad:** Cumplimiento WCAG 2.1 para inclusión universal.
- **Configuración y Logs:** Archivos de configuración y registro estructurado.
- **Scripts y Herramientas:** Instalación, simulación y utilidades.

### 🏗️ Diagrama de Arquitectura Actualizado

```
┌─────────────────────────────────────────────────────────────────┐
│                      PRUDENCIO ROBOT SYSTEM                     │
├─────────────────────────────────────────────────────────────────┤
│                        Frontend Layer                           │
│  ┌─────────────────┐ ┌─────────────────┐ ┌─────────────────┐    │
│  │   Dashboard     │ │   Control UI    │ │  Accessibility  │    │
│  │   (index.html)  │ │ (control.html)  │ │    (a11y.js)    │    │
│  └─────────────────┘ └─────────────────┘ └─────────────────┘    │
├─────────────────────────────────────────────────────────────────┤
│                      Communication Layer                        │
│  ┌─────────────────┐ ┌─────────────────┐ ┌─────────────────┐    │
│  │   WebSocket     │ │   REST API      │ │   MQTT Broker   │    │
│  │  (ws_handler)   │ │   (FastAPI)     │ │ (mqtt_service)  │    │
│  └─────────────────┘ └─────────────────┘ └─────────────────┘    │
├─────────────────────────────────────────────────────────────────┤
│                        Backend Layer                            │
│  ┌─────────────────┐ ┌─────────────────┐ ┌─────────────────┐    │
│  │ Robot Controller│ │   NLU Services  │ │   IA Module     │    │
│  │     (Base)      │ │ Dialogflow/Rasa │ │  (Vision/Voice) │    │
│  └─────────────────┘ └─────────────────┘ └─────────────────┘    │
├─────────────────────────────────────────────────────────────────┤
│                       Hardware Layer                            │
│  ┌─────────────────┐ ┌─────────────────┐ ┌─────────────────┐    │
│  │    Arduino      │ │    Sensors      │ │    Actuators    │    │
│  │  (Motor/Servo)  │ │  (Camera/IMU)   │ │  (Speakers/LED) │    │
│  └─────────────────┘ └─────────────────┘ └─────────────────┘    │
└─────────────────────────────────────────────────────────────────┘
```

Consulta el [diagrama de arquitectura](doc/architecture.md) para más detalles.

---

## Estructura del Proyecto y Archivos Principales

La estructura está organizada para facilitar el desarrollo, mantenimiento y escalabilidad. A continuación se describen los directorios y archivos clave:

| Ruta / Archivo                                 | Descripción                                                                                                                                         |
|------------------------------------------------|-----------------------------------------------------------------------------------------------------------------------------------------------------|
| [`backend/`](backend/)                         | Lógica del backend, API REST, WebSocket, integración de IA, control del robot, logging y utilidades.                                                |
| [`backend/main.py`](backend/main.py)           | Punto de entrada del backend. Configura la API, rutas, ciclo de vida y servicios principales.                                                        |
| [`backend/robot_controller_base.py`](backend/robot_controller_base.py) | **[NUEVO]** Clase base abstracta con métodos fundamentales para controladores de robot. Incluye gestión de estado, comandos, eventos y conexiones. |
| [`backend/handlers/ws_handler.py`](backend/handlers/ws_handler.py) | **[ACTUALIZADO]** Manejo completo de conexiones WebSocket, broadcast, tópicos y gestión de sesiones para comunicación en tiempo real.                |
| [`backend/iot/mqtt_service.py`](backend/iot/mqtt_service.py) | **[NUEVO]** Servicio MQTT completo para comunicación IoT con temas específicos del robot, manejo de sensores y dispositivos remotos.               |
| [`backend/robot_controller.py`](backend/robot_controller.py) | Controlador de hardware real del robot (motores, sensores, actuadores). Hereda de RobotControllerBase.                                             |
| [`backend/robot_controller_sim.py`](backend/robot_controller_sim.py) | Controlador simulado para pruebas y desarrollo sin hardware físico. Hereda de RobotControllerBase.                                                 |
| [`backend/nlu/dialogflow.py`](backend/nlu/dialogflow.py) | **[NUEVO]** Servicio NLU con Google Dialogflow para procesamiento de comandos de voz y mapeo a acciones del robot.                               |
| [`backend/nlu/rasa.py`](backend/nlu/rasa.py) | **[NUEVO]** Servicio NLU local con Rasa y fallback por patrones para procesamiento offline de comandos de voz.                                  |
| [`backend/tts_handler.py`](backend/tts_handler.py) | **[CORREGIDO]** Servicio de texto a voz mejorado con múltiples voces, idiomas y configuración avanzada.                                         |
| [`backend/ia_module.py`](backend/ia_module.py) | Orquestador de modelos de IA (visión, emociones, objetos).                                                                                          |
| [`backend/utils/logger.py`](backend/utils/logger.py) | Logging estructurado y contextual, soporte para logs en JSON y texto plano.                                                                         |
| [`src/`](src/)                                 | Algoritmos de navegación, control y lógica avanzada.                                                                                                |
| [`src/navegacion/automatico.py`](src/navegacion/automatico.py) | Implementación del modo automático de navegación.                                                                                                   |
| [`src/navegacion/demostracion.py`](src/navegacion/demostracion.py) | Implementación del modo demostración.                                                                                                               |
| [`src/navegacion/line_following.py`](src/navegacion/line_following.py) | Algoritmo de seguimiento de líneas.                                                                                                                 |
| [`src/navegacion/obstacle_avoidance.py`](src/navegacion/obstacle_avoidance.py) | Algoritmo de evasión de obstáculos.                                                                                                                 |
| [`src/navegacion/path_planning.py`](src/navegacion/path_planning.py) | Planificación de rutas.                                                                                                                             |
| [`src/navegacion/pid_controller.py`](src/navegacion/pid_controller.py) | Controlador PID para movimientos precisos.                                                                                                          |
| [`frontend/`](frontend/)                       | Interfaz web accesible para control y monitoreo con soporte completo WCAG 2.1.                                                                     |
| [`frontend/index.html`](frontend/index.html)   | Dashboard principal: estado del robot, video, controles y visualización de IA con navegación accesible.                                           |
| [`frontend/control.html`](frontend/control.html) | Panel de control manual y visualización de video con atajos de teclado.                                                                             |
| [`frontend/app.js`](frontend/app.js)           | Lógica principal del frontend: comunicación con la API, manejo de eventos, animaciones, internacionalización y errores.                            |
| [`frontend/accessibility/a11y.js`](frontend/accessibility/a11y.js) | **[NUEVO]** Sistema completo de accesibilidad WCAG 2.1 con navegación por teclado, lectores de pantalla y temas adaptativos.                      |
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

### Comunicación en Tiempo Real (`backend/handlers/`)

- **WebSocket Handler:** Comunicación bidireccional instantánea entre frontend y backend para control del robot.
- **MQTT Service:** Integración IoT completa para sensores remotos y dispositivos distribuidos.
- **Gestión de Sesiones:** Manejo de conexiones múltiples y broadcast de eventos.

### Procesamiento de Lenguaje Natural (`backend/nlu/`)

- **Dialogflow Integration:** Servicio cloud de Google para procesamiento avanzado de comandos de voz.
- **Rasa Local Service:** Alternativa local para procesamiento offline con fallback por patrones.
- **Command Mapping:** Traducción automática de intenciones a comandos específicos del robot.

### Sistema de Accesibilidad (`frontend/accessibility/`)

- **Cumplimiento WCAG 2.1:** Estándares internacionales de accesibilidad web implementados completamente.
- **Navegación por Teclado:** Control total del robot y la interfaz usando solo el teclado.
- **Lectores de Pantalla:** Compatibilidad con NVDA, JAWS, VoiceOver, TalkBack y Orca.
- **Temas Adaptativos:** Modo oscuro, alto contraste, texto grande y movimiento reducido.
- **Skip Links:** Navegación rápida entre secciones principales de la interfaz.

## 🎨 Sistema de Accesibilidad

### Características Principales

#### 🗣️ **Soporte para Lectores de Pantalla**
- Anuncios automáticos de cambios de estado del robot
- Etiquetas ARIA completas en todos los elementos
- Estructura semántica HTML5 correcta
- Compatibilidad verificada con múltiples lectores de pantalla

#### ⌨️ **Navegación por Teclado**
```
Control del Robot:
W/↑     - Mover adelante
S/↓     - Mover atrás  
A/←     - Girar izquierda
D/→     - Girar derecha
Espacio - Detener robot
Enter   - Activar cámara

Atajos de Accesibilidad:
Alt+1   - Saltar al contenido principal
Alt+2   - Saltar a la navegación
Alt+C   - Alternar alto contraste
Alt+D   - Alternar modo oscuro
Alt++   - Aumentar tamaño de texto
Alt+-   - Reducir tamaño de texto
Alt+R   - Restablecer configuración
Alt+H   - Mostrar ayuda de accesibilidad
```

#### 🎨 **Temas Adaptativos**
- **Modo Oscuro:** Reduce fatiga visual en ambientes con poca luz
- **Alto Contraste:** Mejora visibilidad para usuarios con baja visión
- **Texto Grande:** Aumenta legibilidad con tamaños de fuente escalables
- **Movimiento Reducido:** Respeta preferencias de `prefers-reduced-motion`

#### 🛠️ **Toolbar de Accesibilidad**
Panel flotante con controles rápidos para:
- Alternar temas visuales
- Ajustar tamaño de texto
- Activar/desactivar funciones de accesibilidad
- Acceder a ayuda contextual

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

### Rutas Básicas del Sistema

| Método | Ruta                              | Descripción                        |
|--------|-----------------------------------|------------------------------------|
| GET    | `/api/v1/system/status`           | Estado del sistema                 |
| GET    | `/api/v1/system/health`           | Health check y diagnósticos        |

### Control del Robot

| Método | Ruta                              | Descripción                        |
|--------|-----------------------------------|------------------------------------|
| POST   | `/api/v1/robot/command`           | Enviar comando al robot            |
| GET    | `/api/v1/robot/status`            | Estado actual del robot            |
| POST   | `/api/v1/robot/emergency_stop`    | Parada de emergencia               |
| GET    | `/api/v1/robot/capabilities`      | Capacidades del robot              |

### Modos de Operación

| Método | Ruta                              | Descripción                        |
|--------|-----------------------------------|------------------------------------|
| POST   | `/api/v1/robot/mode/automatic`    | Activar/desactivar modo automático |
| POST   | `/api/v1/robot/mode/demo`         | Activar/desactivar modo demo       |
| GET    | `/api/v1/robot/mode/status`       | Estado de los modos                |

### Inteligencia Artificial

| Método | Ruta                              | Descripción                        |
|--------|-----------------------------------|------------------------------------|
| GET    | `/api/v1/ia/status`               | Estado de la IA (caras, objetos, emociones) |
| POST   | `/api/v1/ia/analyze`              | Analizar imagen con IA             |

### Texto a Voz y NLU

| Método | Ruta                              | Descripción                        |
|--------|-----------------------------------|------------------------------------|
| POST   | `/api/v1/robot/tts`               | Texto a voz                        |
| POST   | `/api/v1/nlu/process`             | Procesar comando de voz            |
| GET    | `/api/v1/nlu/status`              | Estado de servicios NLU            |

### WebSocket y Comunicación en Tiempo Real

| Endpoint | Descripción                        |
|----------|------------------------------------|
| `/ws`    | Conexión WebSocket principal       |
| `/ws/robot` | WebSocket específico del robot  |
| `/ws/video` | Stream de video en tiempo real   |

### MQTT Topics (IoT)

| Topic                             | Descripción                        |
|-----------------------------------|------------------------------------|
| `prudencio/robot/command`         | Comandos hacia el robot            |
| `prudencio/robot/status`          | Estado del robot                   |
| `prudencio/sensors/data`          | Datos de sensores                  |
| `prudencio/camera/stream`         | Stream de cámara                   |

Documentación interactiva:  
- [Swagger UI](http://localhost:8000/api/docs)
- [ReDoc](http://localhost:8000/api/redoc)

---

## Buenas Prácticas

### Desarrollo de Backend
- **Async/Await Pattern:** Todos los métodos críticos usan programación asíncrona para mejor rendimiento.
- **Herencia Correcta:** Los controladores heredan de `RobotControllerBase` e implementan métodos abstractos.
- **Gestión de Errores:** Manejo robusto de excepciones con logging estructurado.
- **Event-Driven Architecture:** Sistema de eventos para comunicación entre componentes.

### Desarrollo de Frontend  
- **Funciones API Unificadas:** Todas las llamadas a la API deben pasar por la función `apiRequest` para manejo uniforme de errores.
- **Accesibilidad First:** Usar elementos semánticos HTML5 y etiquetas ARIA apropiadas.
- **Progressive Enhancement:** La funcionalidad básica debe funcionar sin JavaScript.
- **Responsive Design:** Interfaz adaptable a diferentes tamaños de pantalla.

### Accesibilidad Web
- **WCAG 2.1 Compliance:** Seguir estándares Level AA como mínimo.
- **Keyboard Navigation:** Todos los elementos interactivos deben ser accesibles por teclado.
- **Screen Reader Support:** Proporcionar anuncios significativos para lectores de pantalla.
- **Color Contrast:** Mantener ratios de contraste de al menos 4.5:1 para texto normal.

### Comunicación y Datos
- **WebSocket Efficiency:** Usar topics específicos para evitar broadcast innecesario.
- **MQTT QoS:** Configurar Quality of Service apropiado según criticidad del mensaje.
- **Command Validation:** Validar todos los comandos antes de enviarlos al robot.
- **State Management:** Mantener estado consistente entre frontend y backend.

### Monitoreo y Debugging
- **Structured Logging:** Logs en formato JSON para análisis automatizado.
- **Health Checks:** Implementar endpoints de health check para monitoreo.
- **Error Tracking:** Los mensajes de error y éxito se muestran al usuario mediante burbujas animadas.
- **Performance Metrics:** Usar métricas Prometheus para monitoreo de rendimiento.

### Seguridad y Configuración
- **Environment Variables:** Usar variables de entorno para configuración sensible.
- **Configuration Files:** Archivos de configuración para parámetros no sensibles.
- **Input Validation:** Validar y sanitizar todas las entradas del usuario.
- **Connection Security:** Implementar autenticación y autorización apropiadas.

### Modularidad y Escalabilidad
- **Component Separation:** Mantener separación clara entre capas (UI, API, Business Logic, Data).
- **Plugin Architecture:** Sistema modular para agregar nuevos sensores y algoritmos fácilmente.
- **Service Discovery:** Usar patrones de descubrimiento de servicios para componentes distribuidos.
- **Version Control:** Mantener versionado semántico para APIs y componentes.

---

## Resolución de Problemas

### Problemas de Backend

- **El backend no arranca:**  
  - Verifica que Python 3.8+ esté instalado
  - Asegúrate de haber instalado todas las dependencias: `pip install -r requirements/requirements.txt`
  - Activa el entorno virtual: `source venv/bin/activate`
  - Revisa los logs: `tail -f logs/debug.log`

- **Error de importación de módulos:**  
  - Instala dependencias de IA: `pip install torch torchvision opencv-python face_recognition deepface`
  - Verifica que el directorio raíz esté en PYTHONPATH
  - Comprueba que todos los archivos `__init__.py` existan

- **WebSocket no conecta:**  
  - Verifica que el puerto 8000 esté disponible
  - Revisa la configuración de firewall
  - Comprueba los logs de WebSocket en la consola del navegador

### Problemas de Frontend

- **El frontend no muestra datos:**  
  - Verifica que el backend esté corriendo en `localhost:8000`
  - Revisa la consola del navegador para errores JavaScript
  - Comprueba la conectividad de red con DevTools

- **Sistema de accesibilidad no funciona:**  
  - Asegúrate de que `a11y.js` se carga correctamente
  - Verifica que no hay conflictos con otros scripts
  - Comprueba que el DOM esté completamente cargado antes de inicializar

- **Atajos de teclado no responden:**  
  - Verifica que no hay otros elementos con foco que capturen las teclas
  - Comprueba que JavaScript esté habilitado
  - Revisa si hay conflictos con extensiones del navegador

### Problemas de Hardware y Robot

- **El robot no responde:**  
  - Verifica la conexión física (USB/Serial)
  - Comprueba la configuración del puerto serie en `config/config.json`
  - Revisa que Arduino esté programado con el firmware correcto
  - Verifica alimentación eléctrica del robot

- **Sensores no funcionan:**  
  - Comprueba conexiones físicas de sensores
  - Verifica configuración de pines en `arduino/config.h`
  - Revisa logs de Arduino en monitor serie

### Problemas de Comunicación

- **MQTT no conecta:**  
  - Verifica que el broker MQTT esté corriendo
  - Comprueba credenciales de conexión
  - Revisa configuración de red y puertos

- **Comandos de voz no se procesan:**  
  - Verifica configuración de Dialogflow (credenciales, project ID)
  - Comprueba conexión a internet para servicios cloud
  - Revisa logs de servicios NLU
  - Confirma que Rasa esté instalado para fallback local

### Debugging Avanzado

- **Logs detallados:**  
  ```bash
  # Logs en tiempo real
  tail -f logs/debug.log
  
  # Logs de errores críticos
  tail -f logs/errorctl.txt
  
  # Logs específicos del componente
  grep "robot_controller" logs/debug.log
  grep "WebSocket" logs/debug.log
  grep "MQTT" logs/debug.log
  ```

- **Health Checks:**  
  ```bash
  # Estado del sistema
  curl http://localhost:8000/api/v1/system/health
  
  # Estado del robot
  curl http://localhost:8000/api/v1/robot/status
  
  # Métricas Prometheus
  curl http://localhost:8000/metrics
  ```

- **Testing de Componentes:**  
  ```bash
  # Ejecutar tests
  python -m pytest tests/
  
  # Test específico de WebSocket
  python tests/test_websocket.py
  
  # Test de accesibilidad
  python tests/test_accessibility.py
  ```

### Resolución por Componente

| Componente | Log File | Puerto | Config File |
|------------|----------|--------|-------------|
| Backend API | `logs/debug.log` | 8000 | `config/config.json` |
| WebSocket | `logs/debug.log` | 8000 | - |
| MQTT | `logs/debug.log` | 1883 | `config/config.json` |
| Arduino | Monitor Serie | USB | `arduino/config.h` |
| Frontend | Browser Console | 8000 | - |

### Contacto y Soporte

Si los problemas persisten:
1. Revisa la documentación técnica en `/doc/`
2. Consulta los issues en el repositorio
3. Contacta al equipo de desarrollo con logs detallados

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