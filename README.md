# 🤖 **PRUDENCIO ROBOT**
## **Vehículo Autónomo con Robot Integrado Multimodal e Interactivo**

[![Python](https://img.shields.io/badge/Python-3.8+-blue.svg)](https://python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.95+-green.svg)](https://fastapi.tiangolo.com)
[![License](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Status](https://img.shields.io/badge/Status-Beta-orange.svg)]()

---

## 🎯 **DESCRIPCIÓN**

**Prudencio** es un sistema robótico avanzado que combina navegación autónoma, inteligencia artificial, reconocimiento facial, control por voz, y una interfaz web accesible e intuitiva. Diseñado para ser modular, escalable y fácil de usar tanto para desarrolladores como para usuarios finales.

### **🌟 CARACTERÍSTICAS PRINCIPALES**

- 🚗 **Navegación Autónoma** - SLAM avanzado con evasión de obstáculos
- 👁️ **Visión por Computadora** - Detección de objetos y reconocimiento facial
- 🗣️ **Control por Voz** - Comandos de voz y síntesis de habla
- 🌐 **Interfaz Web** - Dashboard accesible desde cualquier dispositivo
- 🔒 **Seguridad Integrada** - Autenticación JWT y control de acceso
- 📡 **Comunicación IoT** - WebSockets, MQTT y API REST
- 🎮 **Control Multimodal** - Xbox controller, teclado, voz y web
- 🧠 **IA Integrada** - TensorFlow, MediaPipe y modelos personalizados

---

## 🚀 **INSTALACIÓN RÁPIDA**

### **1. Prerrequisitos**
```bash
# Ubuntu/Debian
sudo apt-get update
sudo apt-get install -y python3.8+ python3-pip git build-essential cmake

# macOS
brew install python@3.8 cmake

# Windows
# Instalar Python 3.8+ desde python.org
# Instalar Git desde git-scm.com
```

### **2. Clonar e Instalar**
```bash
git clone https://github.com/Pozos-Castillo-Yael-Elihu/prudencio.git
cd prudencio

# Instalación automática
bash install/setup.sh

# O instalación manual
python3 -m venv venv
source venv/bin/activate  # En Windows: venv\Scripts\activate
pip install -r requirements/requirements.txt
```

### **3. Configuración**
```bash
# Copiar configuración de ejemplo
cp .env.example .env

# Editar configuración según tu hardware
nano .env
nano config/config.json
```

### **4. Primer Arranque**
```bash
# Activar entorno virtual
source venv/bin/activate

# Modo simulación (sin hardware)
export PRUDENCIO_SIM=true
python -m backend.main

# Modo real (con hardware)
export PRUDENCIO_SIM=false
python -m backend.main
```

🌐 **Acceder**: http://localhost:8000

---

## 📁 **ESTRUCTURA DEL PROYECTO**

```
prudencio/
├── backend/           # 🖥️  Servidor principal (FastAPI)
├── frontend/          # 🌐 Interfaz web y dashboard
├── arduino/           # 🔧 Código para microcontroladores
├── src/               # 📦 Módulos core del robot
├── config/            # ⚙️  Archivos de configuración
├── requirements/      # 📋 Dependencias Python
├── install/           # 🛠️  Scripts de instalación
├── tests/             # 🧪 Pruebas automatizadas
├── docs/              # 📚 Documentación técnica
├── static/            # 🎨 Recursos estáticos
├── logs/              # 📊 Archivos de log
└── docker-compose.yml # 🐳 Contenedores Docker
```

---

## 🎮 **USO BÁSICO**

### **Control Web**
1. Abrir http://localhost:8000
2. Usar el dashboard para:
   - Ver stream de video en tiempo real
   - Controlar movimiento del robot
   - Monitorear sensores
   - Configurar parámetros

### **Control por Voz**
```python
# Comandos de ejemplo
"Prudencio, muévete hacia adelante"
"Prudencio, detente"
"Prudencio, gira a la izquierda"
"Prudencio, activar modo automático"
```

### **API REST**
```bash
# Estado del robot
curl http://localhost:8000/api/v1/robot/status

# Mover robot
curl -X POST http://localhost:8000/api/v1/robot/move \
  -H "Content-Type: application/json" \
  -d '{"direction": "forward", "speed": 0.5}'

# Detener robot
curl -X POST http://localhost:8000/api/v1/robot/stop
```

### **WebSocket (Tiempo Real)**
```javascript
const ws = new WebSocket('ws://localhost:8000/ws');
ws.onmessage = (event) => {
    const data = JSON.parse(event.data);
    console.log('Robot status:', data);
};
```

---

## 🛠️ **CONFIGURACIÓN AVANZADA**

### **Hardware Soportado**
- **Microcontroladores**: Arduino Uno/Nano, ESP32, Raspberry Pi
- **Sensores**: Ultrasonido, LiDAR, cámaras USB/IP
- **Actuadores**: Motores DC, servos, LEDs
- **Comunicación**: USB Serial, WiFi, Bluetooth

### **Modos de Operación**
- **🎮 Manual**: Control directo por usuario
- **🤖 Semi-automático**: Asistencia de IA
- **🧠 Autónomo**: Navegación completamente autónoma
- **🔧 Simulación**: Pruebas sin hardware real

### **Personalización**
```bash
# Instalar dependencias específicas
pip install -e .[ai]          # IA completa
pip install -e .[audio]       # Audio y voz
pip install -e .[dev]         # Herramientas desarrollo
pip install -e .[all]         # Todo incluido
```

---

## 🐳 **DOCKER (RECOMENDADO)**

```bash
# Construir y ejecutar
docker-compose up --build

# Solo backend
docker-compose up backend

# Con persistencia
docker-compose -f docker-compose.yml -f docker-compose.prod.yml up
```

---

## 🧪 **DESARROLLO**

### **Ejecutar Tests**
```bash
# Tests básicos
python -m pytest tests/

# Tests con cobertura
python -m pytest tests/ --cov=backend --cov-report=html

# Verificar dependencias
python tests/backend/check_dependencies.py
```

### **Calidad de Código**
```bash
# Linting
flake8 backend/ src/
black backend/ src/
mypy backend/

# Pre-commit hooks
pre-commit install
pre-commit run --all-files
```

### **Documentación**
```bash
# Generar docs
cd docs/
mkdocs serve  # http://localhost:8001
```

---

## 📋 **COMANDOS ÚTILES**

```bash
# Verificar estado del sistema
python -c "from backend.config import check_system; check_system()"

# Calibrar sensores
python scripts/calibrate_sensors.py

# Resetear configuración
python scripts/reset_config.py

# Backup de datos
python scripts/backup_data.py

# Flashear Arduino
bash install/flash_arduino.sh
```

---

## 🤝 **CONTRIBUIR**

¡Las contribuciones son bienvenidas! Por favor:

1. 🍴 Fork el proyecto
2. 🌿 Crear una rama feature (`git checkout -b feature/AmazingFeature`)
3. 💾 Commit cambios (`git commit -m 'Add AmazingFeature'`)
4. 📤 Push a la rama (`git push origin feature/AmazingFeature`)
5. 🔀 Abrir Pull Request

### **Guías de Contribución**
- Seguir [PEP 8](https://pep8.org/) para Python
- Escribir tests para funciones nuevas
- Documentar APIs y funciones públicas
- Mantener compatibilidad con Python 3.8+

---

## 📚 **DOCUMENTACIÓN**

- 📖 **[Guía de Usuario](docs_new/usage_guide.md)**
- 🏗️ **[Arquitectura](docs_new/architecture.md)**
- 🛠️ **[Instalación Detallada](docs_new/setup_guide.md)**
- 🚀 **[Guía de Desarrollo](docs/README.md)**
- 🐳 **[Despliegue Docker](docs_new/deployment.md)**

---

## 🆘 **SOPORTE**

### **Problemas Comunes**
```bash
# Error de permisos puerto serial
sudo usermod -a -G dialout $USER
sudo chmod 666 /dev/ttyUSB0

# Error de dependencias
pip install -r requirements/requirements.txt --force-reinstall

# Error de OpenCV
sudo apt-get install libgl1-mesa-glx libglib2.0-0

# Limpiar instalación
rm -rf venv __pycache__ .pytest_cache
```

### **Obtener Ayuda**
- 🐛 **Issues**: [GitHub Issues](https://github.com/Pozos-Castillo-Yael-Elihu/prudencio/issues)
- 💬 **Discusiones**: [GitHub Discussions](https://github.com/Pozos-Castillo-Yael-Elihu/prudencio/discussions)
- 📧 **Email**: yael.pozos@example.com

---

## 📄 **LICENCIA**

Este proyecto está licenciado bajo la Licencia MIT - ver el archivo [LICENSE](LICENSE) para detalles.

---

## 👨‍💻 **AUTOR**

**YoyobubuXD (Yael Elihu Pozos Castillo)**
- 🐱 GitHub: [@Pozos-Castillo-Yael-Elihu](https://github.com/Pozos-Castillo-Yael-Elihu)
- 📧 Email: yael.pozos@example.com
- 🌐 Website: [prudencio.dev](https://prudencio.dev)

---

## 🙏 **AGRADECIMIENTOS**

- [FastAPI](https://fastapi.tiangolo.com/) - Framework web moderno
- [OpenCV](https://opencv.org/) - Visión por computadora
- [TensorFlow](https://tensorflow.org/) - Machine Learning
- [Arduino](https://arduino.cc/) - Plataforma de microcontroladores
- [ROS](https://ros.org/) - Framework robótico

---

## ⭐ **¿TE GUSTA EL PROYECTO?**

Si este proyecto te ha sido útil, no olvides darle una ⭐ en GitHub y compartirlo con otros desarrolladores interesados en robótica!

```bash
# Sígueme para más proyectos de robótica
git clone https://github.com/Pozos-Castillo-Yael-Elihu/prudencio.git
cd prudencio && git remote add upstream https://github.com/Pozos-Castillo-Yael-Elihu/prudencio.git
```

---

*Última actualización: Agosto 2025*
