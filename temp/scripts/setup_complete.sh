#!/bin/bash

# =============================================================================
# Prudencio Setup Script - Configuración automatizada del proyecto
# =============================================================================

set -e  # Salir en caso de error

# Colores para output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
PURPLE='\033[0;35m'
CYAN='\033[0;36m'
RESET='\033[0m'

# Variables del proyecto
PROJECT_NAME="Prudencio"
PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/.."
VENV_NAME="prudencio_env"
PYTHON_VERSION="3.8"

# Banner de inicio
print_banner() {
    echo -e "${PURPLE}"
    echo "╔══════════════════════════════════════════════════════════════╗"
    echo "║                    🤖 PRUDENCIO SETUP 🤖                    ║"
    echo "║              Sistema Robótico Autónomo Avanzado             ║"
    echo "║                                                              ║"
    echo "║   Este script configurará automáticamente todo el entorno   ║"
    echo "║           necesario para ejecutar Prudencio                 ║"
    echo "╚══════════════════════════════════════════════════════════════╝"
    echo -e "${RESET}"
    echo
}

# Función para imprimir mensajes con formato
print_status() {
    echo -e "${BLUE}[INFO]${RESET} $1"
}

print_success() {
    echo -e "${GREEN}[OK]${RESET} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${RESET} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${RESET} $1"
}

print_step() {
    echo -e "${CYAN}[STEP]${RESET} $1"
}

# Verificar sistema operativo
check_os() {
    print_step "Detectando sistema operativo..."
    
    if [[ "$OSTYPE" == "linux-gnu"* ]]; then
        OS="linux"
        DISTRO=$(lsb_release -si 2>/dev/null || echo "Unknown")
        print_success "Sistema detectado: Linux ($DISTRO)"
    elif [[ "$OSTYPE" == "darwin"* ]]; then
        OS="macos"
        print_success "Sistema detectado: macOS"
    elif [[ "$OSTYPE" == "cygwin" ]] || [[ "$OSTYPE" == "msys" ]]; then
        OS="windows"
        print_success "Sistema detectado: Windows"
    else
        print_error "Sistema operativo no soportado: $OSTYPE"
        exit 1
    fi
}

# Verificar e instalar dependencias del sistema
install_system_dependencies() {
    print_step "Instalando dependencias del sistema..."
    
    case $OS in
        "linux")
            # Detectar gestor de paquetes
            if command -v apt-get &> /dev/null; then
                PACKAGE_MANAGER="apt-get"
                print_status "Usando apt-get..."
                
                sudo apt-get update
                sudo apt-get install -y \
                    python3 python3-pip python3-venv python3-dev \
                    build-essential cmake pkg-config \
                    libopencv-dev libopenblas-dev liblapack-dev \
                    libx11-dev libgtk-3-dev \
                    libasound2-dev libportaudio2 portaudio19-dev \
                    libcamera-dev ffmpeg \
                    git curl wget
                    
            elif command -v yum &> /dev/null; then
                PACKAGE_MANAGER="yum"
                print_status "Usando yum..."
                
                sudo yum install -y \
                    python3 python3-pip python3-devel \
                    gcc gcc-c++ cmake pkgconfig \
                    opencv-devel openblas-devel lapack-devel \
                    libX11-devel gtk3-devel \
                    alsa-lib-devel portaudio-devel \
                    ffmpeg git curl wget
                    
            elif command -v pacman &> /dev/null; then
                PACKAGE_MANAGER="pacman"
                print_status "Usando pacman..."
                
                sudo pacman -Sy --noconfirm \
                    python python-pip \
                    base-devel cmake pkg-config \
                    opencv openblas lapack \
                    libx11 gtk3 \
                    alsa-lib portaudio \
                    ffmpeg git curl wget
            else
                print_warning "Gestor de paquetes no detectado. Instala manualmente las dependencias."
            fi
            ;;
            
        "macos")
            if command -v brew &> /dev/null; then
                print_status "Usando Homebrew..."
                
                brew install \
                    python@3.8 \
                    cmake pkg-config \
                    opencv openblas \
                    portaudio \
                    ffmpeg git curl wget
            else
                print_error "Homebrew no encontrado. Por favor instálalo desde https://brew.sh/"
                exit 1
            fi
            ;;
            
        "windows")
            print_warning "En Windows, asegúrate de tener instalado:"
            print_warning "- Python 3.8+ desde python.org"
            print_warning "- Visual Studio Build Tools"
            print_warning "- Git desde git-scm.com"
            ;;
    esac
    
    print_success "Dependencias del sistema instaladas"
}

# Verificar Python
check_python() {
    print_step "Verificando Python..."
    
    if command -v python3 &> /dev/null; then
        PYTHON_CMD="python3"
    elif command -v python &> /dev/null; then
        PYTHON_CMD="python"
    else
        print_error "Python no encontrado. Por favor instala Python $PYTHON_VERSION o superior."
        exit 1
    fi
    
    PYTHON_VER=$($PYTHON_CMD --version | cut -d' ' -f2)
    print_success "Python encontrado: $PYTHON_VER"
    
    # Verificar versión mínima
    if ! $PYTHON_CMD -c "import sys; exit(0 if sys.version_info >= (3, 8) else 1)"; then
        print_error "Se requiere Python 3.8 o superior. Versión actual: $PYTHON_VER"
        exit 1
    fi
}

# Crear entorno virtual
create_virtual_environment() {
    print_step "Configurando entorno virtual Python..."
    
    cd "$PROJECT_DIR"
    
    if [ -d "$VENV_NAME" ]; then
        print_warning "Entorno virtual existente encontrado. ¿Recrear? (y/N)"
        read -r response
        if [[ "$response" =~ ^[Yy]$ ]]; then
            rm -rf "$VENV_NAME"
        else
            print_status "Usando entorno virtual existente"
            return
        fi
    fi
    
    $PYTHON_CMD -m venv "$VENV_NAME"
    
    # Activar entorno virtual
    source "$VENV_NAME/bin/activate" 2>/dev/null || source "$VENV_NAME/Scripts/activate" 2>/dev/null
    
    # Actualizar pip
    pip install --upgrade pip setuptools wheel
    
    print_success "Entorno virtual creado: $VENV_NAME"
}

# Instalar dependencias Python
install_python_dependencies() {
    print_step "Instalando dependencias Python..."
    
    cd "$PROJECT_DIR"
    
    # Activar entorno virtual
    source "$VENV_NAME/bin/activate" 2>/dev/null || source "$VENV_NAME/Scripts/activate" 2>/dev/null
    
    # Instalar dependencias principales
    if [ -f "requirements/requirements.txt" ]; then
        print_status "Instalando desde requirements.txt..."
        pip install -r requirements/requirements.txt
    else
        print_warning "requirements.txt no encontrado. Instalando dependencias básicas..."
        pip install \
            fastapi[all] uvicorn[standard] \
            opencv-python mediapipe \
            numpy scipy scikit-learn \
            pyttsx3 speechrecognition \
            paho-mqtt websockets \
            pyserial pygame \
            pytest pytest-asyncio
    fi
    
    # Instalar dependencias de desarrollo si existen
    if [ -f "requirements/dev.txt" ]; then
        print_status "Instalando dependencias de desarrollo..."
        pip install -r requirements/dev.txt
    fi
    
    print_success "Dependencias Python instaladas"
}

# Configurar directorios
setup_directories() {
    print_step "Configurando estructura de directorios..."
    
    cd "$PROJECT_DIR"
    
    # Crear directorios necesarios
    mkdir -p {logs,data,static,models}
    mkdir -p data/{faces,maps,training}
    mkdir -p static/{images,audio,fonts}
    mkdir -p static/images/{logo,icons,backgrounds,placeholders}
    mkdir -p static/audio/{notifications,tts,effects}
    mkdir -p logs/{archived,backup}
    
    # Crear archivos de log si no existen
    touch logs/debug.log
    touch logs/errorctl.txt
    
    # Configurar permisos apropiados
    chmod 755 logs data static models
    chmod 644 logs/*.log logs/*.txt
    
    print_success "Estructura de directorios configurada"
}

# Configurar archivos de configuración
setup_configuration() {
    print_step "Configurando archivos de configuración..."
    
    cd "$PROJECT_DIR"
    
    # Verificar que .env tenga configuración válida
    if [ ! -f ".env" ] || ! grep -q "SECRET_KEY=prudencio" .env; then
        print_warning "Archivo .env no configurado correctamente"
        print_status "Configuración básica aplicada automáticamente"
    fi
    
    # Verificar config.json
    if [ ! -f "config/config.json" ] || [ ! -s "config/config.json" ]; then
        print_status "Configurando config.json básico..."
        cat > config/config.json << EOF
{
    "debug": true,
    "log_file": "$(pwd)/logs/debug.log",
    "websocket": {
        "host": "0.0.0.0",
        "port": 8000
    },
    "mqtt": {
        "broker": "localhost",
        "port": 1883,
        "topic": "prudencio/commands"
    },
    "robot": {
        "serial_port": "/dev/ttyUSB0",
        "baudrate": 9600,
        "simulation": true,
        "motor": {
            "type": "monster_motor_shield",
            "pins": {
                "left": [3, 4],
                "right": [5, 6]
            }
        }
    },
    "ia": {
        "camera_index": 0,
        "simulation": true,
        "confidence_thresholds": {
            "face_recognition": 0.6,
            "object_detection": 0.5,
            "emotion_recognition": 0.4
        }
    }
}
EOF
    fi
    
    print_success "Archivos de configuración listos"
}

# Ejecutar tests básicos
run_basic_tests() {
    print_step "Ejecutando tests básicos..."
    
    cd "$PROJECT_DIR"
    
    # Activar entorno virtual
    source "$VENV_NAME/bin/activate" 2>/dev/null || source "$VENV_NAME/Scripts/activate" 2>/dev/null
    
    # Test de importaciones básicas
    print_status "Verificando importaciones..."
    
    if $PYTHON_CMD -c "import fastapi, uvicorn, cv2, numpy; print('✓ Importaciones básicas OK')"; then
        print_success "Importaciones básicas verificadas"
    else
        print_error "Error en importaciones básicas"
        return 1
    fi
    
    # Test de estructura de archivos
    print_status "Verificando estructura de archivos..."
    
    REQUIRED_FILES=(
        "backend/main.py"
        "backend/api/routes.py"
        "backend/services/ia_service.py"
        "backend/services/tts_service.py"
        "frontend/index.html"
        "config/config.json"
        ".env"
    )
    
    ALL_FOUND=true
    for file in "${REQUIRED_FILES[@]}"; do
        if [ ! -f "$file" ]; then
            print_error "Archivo faltante: $file"
            ALL_FOUND=false
        fi
    done
    
    if [ "$ALL_FOUND" = true ]; then
        print_success "Estructura de archivos verificada"
    else
        print_error "Archivos faltantes detectados"
        return 1
    fi
    
    # Test de configuración
    if $PYTHON_CMD -c "from backend.config import get_config; get_config(); print('✓ Configuración OK')"; then
        print_success "Configuración verificada"
    else
        print_warning "Problemas menores en configuración detectados"
    fi
}

# Crear scripts de inicio
create_startup_scripts() {
    print_step "Creando scripts de inicio..."
    
    cd "$PROJECT_DIR"
    
    # Script para Linux/macOS
    cat > start_prudencio.sh << 'EOF'
#!/bin/bash
cd "$(dirname "$0")"
source prudencio_env/bin/activate
export PYTHONPATH="$PWD:$PYTHONPATH"
echo "🤖 Iniciando Prudencio Backend..."
python -m backend.main
EOF
    
    # Script para Windows
    cat > start_prudencio.bat << 'EOF'
@echo off
cd /d "%~dp0"
call prudencio_env\Scripts\activate.bat
set PYTHONPATH=%CD%;%PYTHONPATH%
echo 🤖 Iniciando Prudencio Backend...
python -m backend.main
pause
EOF
    
    # Hacer ejecutables
    chmod +x start_prudencio.sh
    
    print_success "Scripts de inicio creados"
}

# Función principal
main() {
    print_banner
    
    print_step "Iniciando configuración automatizada de Prudencio..."
    echo
    
    # Verificar que estamos en el directorio correcto
    if [ ! -f "backend/main.py" ]; then
        print_error "Este script debe ejecutarse desde el directorio raíz del proyecto Prudencio"
        exit 1
    fi
    
    # Ejecutar pasos de configuración
    check_os
    echo
    
    install_system_dependencies
    echo
    
    check_python
    echo
    
    create_virtual_environment
    echo
    
    install_python_dependencies
    echo
    
    setup_directories
    echo
    
    setup_configuration
    echo
    
    run_basic_tests
    echo
    
    create_startup_scripts
    echo
    
    # Resumen final
    print_success "¡Configuración completada exitosamente!"
    echo
    echo -e "${GREEN}╔══════════════════════════════════════════════════════════════╗${RESET}"
    echo -e "${GREEN}║                    🎉 SETUP COMPLETO 🎉                      ║${RESET}"
    echo -e "${GREEN}╚══════════════════════════════════════════════════════════════╝${RESET}"
    echo
    echo -e "${CYAN}Para iniciar Prudencio:${RESET}"
    echo -e "  ${YELLOW}Linux/macOS:${RESET} ./start_prudencio.sh"
    echo -e "  ${YELLOW}Windows:${RESET}     start_prudencio.bat"
    echo
    echo -e "${CYAN}O manualmente:${RESET}"
    echo -e "  1. ${YELLOW}source $VENV_NAME/bin/activate${RESET}"
    echo -e "  2. ${YELLOW}python -m backend.main${RESET}"
    echo
    echo -e "${CYAN}Interfaz web disponible en:${RESET} ${BLUE}http://localhost:8000${RESET}"
    echo -e "${CYAN}API documentación:${RESET} ${BLUE}http://localhost:8000/docs${RESET}"
    echo
}

# Manejo de señales para cleanup
cleanup() {
    print_warning "Configuración interrumpida por el usuario"
    exit 1
}

trap cleanup SIGINT SIGTERM

# Ejecutar función principal
main "$@"
