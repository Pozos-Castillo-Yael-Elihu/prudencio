#!/bin/bash

# Prudencio - Script de flasheo automático de Arduino
# Autor: YoyobubuXD
# Última actualización: 2025-04-25

CYAN='\033[1;36m'
GREEN='\033[1;32m'
YELLOW='\033[1;33m'
RED='\033[1;31m'
RESET='\033[0m'

echo -e "${CYAN}"
echo "╔════════════════════════════════════════════════════════════════════╗"
echo "║        Cargando el código en el Arduino (Prudencio)               ║"
echo "╚════════════════════════════════════════════════════════════════════╝"
echo -e "${RESET}"

# Ruta del código de Arduino
ARDUINO_DIR="../arduino"
MAIN_FILE="$ARDUINO_DIR/main.ino"

# Verificar si el archivo principal existe
if [ ! -f "$MAIN_FILE" ]; then
    echo -e "${RED}Error: El archivo principal ($MAIN_FILE) no existe.${RESET}"
    exit 1
fi

# Verificar si arduino-cli está instalado
if ! command -v arduino-cli &> /dev/null; then
    echo -e "${YELLOW}arduino-cli no está instalado. Instalándolo...${RESET}"
    curl -fsSL https://raw.githubusercontent.com/arduino/arduino-cli/master/install.sh | sh
    export PATH="$PATH:$HOME/.arduino15/bin"
fi

# Configurar arduino-cli
echo -e "${YELLOW}Actualizando índices y asegurando soporte para placas AVR...${RESET}"
arduino-cli core update-index
arduino-cli core install arduino:avr

# Detectar puerto del Arduino
echo -e "${YELLOW}Detectando el puerto del Arduino...${RESET}"
PORT=$(arduino-cli board list | grep -i "arduino" | awk '{print $1}' | head -n 1)
if [ -z "$PORT" ]; then
    echo -e "${RED}Error: No se detectó un Arduino conectado. Conéctalo y vuelve a intentar.${RESET}"
    exit 1
fi
echo -e "${GREEN}Arduino detectado en el puerto: $PORT${RESET}"

# Compilar el código
echo -e "${YELLOW}Compilando el código...${RESET}"
arduino-cli compile --fqbn arduino:avr:uno "$MAIN_FILE"
if [ $? -ne 0 ]; then
    echo -e "${RED}Error al compilar el código. Revisa los mensajes anteriores.${RESET}"
    exit 1
fi

# Cargar el código al Arduino
echo -e "${YELLOW}Cargando el código al Arduino...${RESET}"
arduino-cli upload -p "$PORT" --fqbn arduino:avr:uno "$MAIN_FILE"
if [ $? -ne 0 ]; then
    echo -e "${RED}Error al cargar el código. Verifica la conexión y vuelve a intentar.${RESET}"
    exit 1
fi

echo -e "${GREEN}¡Código cargado exitosamente en el Arduino!${RESET}"
echo -e "${CYAN}Puedes desconectar el Arduino y comenzar a usar Prudencio.${RESET}"