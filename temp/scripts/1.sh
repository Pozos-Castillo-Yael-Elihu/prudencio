#!/bin/bash
#
# Project: Prudencio
# Description: Script to create the base project structure and files
# Author: Original script modified with improvements
# Date: Updated on April 25, 2025

# Exit on any error
set -e

# Function to check directory permissions and create directory if it doesn't exist
check_and_create_dir() {
    if [ ! -d "$1" ]; then
        echo "Creating directory: $1"
        mkdir -p "$1" || { echo "Error: Could not create directory $1. Check permissions."; exit 1; }
    else
        # Check if directory is writable
        if [ ! -w "$1" ]; then
            echo "Error: No write permission for directory $1"
            exit 1
        fi
    fi
}

# Function to safely create a file
create_file() {
    # Check if parent directory exists and is writable
    local dir=$(dirname "$1")
    check_and_create_dir "$dir"
    
    # Create the file if it doesn't exist
    if [ ! -f "$1" ]; then
        echo "Creating file: $1"
        touch "$1" || { echo "Error: Could not create file $1. Check permissions."; exit 1; }
    else
        echo "File already exists: $1 (skipping)"
    fi
}

# Function to create a file with content
create_file_with_content() {
    create_file "$1"
    echo "Adding content to: $1"
    echo "$2" > "$1" || { echo "Error: Could not write to file $1"; exit 1; }
}

echo "Starting project setup script..."

# Create backend directory and files
check_and_create_dir "backend"
create_file "backend/main.py"
create_file "backend/errorctl.txt"
create_file "backend/config.py"
create_file "backend/ws_handler.py"
create_file "backend/mqtt_handler.py"
create_file "backend/robot_controller.py"
create_file "backend/video_stream.py"
create_file "backend/tts_handler.py"
check_and_create_dir "backend/utils"
create_file "backend/utils/logger.py"
create_file "backend/utils/config_loader.py"
create_file "backend/utils/error_handler.py"
# Create frontend directory and files
check_and_create_dir "frontend"
create_file "frontend/index.html"
create_file "frontend/style.css"
create_file "frontend/app.js"
create_file "frontend/dashboard.html"
create_file "frontend/dashboard.css"
create_file "frontend/dashboard.js"
# Create src and its subdirectories
check_and_create_dir "src/control"
create_file "src/control/motor_control.py"
create_file "src/control/servo_control.py"
create_file "src/control/pid_controller.py"
create_file "src/control/xbox_control.py"

check_and_create_dir "src/navegacion"
create_file "src/navegacion/line_following.py"
create_file "src/navegacion/obstacle_avoidance.py"
create_file "src/navegacion/path_planning.py"

check_and_create_dir "src/vision"
create_file "src/vision/object_detection.py"
create_file "src/vision/face_recognition.py"
create_file "src/vision/camera_handler.py"

check_and_create_dir "src/ia"
create_file "src/ia/voice_recognition.py"
create_file "src/ia/text_to_speech.py"
create_file "src/ia/object_detection.py"
create_file "src/ia/face_recognition.py"
create_file "src/ia/emotion_detection.py"
create_file "src/ia/ai_models.py"

check_and_create_dir "src/t2s"
create_file "src/t2s/voice_sync.py"
create_file "src/t2s/tts_handler.py"

check_and_create_dir "src/interfaz"
create_file "src/interfaz/websocket_handler.py"
create_file "src/interfaz/mqtt_handler.py"
create_file "src/interfaz/api_routes.py"

check_and_create_dir "src/comunicacion"
create_file "src/comunicacion/usb_serial.py"
create_file "src/comunicacion/mqtt_client.py"
create_file "src/comunicacion/esp32_handler.py"
# Create tests directory and files
check_and_create_dir "tests"
create_file "tests/test_vision.py"
create_file "tests/test_pid.py"
create_file "tests/test_navigation.py"
create_file "tests/test_backend.py"
create_file "tests/test_config_loader.py"

# Create documentation directory and files
check_and_create_dir "doc"
create_file "doc/architecture.md"
create_file "doc/setup_guide.md"
create_file "doc/usage_guide.md"

# Create config directory and files
check_and_create_dir "config"
create_file "config/config.json"

# Create logs directory and files
check_and_create_dir "logs"
create_file "logs/debug.log"
create_file "logs/errorctl.txt"

# Create install directory and files
check_and_create_dir "install"
create_file "install/setup.sh"
create_file "install/install_dependencies.sh"
create_file "install/flash_arduino.sh"

# Create scripts directory and files
check_and_create_dir "scripts"
create_file "scripts/generate_data.py"
create_file "scripts/calibrate_sensors.py"
create_file "scripts/calibrate_pid.py"
# Add basic structure to some files
create_file_with_content "backend/main.py" "# Backend principal para Prudencio"
create_file_with_content "backend/errorctl.txt" "# Archivo para registro de errores de ejecución del backend"
create_file_with_content "backend/config.py" "# Archivo de configuración para parámetros globales"
create_file_with_content "frontend/index.html" "<!-- Página principal del frontend de Prudencio -->"
create_file_with_content "frontend/style.css" "/* Estilos principales */"
create_file_with_content "frontend/app.js" "// JS principal"
create_file_with_content "config/config.json" "{}"
create_file_with_content "logs/errorctl.txt" "# Archivo de registro de errores"
create_file_with_content "logs/debug.log" "# Archivo de registro de depuración"

echo "Project structure creation completed successfully!"
