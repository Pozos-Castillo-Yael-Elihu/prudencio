# 📦 **GUÍA DE REQUIREMENTS - PROYECTO PRUDENCIO**

Este directorio contiene diferentes archivos de requirements optimizados para diferentes casos de uso.

## 📋 **ARCHIVOS DISPONIBLES**

### 🚀 **RECOMENDADO PARA LA MAYORÍA DE CASOS**
```bash
requirements_production.txt  # ⭐ NUEVO - Balanceado y optimizado
```
- **Tamaño:** ~1.5GB
- **Funcionalidad:** Completa con optimizaciones
- **Uso:** Producción, desarrollo, demostración

### 🔧 **OTROS ARCHIVOS**

#### `requirements.txt` 
- **Descripción:** Archivo original completo
- **Tamaño:** ~3GB+ 
- **Contiene:** Todas las dependencias incluyendo TensorFlow + PyTorch
- **Usar cuando:** Necesites máxima compatibilidad y todas las funciones

#### `requirements_optimized.txt`
- **Descripción:** Versión súper ligera
- **Tamaño:** ~500MB
- **Contiene:** Solo dependencias core esenciales
- **Usar cuando:** Recursos limitados, contenedores, pruebas rápidas

#### `dev.txt`
- **Descripción:** Herramientas de desarrollo
- **Contiene:** pytest, flake8, black, mypy, etc.
- **Usar cuando:** Desarrollo, testing, linting

#### `docs.txt`
- **Descripción:** Herramientas de documentación
- **Contiene:** mkdocs, sphinx, diagrams, etc.
- **Usar cuando:** Generar documentación

---

## 🎯 **GUÍA DE INSTALACIÓN**

### **🚀 INSTALACIÓN BÁSICA (RECOMENDADA)**
```bash
# Para la mayoría de usuarios
pip install -r requirements/requirements_production.txt
```

### **⚡ INSTALACIÓN SÚPER LIGERA**
```bash
# Para recursos limitados o contenedores
pip install -r requirements/requirements_optimized.txt
```

### **🔧 INSTALACIÓN COMPLETA**
```bash
# Para máxima funcionalidad (pesado)
pip install -r requirements/requirements.txt
```

### **🧪 INSTALACIÓN DE DESARROLLO**
```bash
# Para desarrolladores
pip install -r requirements/requirements_production.txt
pip install -r requirements/dev.txt
```

### **📚 CON HERRAMIENTAS DE DOCUMENTACIÓN**
```bash
# Para generar documentación
pip install -r requirements/requirements_production.txt
pip install -r requirements/docs.txt
```

---

## 🔄 **ESCENARIOS ESPECÍFICOS**

### **🐳 CONTENEDORES DOCKER**
```dockerfile
# Usar versión optimizada para reducir tamaño de imagen
COPY requirements/requirements_optimized.txt .
RUN pip install -r requirements_optimized.txt
```

### **🥧 RASPBERRY PI**
```bash
# Descomentar dependencias de RPi en requirements_production.txt
pip install -r requirements/requirements_production.txt
```

### **☁️ DESPLIEGUE EN LA NUBE**
```bash
# Para AWS, Google Cloud, Azure
pip install -r requirements/requirements_production.txt
```

### **🧪 CI/CD Y TESTING**
```bash
# Para pipelines automatizados
pip install -r requirements/requirements_optimized.txt
pip install -r requirements/dev.txt
```

---

## ⚙️ **CONFIGURACIÓN DEL SISTEMA**

### **Ubuntu/Debian**
```bash
sudo apt-get update
sudo apt-get install -y \
    build-essential \
    cmake \
    libopenblas-dev \
    liblapack-dev \
    libx11-dev \
    libgtk-3-dev \
    ffmpeg \
    libasound2-dev \
    libportaudio2 \
    libportaudiocpp0 \
    portaudio19-dev \
    python3-tk
```

### **macOS**
```bash
brew install portaudio
brew install cmake
```

### **Windows**
```powershell
# Instalar Visual Studio Build Tools
# Descargar pre-compilados de dlib desde:
# https://pypi.org/project/dlib/#files
```

---

## 🔧 **DEPENDENCIAS OPCIONALES**

### **IA AVANZADA**
Si necesitas funcionalidades específicas, descomenta en `requirements_production.txt`:
- `deepface` - Detección de emociones
- `mediapipe` - Pipelines ML de Google  
- `torch` - Alternativa a TensorFlow

### **HARDWARE ESPECÍFICO**
- `RPi.GPIO` - Para Raspberry Pi
- `Adafruit-*` - Para hardware Adafruit
- `inputs` - Alternativa a pygame para joystick

---

## ❗ **SOLUCIÓN DE PROBLEMAS**

### **Error de instalación de dlib/face-recognition**
```bash
# Instalar dependencias del sistema primero
sudo apt-get install build-essential cmake libopenblas-dev liblapack-dev

# O usar wheel pre-compilado
pip install --no-cache-dir dlib
```

### **Error de audio en Linux**
```bash
sudo apt-get install libasound2-dev libportaudio2 portaudio19-dev
```

### **Error de tkinter**
```bash
sudo apt-get install python3-tk
```

### **Conflictos de versiones**
```bash
# Limpiar entorno virtual y reinstalar
pip uninstall -y -r requirements.txt
pip install -r requirements/requirements_production.txt
```

---

## 📊 **COMPARACIÓN DE ARCHIVOS**

| Archivo | Tamaño | IA Completa | GUI | Audio | Hardware | Desarrollo |
|---------|---------|-------------|-----|-------|----------|------------|
| `requirements.txt` | ~3GB | ✅ | ✅ | ✅ | ✅ | ❌ |
| `requirements_production.txt` | ~1.5GB | ✅ | ✅ | ✅ | ⚠️ | ❌ |
| `requirements_optimized.txt` | ~500MB | ⚠️ | ✅ | ⚠️ | ❌ | ❌ |
| `dev.txt` | ~100MB | ❌ | ❌ | ❌ | ❌ | ✅ |
| `docs.txt` | ~200MB | ❌ | ❌ | ❌ | ❌ | ✅ |

**Leyenda:** ✅ Completo, ⚠️ Básico, ❌ No incluido

---

## 🆘 **SOPORTE**

Si tienes problemas con las dependencias:

1. **Verifica** que tengas Python 3.8+ instalado
2. **Instala** las dependencias del sistema primero
3. **Usa** `requirements_production.txt` como primera opción
4. **Consulta** los logs de error para dependencias específicas
5. **Abre** un issue en el repositorio si el problema persiste

---

**💡 TIP:** Usa siempre un entorno virtual para evitar conflictos:
```bash
python -m venv venv
source venv/bin/activate  # Linux/macOS
# o
venv\Scripts\activate     # Windows
```
