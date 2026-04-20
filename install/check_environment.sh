#!/bin/bash

# Prudencio - Verificador de entorno
# Autor: YoyobubuXD
# Última actualización: 2025-04-25

CYAN='\033[1;36m'
GREEN='\033[1;32m'
YELLOW='\033[1;33m'
RED='\033[1;31m'
RESET='\033[0m'

echo -e "${CYAN}"
echo "╔════════════════════════════════════════════════════════════════════╗"
echo "║         Verificando el entorno del proyecto Prudencio             ║"
echo "╚════════════════════════════════════════════════════════════════════╝"
echo -e "${RESET}"

# 1. Verificar dependencias del sistema
echo -e "${YELLOW}Verificando dependencias del sistema...${RESET}"
MISSING_SYSTEM_DEPENDENCIES=()
for DEP in python3 python3-pip python3-venv git build-essential libopencv-dev cmake ffmpeg arduino; do
    if ! command -v $DEP &> /dev/null; then
        MISSING_SYSTEM_DEPENDENCIES+=($DEP)
    fi
done

if [ ${#MISSING_SYSTEM_DEPENDENCIES[@]} -ne 0 ]; then
    echo -e "${RED}Faltan las siguientes dependencias del sistema:${RESET}"
    for DEP in "${MISSING_SYSTEM_DEPENDENCIES[@]}"; do
        echo -e "  - $DEP"
    done
    echo -e "${YELLOW}Por favor, instala las dependencias faltantes e intenta nuevamente.${RESET}"
    exit 1
else
    echo -e "${GREEN}Todas las dependencias del sistema están instaladas.${RESET}"
fi

# 2. Verificar entorno virtual
if [ ! -d "../venv" ]; then
    echo -e "${RED}El entorno virtual no existe. Por favor, ejecuta 'install/setup.sh' para crearlo.${RESET}"
    exit 1
fi

# 3. Activar entorno virtual
echo -e "${YELLOW}Activando entorno virtual...${RESET}"
source ../venv/bin/activate

# 4. Verificar dependencias de Python
echo -e "${YELLOW}Verificando dependencias de Python...${RESET}"
pip install --upgrade pip > /dev/null
REQUIRED_PYTHON_PACKAGES=("fastapi" "uvicorn" "opencv-python" "torch" "face_recognition" "deepface")
MISSING_PYTHON_DEPENDENCIES=()
for PKG in "${REQUIRED_PYTHON_PACKAGES[@]}"; do
    python -c "import $PKG" 2>/dev/null || MISSING_PYTHON_DEPENDENCIES+=($PKG)
done

if [ ${#MISSING_PYTHON_DEPENDENCIES[@]} -ne 0 ]; then
    echo -e "${RED}Faltan las siguientes dependencias de Python:${RESET}"
    for PKG in "${MISSING_PYTHON_DEPENDENCIES[@]}"; do
        echo -e "  - $PKG"
    done
    echo -e "${YELLOW}Por favor, instala las dependencias faltantes ejecutando:${RESET}"
    echo -e "${CYAN}  pip install -r ../requirements/requirements.txt${RESET}"
    echo -e "${CYAN}  pip install torch torchvision opencv-python face_recognition deepface${RESET}"
    deactivate
    exit 1
else
    echo -e "${GREEN}Todas las dependencias de Python están instaladas.${RESET}"
fi

# 5. Verificar archivos y carpetas clave
echo -e "${YELLOW}Verificando archivos y carpetas clave...${RESET}"
REQUIRED_DIRS=("logs" "data" "static" "config")
for DIR in "${REQUIRED_DIRS[@]}"; do
    if [ ! -d "../$DIR" ]; then
        echo -e "${RED}Falta la carpeta: $DIR${RESET}"
    else
        echo -e "${GREEN}Carpeta $DIR OK.${RESET}"
    fi
done

if [ ! -f "../config/config.json" ]; then
    echo -e "${RED}Falta el archivo de configuración: config/config.json${RESET}"
    echo -e "${YELLOW}Puedes copiarlo desde config/config.example.json${RESET}"
else
    echo -e "${GREEN}Archivo de configuración encontrado.${RESET}"
fi

if [ ! -f "../logs/debug.log" ]; then
    echo -e "${YELLOW}Creando archivo de log: logs/debug.log${RESET}"
    touch ../logs/debug.log
fi

if [ ! -f "../logs/errorctl.txt" ]; then
    echo -e "${YELLOW}Creando archivo de log: logs/errorctl.txt${RESET}"
    touch ../logs/errorctl.txt
fi

# 6. Verificar permisos de escritura en logs
if [ ! -w "../logs/debug.log" ] || [ ! -w "../logs/errorctl.txt" ]; then
    echo -e "${RED}No tienes permisos de escritura en la carpeta logs/. Ajusta los permisos con:${RESET}"
    echo -e "${CYAN}  chmod -R u+w ../logs${RESET}"
    deactivate
    exit 1
else
    echo -e "${GREEN}Permisos de logs verificados.${RESET}"
fi

deactivate
echo -e "${GREEN}¡El entorno del proyecto Prudencio está configurado correctamente!${RESET}"
echo -e "${CYAN}¿Listo para comenzar? Ejecuta:${RESET}"
echo -e "${YELLOW}source venv/bin/activate && python -m backend.main${RESET}"