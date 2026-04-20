#!/bin/bash

# =============================================================================
# PRUDENCIO - Script de Inicio Rápido
# =============================================================================
# Este script facilita el inicio del proyecto Prudencio
# Ejecuta: ./start.sh o bash start.sh
# =============================================================================

# Colores para la salida
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
PURPLE='\033[0;35m'
CYAN='\033[0;36m'
NC='\033[0m' # Sin color

# Banner del proyecto
echo -e "${PURPLE}"
echo "=========================================="
echo "🤖  PRUDENCIO - Robot Control System"
echo "=========================================="
echo -e "${NC}"

# Función para mostrar mensajes con colores
print_status() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

print_success() {
    echo -e "${GREEN}[✓]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[⚠]${NC} $1"
}

print_error() {
    echo -e "${RED}[✗]${NC} $1"
}

# Verificar que estamos en el directorio correcto
if [ ! -f "backend/launch_gui.py" ]; then
    print_error "No se encontró backend/launch_gui.py"
    print_error "Asegúrate de ejecutar este script desde el directorio raíz de Prudencio"
    exit 1
fi

print_success "Directorio de proyecto verificado"

# Verificar Python
if ! command -v python3 &> /dev/null; then
    print_error "Python3 no está instalado o no está en el PATH"
    exit 1
fi

PYTHON_VERSION=$(python3 --version 2>&1)
print_success "Python encontrado: $PYTHON_VERSION"

# Verificar si existe un entorno virtual
if [ -d "venv" ]; then
    print_status "Entorno virtual encontrado, activándolo..."
    source venv/bin/activate
    print_success "Entorno virtual activado"
elif [ -d ".venv" ]; then
    print_status "Entorno virtual encontrado en .venv, activándolo..."
    source .venv/bin/activate
    print_success "Entorno virtual activado"
else
    print_warning "No se encontró entorno virtual"
    print_warning "Se recomienda crear uno con: python3 -m venv venv"
    print_warning "Continuando con Python del sistema..."
fi

# Crear directorios necesarios si no existen
print_status "Verificando estructura de directorios..."
mkdir -p logs
mkdir -p config
mkdir -p data
mkdir -p temp
print_success "Directorios verificados"

# Verificar archivo de configuración
if [ ! -f "config/config.json" ]; then
    print_warning "Archivo config/config.json no encontrado"
    print_status "Creando configuración básica..."
    cat > config/config.json << EOF
{
    "websocket": {
        "port": 8000,
        "host": "localhost"
    },
    "robot": {
        "simulation_mode": false,
        "serial_port": "/dev/ttyUSB0",
        "baud_rate": 115200
    },
    "ai": {
        "model_path": "models/",
        "confidence_threshold": 0.5
    }
}
EOF
    print_success "Configuración básica creada"
fi

# Función para verificar dependencias
check_dependencies() {
    print_status "Verificando dependencias básicas..."
    
    local missing_deps=()
    local missing_python_deps=()
    
    # Verificar tkinter
    if ! python3 -c "import tkinter" 2>/dev/null; then
        missing_deps+=("python3-tk")
    fi
    
    # Verificar dependencias de Python
    local python_modules=("requests" "numpy" "opencv-python" "pillow" "matplotlib" "psutil")
    for module in "${python_modules[@]}"; do
        local import_name=$module
        case $module in
            "opencv-python") import_name="cv2" ;;
            "pillow") import_name="PIL" ;;
        esac
        
        if ! python3 -c "import $import_name" 2>/dev/null; then
            missing_python_deps+=("$module")
        fi
    done
    
    # Instalar dependencias del sistema si faltan
    if [ ${#missing_deps[@]} -gt 0 ]; then
        print_warning "Dependencias del sistema faltantes: ${missing_deps[*]}"
        print_status "Intentando instalar dependencias del sistema..."
        
        if command -v apt-get &> /dev/null; then
            sudo apt-get update && sudo apt-get install -y "${missing_deps[@]}"
        elif command -v yum &> /dev/null; then
            sudo yum install -y tkinter
        elif command -v pacman &> /dev/null; then
            sudo pacman -S tk
        fi
    fi
    
    # Instalar dependencias de Python si faltan
    if [ ${#missing_python_deps[@]} -gt 0 ]; then
        print_warning "Dependencias de Python faltantes: ${missing_python_deps[*]}"
        print_status "Intentando instalar dependencias de Python..."
        
        # Intentar con requirements.txt primero
        if [ -f "requirements.txt" ]; then
            pip3 install -r requirements.txt
        fi
        
        # Instalar dependencias específicas
        for dep in "${missing_python_deps[@]}"; do
            print_status "Instalando $dep..."
            pip3 install "$dep"
        done
    fi
    
    # Verificación final
    local verification_failed=false
    print_status "Verificación final de dependencias..."
    
    for module in "${python_modules[@]}"; do
        local import_name=$module
        case $module in
            "opencv-python") import_name="cv2" ;;
            "pillow") import_name="PIL" ;;
        esac
        
        if ! python3 -c "import $import_name" 2>/dev/null; then
            print_warning "⚠️ $module no se pudo verificar (funcionalidad limitada)"
        else
            print_success "✅ $module disponible"
        fi
    done
    
    print_success "Verificación de dependencias completada"
}

# Verificar dependencias
check_dependencies

# Función para limpiar procesos anteriores
cleanup_previous() {
    print_status "Verificando procesos anteriores..."
    
    # Buscar procesos de Prudencio
    PRUDENCIO_PIDS=$(pgrep -f "backend" | grep -v $$ || true)
    
    if [ ! -z "$PRUDENCIO_PIDS" ]; then
        print_warning "Procesos anteriores de Prudencio encontrados"
        print_status "Finalizando procesos anteriores..."
        echo $PRUDENCIO_PIDS | xargs kill -TERM 2>/dev/null || true
        sleep 2
        echo $PRUDENCIO_PIDS | xargs kill -KILL 2>/dev/null || true
        print_success "Procesos anteriores finalizados"
    fi
}

# Limpiar procesos anteriores
cleanup_previous

# Función para mostrar ayuda
show_help() {
    echo -e "${CYAN}"
    echo "Uso del script:"
    echo "  ./start.sh          - Inicia la GUI principal"
    echo "  ./start.sh --help   - Muestra esta ayuda"
    echo "  ./start.sh --check  - Solo verifica dependencias"
    echo ""
    echo "Una vez iniciada la GUI podrás:"
    echo "  • Seleccionar modo Hardware Real o Simulación"
    echo "  • Acceder al control principal del robot"
    echo "  • Monitorear logs en tiempo real"
    echo "  • Verificar el estado del sistema"
    echo -e "${NC}"
}

# Procesar argumentos
case "${1:-}" in
    --help|-h)
        show_help
        exit 0
        ;;
    --check)
        print_success "Verificación completada"
        exit 0
        ;;
esac

# Mensaje previo al inicio
echo -e "${CYAN}"
echo "🚀 Iniciando Prudencio v2.0..."
echo ""
echo "🆕 NUEVAS CARACTERÍSTICAS:"
echo "  📷 Detección automática de cámara del dispositivo en simulación"
echo "  📑 Interfaz organizada por páginas (Control, Configuración, Diagnósticos)"
echo "  🎮 Botones dedicados para modo Autónomo y Demostración"
echo "  ⚙️ Configuración avanzada de IA y robot"
echo "  📊 Diagnósticos detallados y estadísticas en tiempo real"
echo "  🔧 Controles mejorados de cámara (cambio, configuración, captura)"
echo ""
echo "La GUI se abrirá en unos segundos."
echo "Desde allí podrás:"
echo "  • Elegir modo Hardware Real o Simulación"
echo "  • Usar cámara del dispositivo en modo simulación"
echo "  • Navegar entre páginas de funcionalidades"
echo "  • Configurar parámetros avanzados"
echo "  • Monitorear rendimiento y diagnósticos"
echo ""
echo "Para cerrar el programa, usa el botón 'Finalizar Proyecto'"
echo "o presiona Ctrl+C en esta terminal."
echo -e "${NC}"

# Función para manejar la interrupción
cleanup() {
    print_status "Cerrando Prudencio..."
    cleanup_previous
    print_success "¡Hasta luego!"
    exit 0
}

# Configurar trap para Ctrl+C
trap cleanup SIGINT SIGTERM

# Iniciar la GUI principal
print_status "Lanzando GUI de Prudencio..."
print_success "¡GUI iniciada! Usa la interfaz para controlar el robot."

# Cambiar al directorio backend y ejecutar la GUI
cd backend

# Ejecutar la GUI con manejo de errores
if python3 launch_gui.py; then
    print_success "Prudencio finalizado correctamente"
else
    print_error "Error al ejecutar Prudencio"
    print_status "Revisa los logs en la carpeta logs/ para más información"
    exit 1
fi
