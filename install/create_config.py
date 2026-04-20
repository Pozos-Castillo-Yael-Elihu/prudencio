#!/usr/bin/env python3
"""
Prudencio - Script de creación de configuración
Autor: YoyobubuXD
Última actualización: 2025-08-08

Este script crea archivos de configuración por defecto para Prudencio.
"""

import json
import os
import sys
from pathlib import Path

def get_project_root():
    """Obtiene la ruta raíz del proyecto."""
    return Path(__file__).parent.parent

def create_default_config():
    """Crea la configuración por defecto."""
    project_root = get_project_root()
    
    config = {
        "debug": True,
        "log_file": str(project_root / "logs" / "debug.log"),
        "error_log": str(project_root / "logs" / "errorctl.txt"),
        
        "server": {
            "host": "0.0.0.0",
            "port": 8000,
            "reload": True,
            "workers": 1
        },
        
        "websocket": {
            "host": "0.0.0.0",
            "port": 8001,
            "max_connections": 50,
            "ping_interval": 30,
            "ping_timeout": 10
        },
        
        "mqtt": {
            "broker": "localhost",
            "port": 1883,
            "username": "",
            "password": "",
            "topic": "prudencio/commands",
            "telemetry_topic": "prudencio/telemetry",
            "qos": 1,
            "keepalive": 60,
            "reconnect_delay": 5
        },
        
        "robot": {
            "serial_port": "/dev/ttyUSB0",
            "baudrate": 9600,
            "timeout": 5,
            "simulation": False,
            "motor": {
                "type": "monster_motor_shield",
                "pins": {
                    "left": [3, 4],
                    "right": [5, 6]
                },
                "max_speed": 255,
                "min_speed": 0
            },
            "sensors": {
                "ultrasonic": {
                    "trigger_pin": 7,
                    "echo_pin": 8,
                    "max_distance": 400
                },
                "line_sensor": {
                    "pins": [A0, A1, A2, A3, A4],
                    "threshold": 512
                }
            },
            "servo": {
                "camera_pan": 9,
                "camera_tilt": 10,
                "arm": 11
            }
        },
        
        "ia": {
            "camera_index": 0,
            "camera_resolution": [640, 480],
            "camera_fps": 30,
            "simulation": False,
            "models_path": str(project_root / "models"),
            
            "confidence_thresholds": {
                "face_recognition": 0.6,
                "object_detection": 0.5,
                "emotion_recognition": 0.4
            },
            
            "face_recognition": {
                "enabled": True,
                "model": "hog",  # hog, cnn
                "database_path": str(project_root / "data" / "faces"),
                "max_faces": 10
            },
            
            "object_detection": {
                "enabled": True,
                "model_path": str(project_root / "models" / "object_detection_model.tflite"),
                "labels_path": str(project_root / "data" / "coco_labels.txt"),
                "max_objects": 20
            },
            
            "emotion_recognition": {
                "enabled": True,
                "model": "deepface",
                "backends": ["opencv", "retinaface"],
                "actions": ["emotion", "age", "gender", "race"]
            }
        },
        
        "tts": {
            "enabled": True,
            "engine": "pyttsx3",
            "rate": 150,
            "volume": 0.8,
            "voice_id": 0,
            "queue_size": 10
        },
        
        "voice_recognition": {
            "enabled": True,
            "engine": "vosk",
            "model_path": str(project_root / "models" / "vosk"),
            "language": "es-ES",
            "timeout": 5,
            "phrase_timeout": 0.3
        },
        
        "navigation": {
            "modes": {
                "manual": True,
                "automatic": True,
                "line_following": True,
                "obstacle_avoidance": True,
                "demo": True
            },
            
            "pid": {
                "kp": 1.0,
                "ki": 0.1,
                "kd": 0.05,
                "setpoint": 0,
                "output_limits": [-255, 255]
            },
            
            "speeds": {
                "normal": 120,
                "slow": 80,
                "fast": 200,
                "turn": 100
            }
        },
        
        "security": {
            "jwt": {
                "secret_key": "prudencio-jwt-secret-change-in-production",
                "algorithm": "HS256",
                "expiration_hours": 24
            },
            
            "rate_limiting": {
                "enabled": True,
                "requests_per_minute": 60,
                "burst_limit": 100
            },
            
            "cors": {
                "enabled": True,
                "origins": ["*"],
                "methods": ["GET", "POST", "PUT", "DELETE"],
                "headers": ["*"]
            }
        },
        
        "monitoring": {
            "metrics": {
                "enabled": True,
                "interval": 60,
                "history_size": 1000
            },
            
            "alerts": {
                "enabled": True,
                "cpu_threshold": 80,
                "memory_threshold": 80,
                "disk_threshold": 90,
                "temperature_threshold": 75
            }
        },
        
        "paths": {
            "data": str(project_root / "data"),
            "logs": str(project_root / "logs"),
            "models": str(project_root / "models"),
            "static": str(project_root / "static"),
            "config": str(project_root / "config")
        }
    }
    
    return config

def create_directories(config):
    """Crea los directorios necesarios."""
    directories = [
        config["paths"]["data"],
        config["paths"]["logs"],
        config["paths"]["models"],
        config["paths"]["static"],
        config["paths"]["config"],
        config["ia"]["face_recognition"]["database_path"],
        os.path.join(config["paths"]["data"], "maps"),
        os.path.join(config["paths"]["data"], "training"),
        os.path.join(config["paths"]["static"], "images"),
        os.path.join(config["paths"]["static"], "audio"),
        os.path.join(config["paths"]["static"], "fonts"),
        os.path.join(config["paths"]["logs"], "archived"),
        os.path.join(config["paths"]["logs"], "backup")
    ]
    
    for directory in directories:
        os.makedirs(directory, exist_ok=True)
        print(f"✓ Directorio creado/verificado: {directory}")

def create_log_files(config):
    """Crea archivos de log iniciales."""
    log_files = [
        config["log_file"],
        config["error_log"]
    ]
    
    for log_file in log_files:
        if not os.path.exists(log_file):
            with open(log_file, 'w') as f:
                f.write(f"# Log file created: {log_file}\n")
            print(f"✓ Archivo de log creado: {log_file}")
        else:
            print(f"✓ Archivo de log existente: {log_file}")

def save_config(config, config_path):
    """Guarda la configuración en archivo JSON."""
    try:
        with open(config_path, 'w', encoding='utf-8') as f:
            json.dump(config, f, indent=4, ensure_ascii=False)
        print(f"✓ Configuración guardada en: {config_path}")
        return True
    except Exception as e:
        print(f"✗ Error guardando configuración: {e}")
        return False

def create_sample_data():
    """Crea archivos de datos de ejemplo."""
    project_root = get_project_root()
    
    # Crear labels COCO
    coco_labels_path = project_root / "data" / "coco_labels.txt"
    if not coco_labels_path.exists():
        coco_labels = [
            "person", "bicycle", "car", "motorcycle", "airplane", "bus", "train", "truck",
            "boat", "traffic light", "fire hydrant", "stop sign", "parking meter", "bench",
            "bird", "cat", "dog", "horse", "sheep", "cow", "elephant", "bear", "zebra",
            "giraffe", "backpack", "umbrella", "handbag", "tie", "suitcase", "frisbee",
            "skis", "snowboard", "sports ball", "kite", "baseball bat", "baseball glove",
            "skateboard", "surfboard", "tennis racket", "bottle", "wine glass", "cup",
            "fork", "knife", "spoon", "bowl", "banana", "apple", "sandwich", "orange",
            "broccoli", "carrot", "hot dog", "pizza", "donut", "cake", "chair", "couch",
            "potted plant", "bed", "dining table", "toilet", "tv", "laptop", "mouse",
            "remote", "keyboard", "cell phone", "microwave", "oven", "toaster", "sink",
            "refrigerator", "book", "clock", "vase", "scissors", "teddy bear", "hair drier",
            "toothbrush"
        ]
        
        with open(coco_labels_path, 'w') as f:
            for label in coco_labels:
                f.write(f"{label}\n")
        print(f"✓ Archivo de etiquetas COCO creado: {coco_labels_path}")
    
    # Crear archivo de datos del sistema
    system_data_path = project_root / "data" / "system_data.json"
    if not system_data_path.exists():
        system_data = {
            "version": "1.0.0",
            "installation_date": "2025-08-08",
            "robot_id": "prudencio-001",
            "calibration": {
                "camera": {
                    "calibrated": False,
                    "matrix": None,
                    "distortion": None
                },
                "sensors": {
                    "ultrasonic": {
                        "calibrated": False,
                        "offset": 0
                    },
                    "line_sensor": {
                        "calibrated": False,
                        "thresholds": []
                    }
                }
            }
        }
        
        with open(system_data_path, 'w') as f:
            json.dump(system_data, f, indent=4)
        print(f"✓ Archivo de datos del sistema creado: {system_data_path}")

def main():
    """Función principal."""
    print("🤖 Prudencio - Creador de Configuración")
    print("=" * 50)
    
    project_root = get_project_root()
    config_path = project_root / "config" / "config.json"
    
    # Verificar si el archivo ya existe
    if config_path.exists():
        response = input(f"El archivo {config_path} ya existe. ¿Sobrescribir? (y/N): ")
        if response.lower() not in ['y', 'yes', 's', 'si']:
            print("Operación cancelada.")
            return
    
    try:
        # Crear configuración
        print("\n📋 Creando configuración por defecto...")
        config = create_default_config()
        
        # Crear directorios
        print("\n📁 Creando directorios...")
        create_directories(config)
        
        # Crear archivos de log
        print("\n📝 Creando archivos de log...")
        create_log_files(config)
        
        # Guardar configuración
        print("\n💾 Guardando configuración...")
        if save_config(config, config_path):
            print(f"\n✅ Configuración creada exitosamente!")
            print(f"📁 Archivo: {config_path}")
            print(f"🔧 Edita el archivo para personalizar la configuración.")
        else:
            print("\n❌ Error creando configuración.")
            sys.exit(1)
        
        # Crear datos de ejemplo
        print("\n📊 Creando datos de ejemplo...")
        create_sample_data()
        
        print("\n🎉 ¡Configuración completada!")
        print("\nPróximos pasos:")
        print("1. Revisa y edita config/config.json según tus necesidades")
        print("2. Configura el puerto serie con: install/configure_serial.sh")
        print("3. Instala las dependencias: pip install -r requirements/requirements.txt")
        print("4. Ejecuta el sistema: python -m backend.main")
        
    except Exception as e:
        print(f"\n❌ Error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
