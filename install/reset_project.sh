#!/bin/bash

# Prudencio - Script de reseteo seguro del proyecto
# Autor: YoyobubuXD
# Última actualización: 2025-04-25

CYAN='\033[1;36m'
GREEN='\033[1;32m'
YELLOW='\033[1;33m'
RED='\033[1;31m'
RESET='\033[0m'

echo -e "${CYAN}"
echo "╔════════════════════════════════════════════════════════════════════╗"
echo "║            Reiniciando el proyecto Prudencio                      ║"
echo "╚════════════════════════════════════════════════════════════════════╝"
echo -e "${RESET}"

read -p "$(echo -e ${YELLOW}¿Estás seguro de que deseas reiniciar el proyecto? Se borrarán logs, datos y modelos generados. [s/N]:${RESET} )" confirm
if [[ ! "$confirm" =~ ^[sS]$ ]]; then
    echo -e "${RED}Operación cancelada por el usuario.${RESET}"
    exit 1
fi

echo -e "${YELLOW}Eliminando carpetas generadas...${RESET}"
rm -rf ../logs/*
rm -rf ../data/*
rm -rf ../models/*

echo -e "${YELLOW}Restaurando configuraciones predeterminadas...${RESET}"
if [ -f ../config/config.example.json ]; then
    cp ../config/config.example.json ../config/config.json
    echo -e "${GREEN}Archivo de configuración restaurado desde config.example.json.${RESET}"
else
    echo '{"serial_port": "/dev/ttyUSB0", "baudrate": 9600}' > ../config/config.json
    echo -e "${YELLOW}Archivo de configuración básico creado.${RESET}"
fi

echo -e "${YELLOW}Creando archivos de log vacíos...${RESET}"
touch ../logs/errorctl.txt
touch ../logs/debug.log

echo -e "${GREEN}¡Proyecto Prudencio reiniciado exitosamente!${RESET}"
echo -e "${CYAN}Puedes volver a ejecutar los scripts de instalación o iniciar el backend.${RESET}"