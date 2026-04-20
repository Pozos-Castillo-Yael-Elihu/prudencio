#!/bin/bash

# =============================================================================
# SCRIPT DE INSTALACIÓN MEJORADO PARA PRUDENCIO
# =============================================================================
# Este script instala y configura automáticamente todo el entorno de Prudencio
# con opciones optimizadas para diferentes casos de uso.
#
# Uso: ./install/setup_improved.sh [opciones]
# =============================================================================

set -e  # Salir si hay algún error

# Colores para output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
PURPLE='\033[0;35m'
CYAN='\033[0;36m'
NC='\033[0m' # No Color

# Variables globales
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
PYTHON_VERSION="3.9"
INSTALL_TYPE="full"
USE_CASE="general"
SKIP_DEPENDENCIES=false
VERBOSE=false

# Funciones de utilidad
print_header() {
    echo -e "${BLUE}================================${NC}"
    echo -e "${BLUE}$1${NC}"
    echo -e "${BLUE}================================${NC}"
}

print_success() {
    echo -e "${GREEN}✅ $1${NC}"
}

print_warning() {
    echo -e "${YELLOW}⚠️ $1${NC}"
}

print_error() {
    echo -e "${RED}❌ $1${NC}"
}

print_info() {
    echo -e "${CYAN}ℹ️ $1${NC}"
}

print_step() {
    echo -e "${PURPLE}▶️ $1${NC}"
}

log_verbose() {
    if [ "$VERBOSE" = true ]; then
        echo -e "${CYAN}[VERBOSE] $1${NC}"
    fi
}

# Función de ayuda
show_help() {
    echo "🤖 Script de Instalación de Prudencio Robot"
    echo ""
    echo "Uso: $0 [OPCIONES]"
    echo ""
    echo "OPCIONES:"
    echo "  -t, --type TYPE        Tipo de instalación (full|minimal|dev) [default: full]"
    echo "  -u, --use-case CASE    Caso de uso específico (education|industrial|research) [default: general]"
    echo "  -s, --skip-deps        Omitir instalación de dependencias del sistema"
    echo "  -v, --verbose          Modo verbose"
    echo "  -h, --help             Mostrar esta ayuda"
    echo ""
    echo "TIPOS DE INSTALACIÓN:"
    echo "  full     - Instalación completa con todas las funcionalidades"
    echo "  minimal  - Instalación mínima solo con funciones core"
    echo "  dev      - Instalación para desarrollo con herramientas adicionales"
    echo ""
    echo "CASOS DE USO:"
    echo "  education   - Optimizado para entornos educativos"
    echo "  industrial  - Optimizado para aplicaciones industriales"
    echo "  research    - Optimizado para investigación"
    echo "  general     - Configuración general balanceada"
    echo ""
    echo "EJEMPLOS:"
    echo "  $0 --type dev --use-case research --verbose"
    echo "  $0 -t minimal -u education"
    echo ""
}

# Parsear argumentos
parse_arguments() {
    while [[ $# -gt 0 ]]; do
        case $1 in
            -t|--type)
                INSTALL_TYPE="$2"
                shift 2
                ;;
            -u|--use-case)
                USE_CASE="$2"
                shift 2
                ;;
            -s|--skip-deps)
                SKIP_DEPENDENCIES=true
                shift
                ;;
            -v|--verbose)
                VERBOSE=true
                shift
                ;;
            -h|--help)
                show_help
                exit 0
                ;;
            *)
                print_error "Opción desconocida: $1"
                show_help
                exit 1
                ;;
        esac
    done
}

# Detectar sistema operativo
detect_os() {
    if [[ "$OSTYPE" == "linux-gnu"* ]]; then
        if [ -f /etc/debian_version ]; then
            OS="debian"
            PKG_MANAGER="apt"
        elif [ -f /etc/redhat-release ]; then
            OS="redhat"
            PKG_MANAGER="yum"
        elif [ -f /etc/arch-release ]; then
            OS="arch"
            PKG_MANAGER="pacman"
        else
            OS="linux"
            PKG_MANAGER="unknown"
        fi
    elif [[ "$OSTYPE" == "darwin"* ]]; then
        OS="macos"
        PKG_MANAGER="brew"
    elif [[ "$OSTYPE" == "msys" ]] || [[ "$OSTYPE" == "cygwin" ]]; then
        OS="windows"
        PKG_MANAGER="choco"
    else
        OS="unknown"
        PKG_MANAGER="unknown"
    fi
    
    log_verbose "Sistema detectado: $OS con $PKG_MANAGER"
}

# Verificar prerequisitos
check_prerequisites() {
    print_step "Verificando prerequisitos..."
    
    # Verificar Python
    if command -v python3 &> /dev/null; then
        PYTHON_CMD="python3"
        PYTHON_CURRENT=$(python3 --version 2>&1 | cut -d' ' -f2 | cut -d'.' -f1,2)
        print_success "Python $PYTHON_CURRENT encontrado"
    else
        print_error "Python 3 no encontrado. Instalar Python 3.9+ primero."
        exit 1
    fi
    
    # Verificar pip
    if ! command -v pip3 &> /dev/null; then
        print_error "pip3 no encontrado. Instalar pip primero."
        exit 1
    fi
    
    # Verificar git
    if ! command -v git &> /dev/null; then
        print_warning "Git no encontrado. Algunas funcionalidades pueden estar limitadas."
    fi
    
    # Verificar espacio en disco
    AVAILABLE_SPACE=$(df "$PROJECT_ROOT" | awk 'NR==2 {print $4}')
    REQUIRED_SPACE=1048576  # 1GB en KB
    
    if [ "$AVAILABLE_SPACE" -lt "$REQUIRED_SPACE" ]; then
        print_error "Espacio insuficiente en disco. Se requieren al menos 1GB."
        exit 1
    fi
    
    print_success "Prerequisitos verificados"
}

# Instalar dependencias del sistema
install_system_dependencies() {
    if [ "$SKIP_DEPENDENCIES" = true ]; then
        print_info "Omitiendo instalación de dependencias del sistema"
        return
    fi
    
    print_step "Instalando dependencias del sistema..."
    
    case $PKG_MANAGER in
        apt)
            sudo apt update
            sudo apt install -y \
                python3-dev \
                python3-pip \
                python3-venv \
                build-essential \
                cmake \
                pkg-config \
                libjpeg-dev \
                libpng-dev \
                libtiff-dev \
                libavcodec-dev \
                libavformat-dev \
                libswscale-dev \
                libv4l-dev \
                libxvidcore-dev \
                libx264-dev \
                libgtk-3-dev \
                libatlas-base-dev \
                gfortran \
                portaudio19-dev \
                espeak \
                espeak-data \
                libespeak1 \
                libespeak-dev \
                ffmpeg
            ;;
        brew)
            brew update
            brew install \
                python@3.9 \
                cmake \
                pkg-config \
                jpeg \
                libpng \
                libtiff \
                opencv \
                portaudio \
                espeak \
                ffmpeg
            ;;
        yum)
            sudo yum update -y
            sudo yum groupinstall -y "Development Tools"
            sudo yum install -y \
                python3-devel \
                python3-pip \
                cmake \
                pkg-config \
                libjpeg-turbo-devel \
                libpng-devel \
                libtiff-devel \
                opencv-devel \
                portaudio-devel \
                espeak \
                ffmpeg
            ;;
        *)
            print_warning "Gestor de paquetes no soportado. Instalar dependencias manualmente."
            ;;
    esac
    
    print_success "Dependencias del sistema instaladas"
}

# Crear entorno virtual
create_virtual_environment() {
    print_step "Creando entorno virtual..."
    
    cd "$PROJECT_ROOT"
    
    if [ -d "venv" ]; then
        print_info "Entorno virtual existente encontrado. Eliminando..."
        rm -rf venv
    fi
    
    python3 -m venv venv
    source venv/bin/activate
    
    # Actualizar pip
    pip install --upgrade pip setuptools wheel
    
    print_success "Entorno virtual creado y activado"
}

# Instalar dependencias Python
install_python_dependencies() {
    print_step "Instalando dependencias Python..."
    
    cd "$PROJECT_ROOT"
    source venv/bin/activate
    
    # Seleccionar archivo de requirements según el tipo de instalación
    case $INSTALL_TYPE in
        minimal)
            REQUIREMENTS_FILE="requirements/requirements_optimized.txt"
            ;;
        dev)
            REQUIREMENTS_FILE="requirements/dev.txt"
            ;;
        full|*)
            REQUIREMENTS_FILE="requirements/requirements.txt"
            ;;
    esac
    
    if [ -f "$REQUIREMENTS_FILE" ]; then
        print_info "Instalando desde $REQUIREMENTS_FILE"
        pip install -r "$REQUIREMENTS_FILE"
    else
        print_error "Archivo de requirements no encontrado: $REQUIREMENTS_FILE"
        exit 1
    fi
    
    # Instalar dependencias específicas del caso de uso
    case $USE_CASE in
        education)
            pip install jupyter notebook ipywidgets
            ;;
        industrial)
            pip install influxdb-client grafana-api
            ;;
        research)
            pip install tensorboard wandb mlflow
            ;;
    esac
    
    print_success "Dependencias Python instaladas"
}

# Configurar archivos de configuración
setup_configuration() {
    print_step "Configurando archivos de configuración..."
    
    cd "$PROJECT_ROOT"
    
    # Crear directorio de configuración si no existe
    mkdir -p config
    mkdir -p logs
    mkdir -p data
    mkdir -p static
    
    # Crear archivo de configuración específico para el caso de uso
    CONFIG_FILE="config/config_${USE_CASE}.json"
    
    cat > "$CONFIG_FILE" << EOF
{
    "debug": true,
    "install_type": "$INSTALL_TYPE",
    "use_case": "$USE_CASE",
    "log_file": "logs/debug.log",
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
        "simulation_mode": true,
        "motor": {
            "type": "monster_motor_shield",
            "pins": {
                "left": [3, 4],
                "right": [5, 6]
            }
        }
    },
    "ai": {
        "models_path": "models/",
        "enable_face_recognition": $([ "$INSTALL_TYPE" = "full" ] && echo "true" || echo "false"),
        "enable_object_detection": true,
        "enable_emotion_detection": $([ "$INSTALL_TYPE" = "full" ] && echo "true" || echo "false")
    },
    "features": {
        "fleet_management": $([ "$USE_CASE" = "industrial" ] && echo "true" || echo "false"),
        "cloud_integration": $([ "$INSTALL_TYPE" = "full" ] && echo "true" || echo "false"),
        "webhooks": $([ "$INSTALL_TYPE" != "minimal" ] && echo "true" || echo "false"),
        "notifications": true
    }
}
EOF
    
    # Crear enlace simbólico al archivo de configuración principal
    ln -sf "$CONFIG_FILE" config/config.json
    
    # Crear archivo .env
    cat > .env << EOF
# Configuración de entorno para Prudencio
PRUDENCIO_CONFIG_PATH=config/config.json
PRUDENCIO_LOG_LEVEL=INFO
PRUDENCIO_SIM=$([ "$USE_CASE" = "education" ] && echo "true" || echo "false")
TESTING=false

# Configuración específica del caso de uso
USE_CASE=$USE_CASE
INSTALL_TYPE=$INSTALL_TYPE
EOF
    
    print_success "Configuración completada"
}

# Configurar base de datos (si es necesario)
setup_database() {
    if [ "$INSTALL_TYPE" = "minimal" ]; then
        print_info "Omitiendo configuración de base de datos para instalación mínima"
        return
    fi
    
    print_step "Configurando base de datos..."
    
    # Para simplicidad, usar SQLite por defecto
    cd "$PROJECT_ROOT"
    mkdir -p data/db
    
    # Inicializar esquemas si es necesario
    # (Esto se puede expandir para casos específicos)
    
    print_success "Base de datos configurada"
}

# Descargar modelos de IA
download_ai_models() {
    if [ "$INSTALL_TYPE" = "minimal" ]; then
        print_info "Omitiendo descarga de modelos de IA para instalación mínima"
        return
    fi
    
    print_step "Descargando modelos de IA..."
    
    cd "$PROJECT_ROOT"
    mkdir -p models
    
    # Crear archivo de placeholder para modelos
    cat > models/README.md << EOF
# Modelos de IA para Prudencio

Este directorio contiene los modelos de inteligencia artificial utilizados por Prudencio.

## Modelos Incluidos

- object_detection_model.tflite: Detección de objetos (YOLOv5)
- face_recognition_model.pkl: Reconocimiento facial
- emotion_detection_model.h5: Detección de emociones

## Descarga de Modelos

Los modelos se descargan automáticamente en el primer uso, o pueden descargarse manualmente:

\`\`\`bash
python scripts/download_models.py --all
\`\`\`
EOF
    
    print_success "Configuración de modelos completada"
}

# Ejecutar tests
run_tests() {
    print_step "Ejecutando tests de verificación..."
    
    cd "$PROJECT_ROOT"
    source venv/bin/activate
    
    # Tests básicos según el tipo de instalación
    case $INSTALL_TYPE in
        minimal)
            python -m pytest tests/test_basic_framework.py -v
            ;;
        dev)
            python -m pytest tests/ -v --tb=short
            ;;
        full)
            python -m pytest tests/test_framework_verification.py -v
            ;;
    esac
    
    print_success "Tests completados"
}

# Crear scripts de utilidad
create_utility_scripts() {
    print_step "Creando scripts de utilidad..."
    
    cd "$PROJECT_ROOT"
    
    # Script de inicio
    cat > start_prudencio.sh << 'EOF'
#!/bin/bash
cd "$(dirname "$0")"
source venv/bin/activate
python backend/main.py
EOF
    chmod +x start_prudencio.sh
    
    # Script de demo
    cat > run_demo.sh << 'EOF'
#!/bin/bash
cd "$(dirname "$0")"
source venv/bin/activate
python demos/basic_demo.py
EOF
    chmod +x run_demo.sh
    
    # Script de tutorial
    cat > run_tutorial.sh << 'EOF'
#!/bin/bash
cd "$(dirname "$0")"
source venv/bin/activate
python demos/tutorial.py
EOF
    chmod +x run_tutorial.sh
    
    print_success "Scripts de utilidad creados"
}

# Mostrar resumen final
show_final_summary() {
    print_header "INSTALACIÓN COMPLETADA"
    
    echo -e "${GREEN}🎉 Prudencio se ha instalado exitosamente!${NC}"
    echo ""
    echo -e "${BLUE}📊 RESUMEN DE LA INSTALACIÓN:${NC}"
    echo -e "   Tipo: ${CYAN}$INSTALL_TYPE${NC}"
    echo -e "   Caso de uso: ${CYAN}$USE_CASE${NC}"
    echo -e "   Sistema: ${CYAN}$OS${NC}"
    echo -e "   Python: ${CYAN}$PYTHON_CURRENT${NC}"
    echo ""
    echo -e "${BLUE}🚀 PRÓXIMOS PASOS:${NC}"
    echo ""
    echo -e "${YELLOW}1. Iniciar el servidor:${NC}"
    echo -e "   ${CYAN}./start_prudencio.sh${NC}"
    echo ""
    echo -e "${YELLOW}2. Ejecutar demo básico:${NC}"
    echo -e "   ${CYAN}./run_demo.sh${NC}"
    echo ""
    echo -e "${YELLOW}3. Seguir tutorial completo:${NC}"
    echo -e "   ${CYAN}./run_tutorial.sh${NC}"
    echo ""
    echo -e "${YELLOW}4. Acceder a la documentación:${NC}"
    echo -e "   ${CYAN}http://localhost:8000/docs${NC}"
    echo ""
    echo -e "${BLUE}📚 RECURSOS ADICIONALES:${NC}"
    echo -e "   • Documentación: ${CYAN}doc/${NC}"
    echo -e "   • Ejemplos: ${CYAN}demos/${NC}"
    echo -e "   • Configuración: ${CYAN}config/config.json${NC}"
    echo -e "   • Logs: ${CYAN}logs/${NC}"
    echo ""
    echo -e "${GREEN}¡Que disfrutes programando con Prudencio! 🤖✨${NC}"
}

# Función principal
main() {
    print_header "INSTALADOR DE PRUDENCIO ROBOT"
    
    # Parsear argumentos
    parse_arguments "$@"
    
    # Detectar sistema
    detect_os
    
    # Mostrar configuración
    print_info "Configuración de instalación:"
    print_info "  Tipo: $INSTALL_TYPE"
    print_info "  Caso de uso: $USE_CASE"
    print_info "  Sistema: $OS"
    print_info "  Omitir dependencias: $SKIP_DEPENDENCIES"
    print_info "  Modo verbose: $VERBOSE"
    
    echo ""
    read -p "¿Continuar con la instalación? (y/N): " -n 1 -r
    echo ""
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        print_info "Instalación cancelada por el usuario"
        exit 0
    fi
    
    # Ejecutar pasos de instalación
    check_prerequisites
    install_system_dependencies
    create_virtual_environment
    install_python_dependencies
    setup_configuration
    setup_database
    download_ai_models
    create_utility_scripts
    
    # Ejecutar tests si no es instalación mínima
    if [ "$INSTALL_TYPE" != "minimal" ]; then
        run_tests
    fi
    
    # Mostrar resumen
    show_final_summary
}

# Ejecutar función principal con todos los argumentos
main "$@"
