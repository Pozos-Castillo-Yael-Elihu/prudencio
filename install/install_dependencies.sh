#!/bin/bash

# Prudencio - Instalador de dependencias del sistema y Python
# Autor: YoyobubuXD
# Última actualización: 2025-04-25

CYAN='\033[1;36m'
GREEN='\033[1;32m'
YELLOW='\033[1;33m'
RED='\033[1;31m'
RESET='\033[0m'

echo -e "${CYAN}"
echo "╔════════════════════════════════════════════════════════════════════╗"
echo "║      Instalador de dependencias del sistema y Python (Prudencio)  ║"
echo "╚════════════════════════════════════════════════════════════════════╝"
echo -e "${RESET}"

# Detectar sistema operativo
OS=""
if [ -f /etc/os-release ]; then
    . /etc/os-release
    OS=$ID
else
    OS=$(uname -s)
fi

echo -e "${YELLOW}Detectando sistema operativo...${RESET}"
echo -e "${CYAN}Sistema detectado: $OS${RESET}"

# Instalar dependencias del sistema según la distro
if [[ "$OS" == "ubuntu" || "$OS" == "debian" ]]; then
    echo -e "${YELLOW}Actualizando paquetes...${RESET}"
    sudo apt update && sudo apt upgrade -y

    echo -e "${YELLOW}Instalando dependencias esenciales...${RESET}"
    sudo apt install -y python3 python3-pip python3-venv git build-essential \
        libopencv-dev cmake ffmpeg arduino \
        libssl-dev libffi-dev libjpeg-dev zlib1g-dev libatlas-base-dev \
        portaudio19-dev libasound2-dev espeak usbutils

    # Arduino CLI
    if ! command -v arduino-cli &> /dev/null; then
        echo -e "${YELLOW}Instalando Arduino CLI...${RESET}"
        curl -fsSL https://raw.githubusercontent.com/arduino/arduino-cli/master/install.sh | BINDIR=/usr/local/bin sh
    fi

elif [[ "$OS" == "arch" ]]; then
    echo -e "${YELLOW}Actualizando paquetes...${RESET}"
    sudo pacman -Sy

    echo -e "${YELLOW}Instalando dependencias esenciales...${RESET}"
    sudo pacman -S --noconfirm python python-pip base-devel git opencv cmake ffmpeg arduino-cli \
        libffi libjpeg-turbo zlib portaudio alsa-lib espeak usbutils

elif [[ "$OS" == "fedora" || "$OS" == "rhel" || "$OS" == "centos" ]]; then
    echo -e "${YELLOW}Actualizando paquetes...${RESET}"
    sudo dnf update -y

    echo -e "${YELLOW}Instalando dependencias esenciales...${RESET}"
    sudo dnf install -y python3 python3-pip python3-virtualenv git gcc gcc-c++ \
        opencv cmake ffmpeg arduino-cli \
        libffi-devel libjpeg-turbo-devel zlib-devel portaudio-devel alsa-lib-devel espeak usbutils

else
    echo -e "${RED}Sistema operativo no soportado. Instala manualmente las dependencias requeridas.${RESET}"
    echo -e "${YELLOW}Consulta doc/setup_guide.md para la lista completa de dependencias.${RESET}"
    exit 1
fi

echo -e "${GREEN}Dependencias del sistema instaladas correctamente.${RESET}"

# Crear entorno virtual si no existe
if [ ! -d "../venv" ]; then
    echo -e "${YELLOW}Creando entorno virtual Python...${RESET}"
    python3 -m venv ../venv
else
    echo -e "${CYAN}El entorno virtual ya existe. Usando el existente.${RESET}"
fi

# Activar entorno virtual
echo -e "${YELLOW}Activando entorno virtual...${RESET}"
source ../venv/bin/activate

# Actualizar pip
echo -e "${YELLOW}Actualizando pip...${RESET}"
pip install --upgrade pip

# Instalar dependencias principales de Python
echo -e "${YELLOW}Instalando dependencias principales de Python...${RESET}"
pip install -r ../requirements/requirements.txt

# Instalar dependencias de desarrollo si existen
if [ -f ../requirements/dev.txt ]; then
    echo -e "${YELLOW}Instalando dependencias de desarrollo...${RESET}"
    pip install -r ../requirements/dev.txt
fi

# Instalar modelos de IA recomendados
echo -e "${YELLOW}Instalando modelos de IA recomendados (torch, opencv, face_recognition, deepface)...${RESET}"
pip install torch torchvision opencv-python face_recognition deepface

echo -e "${GREEN}¡Instalación de dependencias completada con éxito!${RESET}"
echo -e "${CYAN}¿Listo para continuar? Ejecuta:${RESET}"
echo -e "${YELLOW}source venv/bin/activate && python -m backend.main${RESET}"
deactivate