#!/bin/bash
#
# Project: Prudencio
# Description: Simple script to create basic project structure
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

echo "Starting basic project setup script..."

# Create backend files
check_and_create_dir "backend"
create_file "backend/main.py"
create_file "backend/errorctl.txt"
create_file "backend/config.py"

# Create frontend files
check_and_create_dir "frontend"
create_file "frontend/index.html"
create_file "frontend/style.css"
create_file "frontend/app.js"

# Create control files
check_and_create_dir "control"
create_file "control/app_control.py"

# Create docs files
check_and_create_dir "docs"
create_file "docs/README.md"
# Add basic structure to some files
create_file_with_content "backend/main.py" "# Backend principal para Prudencio"
create_file_with_content "backend/errorctl.txt" "# Archivo para registro de errores de ejecución del backend"
create_file_with_content "backend/config.py" "# Archivo de configuración para parámetros globales"
create_file_with_content "frontend/index.html
