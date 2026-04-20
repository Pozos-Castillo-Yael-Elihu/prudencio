#!/bin/bash

# Prudencio - Script de creación de estructura de proyecto
# Autor: YoyobubuXD
# Última actualización: 2025-04-25

CYAN='\033[1;36m'
GREEN='\033[1;32m'
YELLOW='\033[1;33m'
RESET='\033[0m'

echo -e "${CYAN}"
echo "╔════════════════════════════════════════════════════════════════════╗"
echo "║        Creando la estructura del proyecto Prudencio               ║"
echo "╚════════════════════════════════════════════════════════════════════╝"
echo -e "${RESET}"

# Crear carpetas principales
DIRS=(
    "../arduino"
    "../backend"
    "../backend/utils"
    "../config"
    "../data"
    "../doc"
    "../frontend"
    "../install"
    "../logs"
    "../models"
    "../requirements"
    "../scripts"
    "../src/control"
    "../src/navegacion"
    "../src/vision"
    "../src/ia"
    "../src/t2s"
    "../src/interfaz"
    "../src/comunicacion"
    "../tests"
)
for d in "${DIRS[@]}"; do
    if [ ! -d "$d" ]; then
        mkdir -p "$d"
        echo -e "${GREEN}Directorio creado: $d${RESET}"
    else
        echo -e "${YELLOW}Directorio ya existe: $d${RESET}"
    fi
done

# Crear archivos base
FILES=(
    "../arduino/main.ino"
    "../arduino/config.h"
    "../arduino/motor_control.ino"
    "../arduino/sensor_readings.ino"
    "../arduino/servo_control.ino"
    "../arduino/utils.ino"
    "../backend/main.py"
    "../backend/errorctl.txt"
    "../backend/config.py"
    "../backend/mqtt_handler.py"
    "../backend/robot_controller.py"
    "../backend/ws_handler.py"
    "../backend/utils/logger.py"
    "../backend/utils/config_loader.py"
    "../backend/utils/error_handler.py"
    "../config/config.json"
    "../doc/README.md"
    "../doc/architecture.md"
    "../doc/setup_guide.md"
    "../doc/usage_guide.md"
    "../frontend/index.html"
    "../frontend/style.css"
    "../frontend/app.js"
    "../frontend/dashboard.html"
    "../frontend/dashboard.css"
    "../frontend/dashboard.js"
    "../logs/errorctl.txt"
    "../logs/debug.log"
    "../requirements/requirements.txt"
    "../requirements/dev.txt"
    "../scripts/generate_data.py"
    "../scripts/calibrate_sensors.py"
    "../scripts/calibrate_pid.py"
    "../tests/test_vision.py"
    "../tests/test_pid.py"
    "../tests/test_navigation.py"
    "../tests/test_backend.py"
    "../tests/test_config_loader.py"
)
for f in "${FILES[@]}"; do
    if [ ! -f "$f" ]; then
        touch "$f"
        echo -e "${GREEN}Archivo creado: $f${RESET}"
    else
        echo -e "${YELLOW}Archivo ya existe: $f${RESET}"
    fi
done

echo -e "${CYAN}¡Estructura del proyecto creada exitosamente!${RESET}"
echo -e "${YELLOW}Ahora puedes comenzar a trabajar en Prudencio. Consulta doc/README.md para los siguientes pasos.${RESET}"