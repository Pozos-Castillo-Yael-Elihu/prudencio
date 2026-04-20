#!/bin/bash
#
# Prudencio Robot - Main Setup Script
#
# Este script coordina el proceso de instalación y configuración de Prudencio.
# Ejecuta los scripts auxiliares en orden y proporciona feedback amigable y profesional.

# Colores para salida
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
CYAN='\033[1;36m'
BOLD='\033[1m'
NC='\033[0m' # No Color

# Directorios
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
LOG_FILE="$PROJECT_ROOT/logs/install.log"
mkdir -p "$(dirname "$LOG_FILE")"
touch "$LOG_FILE"

# Función para loguear mensajes
log() {
    local message="$1"
    local level="${2:-INFO}"
    local timestamp=$(date +"%Y-%m-%d %H:%M:%S")
    echo "[$timestamp] [$level] $message" >> "$LOG_FILE"
    if [[ "$level" == "ERROR" ]]; then
        echo -e "${RED}[ERROR] $message${NC}" >&2
    elif [[ "$level" == "WARNING" ]]; then
        echo -e "${YELLOW}[WARNING] $message${NC}"
    elif [[ "$level" == "SUCCESS" ]]; then
        echo -e "${GREEN}[SUCCESS] $message${NC}"
    else
        echo -e "[${BLUE}INFO${NC}] $message"
    fi
}

# Función para mostrar encabezados bonitos
show_header() {
    echo -e "\n${BOLD}${CYAN}$1${NC}\n"
}

# Confirmación interactiva
confirm() {
    local message="${1:-¿Continuar?}"
    read -p "$(echo -e "${YELLOW}$message [y/N]:${NC} ")" answer
    [[ "$answer" == "y" || "$answer" == "Y" ]]
}

# Advertir si se ejecuta como root
if [[ $EUID -eq 0 ]]; then
    log "Este script se está ejecutando como root. No es recomendable." "WARNING"
    if ! confirm "¿Continuar como root?"; then
        log "Setup abortado por el usuario (root no recomendado)" "WARNING"
        exit 1
    fi
fi

# Mensaje de bienvenida
show_header "Bienvenido al Instalador de Prudencio Robot"
echo -e "${CYAN}Este script te guiará en la instalación y configuración inicial de Prudencio.${NC}\n"
echo -e "Pasos a realizar:"
echo -e "  1. Instalar dependencias del sistema y Python"
echo -e "  2. Configurar el puerto serie para el robot"
echo -e "  3. Flashear el firmware de Arduino"
echo -e "  4. Probar componentes del sistema"
echo -e "  5. Crear archivo de configuración de ejemplo\n"
echo -e "Log de instalación: $LOG_FILE\n"

if ! confirm "¿Deseas continuar con la instalación?"; then
    log "Setup abortado por el usuario" "WARNING"
    exit 1
fi

# Asegurar permisos de ejecución en scripts auxiliares
chmod +x "$SCRIPT_DIR"/*.sh "$SCRIPT_DIR"/*.py 2>/dev/null

# Paso 1: Instalar dependencias
show_header "Paso 1: Instalando dependencias"
log "Iniciando instalación de dependencias"
if "$SCRIPT_DIR/install_dependencies.sh"; then
    log "Dependencias instaladas correctamente" "SUCCESS"
else
    log "Error al instalar dependencias. Revisa $LOG_FILE para detalles." "ERROR"
    if ! confirm "¿Continuar con la instalación a pesar del error?"; then
        log "Setup abortado por error en dependencias" "WARNING"
        exit 1
    fi
fi

# Paso 2: Configurar puerto serie
show_header "Paso 2: Configurando puerto serie"
log "Configurando puerto serie"
if [ -f "$SCRIPT_DIR/configure_serial.sh" ]; then
    if "$SCRIPT_DIR/configure_serial.sh"; then
        log "Puerto serie configurado correctamente" "SUCCESS"
    else
        log "Error al configurar el puerto serie. Revisa $LOG_FILE para detalles." "ERROR"
        if ! confirm "¿Continuar con la instalación a pesar del error?"; then
            log "Setup abortado por error en configuración de puerto serie" "WARNING"
            exit 1
        fi
    fi
else
    log "Script configure_serial.sh no encontrado, saltando este paso." "WARNING"
fi

# Paso 3: Flashear firmware de Arduino
show_header "Paso 3: Flasheando firmware de Arduino"
log "Iniciando flasheo de Arduino"
if [ -f "$SCRIPT_DIR/flash_arduino.sh" ]; then
    if "$SCRIPT_DIR/flash_arduino.sh"; then
        log "Firmware de Arduino flasheado correctamente" "SUCCESS"
    else
        log "Error al flashear Arduino. Revisa $LOG_FILE para detalles." "ERROR"
        if ! confirm "¿Continuar con la instalación a pesar del error?"; then
            log "Setup abortado por error en flasheo de Arduino" "WARNING"
            exit 1
        fi
    fi
else
    log "Script flash_arduino.sh no encontrado, saltando este paso." "WARNING"
fi

# Activar entorno virtual para scripts Python
VENV_ACTIVATE="$PROJECT_ROOT/venv/bin/activate"
if [ -f "$VENV_ACTIVATE" ]; then
    source "$VENV_ACTIVATE"
    log "Entorno virtual activado"
else
    log "Entorno virtual no encontrado en $VENV_ACTIVATE" "WARNING"
    if ! confirm "¿Continuar sin entorno virtual?"; then
        log "Setup abortado por falta de entorno virtual" "WARNING"
        exit 1
    fi
fi

# Paso 4: Probar componentes del sistema
show_header "Paso 4: Probando componentes del sistema"
log "Iniciando pruebas de componentes"
if [ -f "$SCRIPT_DIR/test_components.py" ]; then
    if python "$SCRIPT_DIR/test_components.py"; then
        log "Pruebas de componentes completadas exitosamente" "SUCCESS"
    else
        log "Fallo en pruebas de componentes. Revisa $LOG_FILE para detalles." "ERROR"
        if ! confirm "¿Continuar con la instalación a pesar del error?"; then
            log "Setup abortado por error en pruebas de componentes" "WARNING"
            exit 1
        fi
    fi
else
    log "Script test_components.py no encontrado, saltando este paso." "WARNING"
fi

# Paso 5: Crear archivo de configuración de ejemplo
show_header "Paso 5: Creando archivo de configuración de ejemplo"
log "Creando archivo de configuración de ejemplo"
if [ -f "$SCRIPT_DIR/create_config.py" ]; then
    if python "$SCRIPT_DIR/create_config.py"; then
        log "Archivo de configuración de ejemplo creado correctamente" "SUCCESS"
    else
        log "Error al crear archivo de configuración de ejemplo. Revisa $LOG_FILE para detalles." "ERROR"
        if ! confirm "¿Continuar con la instalación a pesar del error?"; then
            log "Setup abortado por error en creación de configuración" "WARNING"
            exit 1
        fi
    fi
else
    log "Script create_config.py no encontrado, saltando este paso." "WARNING"
fi

# Crear carpetas necesarias si no existen
for d in "$PROJECT_ROOT/logs" "$PROJECT_ROOT/data" "$PROJECT_ROOT/models"; do
    [ -d "$d" ] || mkdir -p "$d"
done

# Crear archivos de configuración y logs si no existen
if [ ! -f "$PROJECT_ROOT/config/config.json" ]; then
    echo '{"serial_port": "/dev/ttyUSB0", "baudrate": 9600}' > "$PROJECT_ROOT/config/config.json"
    log "Archivo de configuración predeterminado creado" "SUCCESS"
fi
[ -f "$PROJECT_ROOT/logs/errorctl.txt" ] || touch "$PROJECT_ROOT/logs/errorctl.txt"
[ -f "$PROJECT_ROOT/logs/debug.log" ] || touch "$PROJECT_ROOT/logs/debug.log"

# Mensaje final
show_header "¡Instalación y configuración inicial completadas!"
echo -e "${GREEN}¡Prudencio está listo para usarse!${NC}\n"
echo -e "Puedes iniciar el backend con:"
echo -e "  ${BOLD}cd $PROJECT_ROOT && source venv/bin/activate && python -m backend.main${NC}\n"
echo -e "Para instrucciones detalladas, consulta la documentación:"
echo -e "  ${BOLD}$PROJECT_ROOT/doc/usage_guide.md${NC}\n"

log "Setup completado exitosamente" "SUCCESS"
exit 0