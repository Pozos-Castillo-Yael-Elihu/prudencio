# 🤖 PRUDENCIO - Sistema de Control de Robot v2.0

Sistema avanzado de control robótico con interfaz gráfica mejorada, detección automática de cámara del dispositivo y organización por páginas.

## 🆕 Nuevas Características v2.0

### 📷 **Detección Automática de Cámara**
- Detección automática de todas las cámaras disponibles en el sistema
- Uso de cámara del dispositivo en modo simulación
- Cambio dinámico entre cámaras disponibles
- Configuración avanzada de resolución y FPS
- Captura de frames con timestamp

### 📑 **Interfaz Organizada por Páginas**
- **🎮 Control Principal**: Cámara, detecciones, controles de movimiento
- **⚙️ Configuración Avanzada**: Parámetros de IA y robot
- **📊 Diagnósticos**: Estadísticas y logs del sistema
- **ℹ️ Acerca de**: Información del sistema y herramientas

### 🚗 **Modos de Operación Mejorados**
- **Modo Autónomo**: Navegación inteligente automática
- **Modo Demostración**: Uso de mapa precargado para demostraciones
- Botones dedicados para cambio rápido de modo
- Indicadores visuales del modo activo

### 🎮 **Controles de Robot Avanzados**
- Panel de controles direccionales mejorado
- Control de velocidad con slider
- Parada de emergencia accesible
- Comandos de movimiento con timeout configurable

### 📊 **Monitoreo y Diagnósticos**
- Estadísticas en tiempo real (FPS, CPU, RAM)
- Contadores de detecciones
- Logs del sistema con filtros
- Test de rendimiento integrado
- Exportación de configuración

## 🚀 Inicio Rápido

### 1. Ejecutar con Script Automático
```bash
cd /path/to/Prudencio
./start.sh
```

### 2. Instalación Manual de Dependencias
```bash
# Instalar dependencias del sistema (Ubuntu/Debian)
sudo apt-get update
sudo apt-get install python3-tk

# Instalar dependencias de Python
pip3 install -r requirements.txt
```

### 3. Ejecutar Manualmente
```bash
cd backend
python3 launch_gui.py
```

## 📋 Dependencias

### Dependencias Principales
- **Python 3.8+**
- **OpenCV** (`opencv-python`) - Procesamiento de video
- **NumPy** - Operaciones numéricas
- **Pillow** - Manipulación de imágenes
- **Matplotlib** - Visualización de datos
- **Requests** - Comunicación HTTP
- **psutil** - Monitoreo del sistema
- **FastAPI** - Backend API
- **tkinter** - Interfaz gráfica (incluido con Python)

### Dependencias Opcionales
- **face-recognition** - Reconocimiento facial avanzado
- **torch/torchvision** - Machine learning avanzado
- **pyttsx3** - Text-to-speech

## 📖 Uso de la Interfaz

### Página de Control Principal
1. **📹 Vista de Cámara**
   - Visualización en tiempo real
   - Información de FPS y resolución
   - Controles de cámara (cambio, configuración, captura)

2. **🔍 Detecciones**
   - Pestañas para objetos, caras y emociones
   - Lista en tiempo real de detecciones
   - Estadísticas de detección

3. **🎮 Controles de Movimiento**
   - Botones direccionales
   - Control de velocidad
   - Comandos con timeout

### Página de Configuración Avanzada
- **🧠 Configuración de IA**: Umbral de confianza, frecuencia de detección
- **🤖 Configuración del Robot**: Velocidad máxima, parámetros de movimiento
- **✅ Aplicar Configuración**: Guardar cambios al sistema

### Página de Diagnósticos
- **📈 Estadísticas**: FPS, CPU, RAM, uptime
- **📝 Logs**: Visualización filtrable de logs del sistema
- **🔄 Herramientas**: Actualizar, limpiar logs

### Página Acerca de
- **📋 Información del Sistema**: Versión, plataforma, componentes
- **🔄 Reiniciar Sistema**: Reinicio controlado
- **📊 Test de Rendimiento**: Análisis de rendimiento
- **💾 Exportar Configuración**: Guardar configuración actual

## 🔧 Configuración

### Modo Simulación
- Detecta automáticamente cámaras del dispositivo
- Permite cambio entre cámaras disponibles
- Configuración de resolución y FPS
- Captura de imágenes con timestamp

### Modo Hardware Real
- Conexión directa con robot físico
- Control de motores y servos
- Comunicación serie con Arduino/microcontroladores

## 🎯 Características Técnicas

### Arquitectura
- **Frontend**: Tkinter con distribución por páginas
- **Backend**: FastAPI con endpoints RESTful
- **Cámara**: OpenCV con detección automática
- **IA**: Modelos de detección de objetos, caras y emociones
- **Comunicación**: HTTP/REST entre frontend y backend

### Rendimiento
- Actualización de cámara hasta 30 FPS
- Detecciones en tiempo real
- Monitoreo de recursos del sistema
- Logging detallado para debugging

### Compatibilidad
- **Linux**: Ubuntu, Debian, Fedora, Arch
- **Windows**: 10/11 con Python 3.8+
- **macOS**: 10.15+ con Python 3.8+
- **Cámaras**: USB, webcam integrada, CSI

## 🐛 Solución de Problemas

### Cámara No Detectada (Modo Simulación)
1. Verificar que la cámara esté conectada
2. Comprobar permisos de acceso a la cámara
3. Cerrar otras aplicaciones que usen la cámara
4. Usar el botón "🔄 Cambiar Cámara" para probar otras

### Error de Dependencias
1. Ejecutar `./start.sh --check` para verificar dependencias
2. Instalar manualmente: `pip3 install -r requirements.txt`
3. Para Ubuntu/Debian: `sudo apt-get install python3-tk`

### Backend No Responde
1. Verificar que no hay otros procesos usando el puerto 8000
2. Revisar logs en la página de Diagnósticos
3. Reiniciar el sistema desde la interfaz

## 📝 Registro de Cambios

### v2.0.0
- ✅ Detección automática de cámara del dispositivo
- ✅ Interfaz organizada por páginas con notebook
- ✅ Botones para modo autónomo y demostración  
- ✅ Configuración avanzada de IA y robot
- ✅ Diagnósticos y estadísticas en tiempo real
- ✅ Controles mejorados de cámara
- ✅ Script de inicio automático mejorado
- ✅ Manejo robusto de dependencias opcionales

### v1.0.0
- Control básico de robot
- Detección de objetos y caras
- Interfaz gráfica simple
- API REST básica

## 🤝 Contribuir

1. Fork el repositorio
2. Crear rama para feature (`git checkout -b feature/nueva-caracteristica`)
3. Commit cambios (`git commit -am 'Agregar nueva característica'`)
4. Push a la rama (`git push origin feature/nueva-caracteristica`)
5. Crear Pull Request

## 📄 Licencia

Este proyecto está bajo la Licencia MIT. Ver archivo `LICENSE` para detalles.

## 👨‍💻 Autor

**YoyobubuXD** - Sistema de Control Robótico Prudencio

---

🤖 **¡Disfruta controlando tu robot con Prudencio v2.0!** 🤖
