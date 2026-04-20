#!/bin/bash

# Prudencio - Script de configuración de puerto serie
# Autor: YoyobubuXD
# Última actualización: 2025-08-08

CYAN='\033[1;36m'
GREEN='\033[1;32m'
YELLOW='\033[1;33m'
RED='\033[1;31m'
RESET='\033[0m'

echo -e "${CYAN}"
echo "╔════════════════════════════════════════════════════════════════════╗"
echo "║              Configuración de Puerto Serie para Arduino            ║"
echo "╚════════════════════════════════════════════════════════════════════╝"
echo -e "${RESET}"

# Función para detectar puertos serie disponibles
detect_serial_ports() {
    echo -e "${YELLOW}Detectando puertos serie disponibles...${RESET}"
    
    # Buscar dispositivos USB serie
    PORTS=($(ls /dev/ttyUSB* 2>/dev/null || true))
    PORTS+=($(ls /dev/ttyACM* 2>/dev/null || true))
    PORTS+=($(ls /dev/cu.usbserial* 2>/dev/null || true))
    PORTS+=($(ls /dev/cu.usbmodem* 2>/dev/null || true))
    
    if [ ${#PORTS[@]} -eq 0 ]; then
        echo -e "${RED}No se encontraron puertos serie USB.${RESET}"
        echo -e "${YELLOW}Asegúrate de que el Arduino esté conectado.${RESET}"
        return 1
    fi
    
    echo -e "${GREEN}Puertos serie encontrados:${RESET}"
    for i in "${!PORTS[@]}"; do
        echo -e "  ${CYAN}[$((i+1))]${RESET} ${PORTS[$i]}"
        
        # Intentar obtener información del dispositivo
        if command -v udevadm &> /dev/null; then
            INFO=$(udevadm info --name="${PORTS[$i]}" 2>/dev/null | grep -E "(ID_VENDOR|ID_MODEL)" | head -2)
            if [ ! -z "$INFO" ]; then
                echo -e "      ${YELLOW}$(echo "$INFO" | cut -d'=' -f2 | tr '\n' ' ')${RESET}"
            fi
        fi
    done
    
    return 0
}

# Función para probar conexión con Arduino
test_arduino_connection() {
    local port=$1
    local baudrate=${2:-9600}
    
    echo -e "${YELLOW}Probando conexión en $port a $baudrate baudios...${RESET}"
    
    # Verificar permisos
    if [ ! -w "$port" ]; then
        echo -e "${RED}Sin permisos de escritura en $port${RESET}"
        echo -e "${YELLOW}Ejecuta: sudo chmod 666 $port${RESET}"
        return 1
    fi
    
    # Usar Python para probar la conexión
    python3 - <<EOF
import serial
import time
import sys

try:
    ser = serial.Serial('$port', $baudrate, timeout=2)
    time.sleep(2)  # Esperar que Arduino se reinicie
    
    # Enviar comando de prueba
    ser.write(b'PING\\n')
    time.sleep(0.5)
    
    # Leer respuesta
    response = ser.read_all().decode('utf-8', errors='ignore').strip()
    ser.close()
    
    if 'PONG' in response or len(response) > 0:
        print(f"✓ Conexión exitosa: {response}")
        sys.exit(0)
    else:
        print("✗ Sin respuesta del Arduino")
        sys.exit(1)
        
except serial.SerialException as e:
    print(f"✗ Error de conexión: {e}")
    sys.exit(1)
except Exception as e:
    print(f"✗ Error: {e}")
    sys.exit(1)
EOF

    return $?
}

# Función para configurar permisos
configure_permissions() {
    local port=$1
    
    echo -e "${YELLOW}Configurando permisos para $port...${RESET}"
    
    # Agregar usuario al grupo dialout
    if groups $USER | grep -q dialout; then
        echo -e "${GREEN}Usuario ya está en el grupo dialout.${RESET}"
    else
        echo -e "${YELLOW}Agregando usuario al grupo dialout...${RESET}"
        sudo usermod -a -G dialout $USER
        echo -e "${GREEN}Usuario agregado al grupo dialout.${RESET}"
        echo -e "${RED}Necesitas cerrar sesión y volver a iniciar para aplicar los cambios.${RESET}"
    fi
    
    # Configurar permisos temporales
    sudo chmod 666 "$port"
    echo -e "${GREEN}Permisos temporales configurados para $port.${RESET}"
}

# Función para actualizar archivo de configuración
update_config() {
    local port=$1
    local baudrate=$2
    
    local config_file="../config/config.json"
    
    if [ -f "$config_file" ]; then
        echo -e "${YELLOW}Actualizando configuración en $config_file...${RESET}"
        
        # Backup del archivo original
        cp "$config_file" "$config_file.backup"
        
        # Actualizar configuración usando Python
        python3 - <<EOF
import json
import sys

try:
    with open('$config_file', 'r') as f:
        config = json.load(f)
    
    if 'robot' not in config:
        config['robot'] = {}
    
    config['robot']['serial_port'] = '$port'
    config['robot']['baudrate'] = $baudrate
    
    with open('$config_file', 'w') as f:
        json.dump(config, f, indent=4)
    
    print("✓ Configuración actualizada")
    sys.exit(0)
    
except Exception as e:
    print(f"✗ Error actualizando configuración: {e}")
    sys.exit(1)
EOF
        
        if [ $? -eq 0 ]; then
            echo -e "${GREEN}Configuración actualizada exitosamente.${RESET}"
        else
            echo -e "${RED}Error actualizando configuración. Restaurando backup...${RESET}"
            mv "$config_file.backup" "$config_file"
        fi
    else
        echo -e "${YELLOW}Archivo de configuración no encontrado. Creando uno básico...${RESET}"
        cat > "$config_file" << EOF
{
    "robot": {
        "serial_port": "$port",
        "baudrate": $baudrate
    }
}
EOF
        echo -e "${GREEN}Archivo de configuración creado.${RESET}"
    fi
}

# Script principal
main() {
    # Verificar dependencias
    if ! command -v python3 &> /dev/null; then
        echo -e "${RED}Python3 no encontrado. Por favor instálalo.${RESET}"
        exit 1
    fi
    
    if ! python3 -c "import serial" 2>/dev/null; then
        echo -e "${RED}pyserial no encontrado. Instalando...${RESET}"
        pip3 install pyserial
    fi
    
    # Detectar puertos
    if ! detect_serial_ports; then
        echo -e "${RED}No se pueden configurar puertos serie sin dispositivos conectados.${RESET}"
        exit 1
    fi
    
    # Selección de puerto
    echo -e "\n${CYAN}Selecciona el puerto serie (número):${RESET}"
    read -p "Puerto [1]: " selection
    selection=${selection:-1}
    
    if [[ ! "$selection" =~ ^[0-9]+$ ]] || [ "$selection" -lt 1 ] || [ "$selection" -gt ${#PORTS[@]} ]; then
        echo -e "${RED}Selección inválida.${RESET}"
        exit 1
    fi
    
    SELECTED_PORT=${PORTS[$((selection-1))]}
    
    # Selección de baudrate
    echo -e "\n${CYAN}Selecciona la velocidad (baudrate):${RESET}"
    echo -e "  ${CYAN}[1]${RESET} 9600   (recomendado)"
    echo -e "  ${CYAN}[2]${RESET} 115200"
    echo -e "  ${CYAN}[3]${RESET} Otro"
    read -p "Baudrate [1]: " baud_selection
    baud_selection=${baud_selection:-1}
    
    case $baud_selection in
        1) BAUDRATE=9600 ;;
        2) BAUDRATE=115200 ;;
        3) 
            read -p "Introduce baudrate personalizado: " BAUDRATE
            if [[ ! "$BAUDRATE" =~ ^[0-9]+$ ]]; then
                echo -e "${RED}Baudrate inválido.${RESET}"
                exit 1
            fi
            ;;
        *) 
            echo -e "${RED}Selección inválida.${RESET}"
            exit 1
            ;;
    esac
    
    # Configurar permisos
    configure_permissions "$SELECTED_PORT"
    
    # Probar conexión
    if test_arduino_connection "$SELECTED_PORT" "$BAUDRATE"; then
        echo -e "${GREEN}✓ Conexión con Arduino exitosa!${RESET}"
        update_config "$SELECTED_PORT" "$BAUDRATE"
        echo -e "${GREEN}✓ Configuración completada.${RESET}"
    else
        echo -e "${RED}✗ No se pudo establecer conexión con Arduino.${RESET}"
        echo -e "${YELLOW}Verifica que:${RESET}"
        echo -e "  - Arduino esté conectado correctamente"
        echo -e "  - Firmware esté cargado en Arduino"
        echo -e "  - Baudrate sea correcto"
        exit 1
    fi
}

# Ejecutar función principal
main "$@"
