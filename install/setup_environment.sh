#!/bin/bash

# Prudencio - Script de configuración de entorno de desarrollo
# Autor: YoyobubuXD
# Última actualización: 2025-04-25

CYAN='\033[1;36m'
GREEN='\033[1;32m'
YELLOW='\033[1;33m'
RED='\033[1;31m'
RESET='\033[0m'

echo -e "${CYAN}"
echo "╔════════════════════════════════════════════════════════════════════╗"
echo "║         Configurando el entorno de desarrollo de Prudencio        ║"
echo "╚════════════════════════════════════════════════════════════════════╝"
echo -e "${RESET}"

# Crear entorno virtual de Python si no existe
if [ ! -d "../venv" ]; then
    echo -e "${YELLOW}Creando entorno virtual...${RESET}"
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

# Instalar dependencias de desarrollo
echo -e "${YELLOW}Instalando dependencias de desarrollo...${RESET}"
pip install -r ../requirements/dev.txt

echo -e "${GREEN}¡Entorno de desarrollo configurado correctamente!${RESET}"
echo -e "${CYAN}Puedes comenzar a trabajar en Prudencio. Usa:${RESET}"
echo -e "${YELLOW}source venv/bin/activate${RESET}"