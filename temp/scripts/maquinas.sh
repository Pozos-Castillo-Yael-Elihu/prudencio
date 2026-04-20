#!/bin/bash

# --- Instalación automática de dependencias necesarias en local ---
echo "Verificando e instalando dependencias necesarias en local..."
sudo apt-get update
sudo apt-get install -y openssh-client openssh-server xauth gnome-terminal sshpass wakeonlan parallel net-tools htop python3 python3-pip tmux nfs-common nfs-kernel-server build-essential curl wget git software-properties-common

# --- Habilitar y configurar servicios necesarios en local ---
sudo systemctl enable --now ssh
sudo systemctl enable --now nfs-server || sudo systemctl enable --now nfs-kernel-server

# --- Configuración de usuario, red y opción de IP predefinida ---
read -p "Usuario SSH para las máquinas: " SSH_USER
read -s -p "Contraseña SSH para las máquinas: " SSH_PASS
echo
read -p "Prefijo de red (ejemplo 192.168.1): " NET_PREFIX

# --- Opción de IP predefinida para llamar a todas ---
PREDEF_IP="192.168.13.13"
echo "¿Quieres usar la IP predefinida $PREDEF_IP para llamar a todas las máquinas? (s/n)"
read use_predef
if [[ "$use_predef" == "s" || "$use_predef" == "S" ]]; then
    hosts=()
    for i in $(seq 1 300); do
        hosts+=("${SSH_USER}@${PREDEF_IP}")
    done
else
    hosts=()
    for i in $(seq 1 300); do
        hosts+=("${SSH_USER}@${NET_PREFIX}.${i}")
    done
fi

# Opciones para SSH con reenvío X11 (interfaz gráfica)
SSH_OPTS="-X"

# --- Función para habilitar X11Forwarding en remoto ---
enable_x11_forwarding() {
    parallel -j10 --will-cite --tagstring '{#}:' \
        "sshpass -p $SSH_PASS ssh $SSH_OPTS -o StrictHostKeyChecking=no {} 'sudo sed -i \"s/^#*X11Forwarding.*/X11Forwarding yes/\" /etc/ssh/sshd_config && sudo systemctl restart ssh'" ::: "${hosts[@]}"
    echo "X11Forwarding habilitado en todas las máquinas."
}

# --- Función para instalar y habilitar dependencias en todas las máquinas ---
install_remote_deps() {
    parallel -j10 --will-cite --tagstring '{#}:' \
        "sshpass -p $SSH_PASS ssh $SSH_OPTS -o StrictHostKeyChecking=no {} 'sudo apt-get update && sudo apt-get install -y openssh-server xauth python3 python3-pip htop tmux net-tools nfs-common nfs-kernel-server build-essential curl wget git software-properties-common && sudo systemctl enable --now ssh && sudo systemctl enable --now nfs-server || sudo systemctl enable --now nfs-kernel-server'" ::: "${hosts[@]}"
    enable_x11_forwarding
    echo "Dependencias instaladas y servicios habilitados en todas las máquinas."
}

# --- Función para encender máquinas por Wake-on-LAN ---
wake_machines() {
    echo "Introduce las MACs de las máquinas a encender (una por línea, termina con una línea vacía):"
    macs=()
    while read -r mac && [[ $mac ]]; do
        macs+=("$mac")
    done
    for mac in "${macs[@]}"; do
        wakeonlan "$mac"
    done
    echo "Se enviaron paquetes Wake-on-LAN."
}

# --- Función para ejecutar comandos en paralelo en todas o una máquina ---
run_command() {
    echo "¿En cuántas máquinas quieres ejecutar el comando? (todas/una)"
    read target
    if [[ "$target" == "todas" ]]; then
        echo "Introduce el comando a ejecutar en todas las máquinas:"
        read cmd
        parallel -j10 --will-cite --tagstring '{#}:' \
            "sshpass -p $SSH_PASS ssh $SSH_OPTS -o StrictHostKeyChecking=no {} '$cmd'" ::: "${hosts[@]}"
    else
        echo "Introduce el número de la máquina (1-300):"
        read num
        host="${hosts[$((num-1))]}"
        echo "Introduce el comando a ejecutar en $host:"
        read cmd
        sshpass -p "$SSH_PASS" ssh $SSH_OPTS -o StrictHostKeyChecking=no "$host" "$cmd"
    fi
}

# --- Función para abrir terminales SSH con acceso gráfico ---
open_terminals() {
    echo "¿En cuántas máquinas quieres abrir terminal? (todas/una)"
    read target
    if [[ "$target" == "todas" ]]; then
        for host in "${hosts[@]}"; do
            gnome-terminal -- bash -c "ssh $SSH_OPTS $host; exec bash"
        done
    else
        echo "Introduce el número de la máquina (1-300):"
        read num
        host="${hosts[$((num-1))]}"
        gnome-terminal -- bash -c "ssh $SSH_OPTS $host; exec bash"
    fi
    echo "Terminales SSH abiertas."
}

# --- Función para copiar archivos a todas/una máquina ---
copy_files() {
    echo "¿A cuántas máquinas quieres copiar archivos? (todas/una)"
    read target
    echo "Introduce la ruta del archivo o carpeta a copiar:"
    read src
    echo "Introduce la ruta destino (en la máquina remota):"
    read dst
    if [[ "$target" == "todas" ]]; then
        parallel -j10 --will-cite --tagstring '{#}:' \
            "sshpass -p $SSH_PASS scp -o StrictHostKeyChecking=no -r $src {}:$dst" ::: "${hosts[@]}"
    else
        echo "Introduce el número de la máquina (1-300):"
        read num
        host="${hosts[$((num-1))]}"
        sshpass -p "$SSH_PASS" scp -o StrictHostKeyChecking=no -r "$src" "$host:$dst"
    fi
    echo "Transferencia completada."
}

# --- Función para configurar NFS compartido (simple) ---
setup_nfs() {
    echo "Configurando NFS compartido..."
    # Exportar /mnt/cluster_share en el servidor local
    sudo mkdir -p /mnt/cluster_share
    sudo chown $USER:$USER /mnt/cluster_share
    if ! grep -q "/mnt/cluster_share" /etc/exports; then
        echo "/mnt/cluster_share *(rw,sync,no_subtree_check,no_root_squash)" | sudo tee -a /etc/exports
    fi
    sudo exportfs -ra
    # Montar en remotas
    parallel -j10 --will-cite --tagstring '{#}:' \
        "sshpass -p $SSH_PASS ssh $SSH_OPTS -o StrictHostKeyChecking=no {} 'sudo mkdir -p /mnt/cluster_share && sudo mount ${HOSTNAME}:/mnt/cluster_share /mnt/cluster_share || true'" ::: "${hosts[@]}"
    echo "NFS configurado y montado en todas las máquinas."
}

# --- Función para monitorear recursos de todas las máquinas ---
monitor_resources() {
    parallel -j10 --will-cite --tagstring '{#}:' \
        "sshpass -p $SSH_PASS ssh $SSH_OPTS -o StrictHostKeyChecking=no {} 'hostname; uptime; free -h; df -h; nvidia-smi 2>/dev/null || echo Sin GPU'" ::: "${hosts[@]}"
}

# --- Función para instalar Ray (cluster IA) en todas las máquinas ---
install_ray() {
    parallel -j10 --will-cite --tagstring '{#}:' \
        "sshpass -p $SSH_PASS ssh $SSH_OPTS -o StrictHostKeyChecking=no {} 'pip3 install --user ray'" ::: "${hosts[@]}"
    echo "Ray instalado en todas las máquinas."
}

# --- Función para instalar Dask (alternativa a Ray) en todas las máquinas ---
install_dask() {
    parallel -j10 --will-cite --tagstring '{#}:' \
        "sshpass -p $SSH_PASS ssh $SSH_OPTS -o StrictHostKeyChecking=no {} 'pip3 install --user dask distributed'" ::: "${hosts[@]}"
    echo "Dask instalado en todas las máquinas."
}

# --- Menú principal ---
while true; do
    echo
    echo "=== GESTOR DE MÁQUINAS ==="
    echo "1) Instalar y habilitar dependencias necesarias en todas las máquinas"
    echo "2) Controlar máquinas (comandos, terminales, encender, copiar archivos, monitoreo, instalar Ray/Dask, NFS)"
    echo "3) Salir"
    read -p "Elige una opción: " opt
    case $opt in
        1)
            install_remote_deps
            ;;
        2)
            echo
            echo "=== CONTROL DE MÁQUINAS ==="
            echo "a) Ejecutar comando en todas/una máquina"
            echo "b) Abrir terminal SSH gráfica en todas/una máquina"
            echo "c) Encender máquinas por Wake-on-LAN"
            echo "d) Copiar archivos a todas/una máquina"
            echo "e) Monitorear recursos de todas las máquinas"
            echo "f) Instalar Ray (cluster IA) en todas las máquinas"
            echo "g) Instalar Dask (cluster IA) en todas las máquinas"
            echo "h) Configurar NFS compartido"
            echo "i) Habilitar X11Forwarding en todas las máquinas"
            echo "j) Volver"
            read -p "Elige una opción: " subopt
            case $subopt in
                a)
                    run_command
                    ;;
                b)
                    open_terminals
                    ;;
                c)
                    wake_machines
                    ;;
                d)
                    copy_files
                    ;;
                e)
                    monitor_resources
                    ;;
                f)
                    install_ray
                    ;;
                g)
                    install_dask
                    ;;
                h)
                    setup_nfs
                    ;;
                i)
                    enable_x11_forwarding
                    ;;
                j)
                    ;;
                *)
                    echo "Opción no válida."
                    ;;
            esac
            ;;
        3)
            exit 0
            ;;
        *)
            echo "Opción no válida."
            ;;
    esac
done

# Notas:
# - El usuario debe tener permisos sudo en las máquinas remotas.
# - El reenvío X11 debe estar habilitado en /etc/ssh/sshd_config (X11Forwarding yes).
# - Para Wake-on-LAN, debes conocer las MACs y tener configurado el BIOS de las máquinas.
# - Puedes instalar Ray, Dask, etc. para computación distribuida tras conectarte.
# - Puedes agregar más herramientas en la función de instalación remota según tus necesidades.
# - El NFS compartido permite compartir archivos/datos entre todas las máquinas fácilmente.