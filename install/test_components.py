#!/usr/bin/env python3
"""
Prudencio - Script de prueba de componentes
Autor: YoyobubuXD
Última actualización: 2025-08-08

Este script verifica que todos los componentes del sistema estén funcionando correctamente.
"""

import os
import sys
import json
import importlib
import subprocess
from pathlib import Path
from typing import Dict, List, Tuple, Any

# Colores para la consola
class Colors:
    GREEN = '\033[92m'
    RED = '\033[91m'
    YELLOW = '\033[93m'
    BLUE = '\033[94m'
    CYAN = '\033[96m'
    RESET = '\033[0m'
    BOLD = '\033[1m'

def print_header(title: str):
    """Imprime un encabezado decorado."""
    print(f"\n{Colors.CYAN}{Colors.BOLD}{'='*60}")
    print(f"🧪 {title}")
    print(f"{'='*60}{Colors.RESET}")

def print_test(name: str, status: bool, details: str = ""):
    """Imprime el resultado de una prueba."""
    icon = "✅" if status else "❌"
    color = Colors.GREEN if status else Colors.RED
    print(f"{icon} {color}{name}{Colors.RESET}")
    if details:
        print(f"   {Colors.YELLOW}{details}{Colors.RESET}")

def test_python_version() -> Tuple[bool, str]:
    """Verifica la versión de Python."""
    version = sys.version_info
    if version.major == 3 and version.minor >= 8:
        return True, f"Python {version.major}.{version.minor}.{version.micro}"
    return False, f"Python {version.major}.{version.minor}.{version.micro} - Se requiere Python 3.8+"

def test_required_packages() -> Dict[str, Tuple[bool, str]]:
    """Verifica paquetes Python requeridos."""
    required_packages = {
        'fastapi': 'Framework web principal',
        'uvicorn': 'Servidor ASGI',
        'pydantic': 'Validación de datos',
        'websockets': 'Comunicación WebSocket',
        'paho-mqtt': 'Cliente MQTT',
        'pyserial': 'Comunicación serie',
        'opencv-python': 'Visión por computadora',
        'numpy': 'Computación numérica',
        'pillow': 'Procesamiento de imágenes',
        'psutil': 'Información del sistema',
        'loguru': 'Sistema de logging',
        'requests': 'Cliente HTTP'
    }
    
    results = {}
    for package, description in required_packages.items():
        try:
            module = importlib.import_module(package.replace('-', '_'))
            version = getattr(module, '__version__', 'Desconocida')
            results[package] = (True, f"{description} - v{version}")
        except ImportError:
            results[package] = (False, f"{description} - No instalado")
    
    return results

def test_optional_packages() -> Dict[str, Tuple[bool, str]]:
    """Verifica paquetes opcionales."""
    optional_packages = {
        'torch': 'PyTorch para IA',
        'face_recognition': 'Reconocimiento facial',
        'deepface': 'Análisis facial avanzado',
        'pygame': 'Control de joystick',
        'pyttsx3': 'Text-to-Speech',
        'speechrecognition': 'Reconocimiento de voz',
        'mediapipe': 'Análisis multimedia'
    }
    
    results = {}
    for package, description in optional_packages.items():
        try:
            module = importlib.import_module(package.replace('-', '_'))
            version = getattr(module, '__version__', 'Desconocida')
            results[package] = (True, f"{description} - v{version}")
        except ImportError:
            results[package] = (False, f"{description} - No instalado")
    
    return results

def test_project_structure() -> Dict[str, Tuple[bool, str]]:
    """Verifica la estructura del proyecto."""
    project_root = Path(__file__).parent.parent
    required_dirs = [
        'backend',
        'frontend', 
        'arduino',
        'config',
        'logs',
        'data',
        'models',
        'tests',
        'requirements'
    ]
    
    required_files = [
        'backend/main.py',
        'backend/config.py',
        'frontend/index.html',
        'config/config.json',
        'requirements/requirements.txt',
        '.env'
    ]
    
    results = {}
    
    # Verificar directorios
    for dir_name in required_dirs:
        dir_path = project_root / dir_name
        if dir_path.exists() and dir_path.is_dir():
            results[f"dir:{dir_name}"] = (True, f"Directorio {dir_name}")
        else:
            results[f"dir:{dir_name}"] = (False, f"Directorio {dir_name} faltante")
    
    # Verificar archivos
    for file_name in required_files:
        file_path = project_root / file_name
        if file_path.exists() and file_path.is_file():
            results[f"file:{file_name}"] = (True, f"Archivo {file_name}")
        else:
            results[f"file:{file_name}"] = (False, f"Archivo {file_name} faltante")
    
    return results

def test_configuration() -> Tuple[bool, str]:
    """Verifica el archivo de configuración."""
    try:
        project_root = Path(__file__).parent.parent
        config_path = project_root / "config" / "config.json"
        
        if not config_path.exists():
            return False, "Archivo config.json no encontrado"
        
        with open(config_path, 'r') as f:
            config = json.load(f)
        
        required_keys = ['robot', 'websocket', 'mqtt', 'ia']
        missing_keys = [key for key in required_keys if key not in config]
        
        if missing_keys:
            return False, f"Claves faltantes: {', '.join(missing_keys)}"
        
        return True, "Configuración válida"
    
    except json.JSONDecodeError as e:
        return False, f"JSON inválido: {e}"
    except Exception as e:
        return False, f"Error: {e}"

def test_serial_ports() -> Dict[str, Tuple[bool, str]]:
    """Verifica puertos serie disponibles."""
    results = {}
    
    # Puertos comunes en diferentes sistemas
    common_ports = [
        '/dev/ttyUSB0',
        '/dev/ttyUSB1', 
        '/dev/ttyACM0',
        '/dev/ttyACM1',
        'COM3',
        'COM4',
        'COM5'
    ]
    
    available_ports = []
    
    # Usar pyserial para detectar puertos
    try:
        import serial.tools.list_ports
        ports = serial.tools.list_ports.comports()
        available_ports = [port.device for port in ports]
        
        if available_ports:
            results['detection'] = (True, f"Puertos detectados: {', '.join(available_ports)}")
        else:
            results['detection'] = (False, "No se detectaron puertos serie")
            
    except ImportError:
        results['detection'] = (False, "pyserial no disponible para detección")
    
    # Verificar puertos específicos
    for port in common_ports:
        if os.path.exists(port):
            results[f"port:{port}"] = (True, f"Puerto {port} disponible")
        elif port in available_ports:
            results[f"port:{port}"] = (True, f"Puerto {port} detectado")
    
    return results

def test_camera() -> Tuple[bool, str]:
    """Verifica la cámara."""
    try:
        import cv2
        
        # Intentar abrir cámara
        cap = cv2.VideoCapture(0)
        if not cap.isOpened():
            return False, "No se pudo abrir la cámara (índice 0)"
        
        # Intentar capturar frame
        ret, frame = cap.read()
        cap.release()
        
        if not ret or frame is None:
            return False, "No se pudo capturar imagen de la cámara"
        
        height, width = frame.shape[:2]
        return True, f"Cámara OK - Resolución: {width}x{height}"
        
    except ImportError:
        return False, "OpenCV no disponible"
    except Exception as e:
        return False, f"Error de cámara: {e}"

def test_audio() -> Tuple[bool, str]:
    """Verifica capacidades de audio."""
    results = []
    
    # Verificar PyAudio para captura de audio
    try:
        import pyaudio
        p = pyaudio.PyAudio()
        device_count = p.get_device_count()
        p.terminate()
        results.append(f"PyAudio OK - {device_count} dispositivos")
    except ImportError:
        results.append("PyAudio no disponible")
    except Exception as e:
        results.append(f"PyAudio error: {e}")
    
    # Verificar pyttsx3 para TTS
    try:
        import pyttsx3
        engine = pyttsx3.init()
        voices = engine.getProperty('voices')
        engine.stop()
        results.append(f"TTS OK - {len(voices)} voces")
    except ImportError:
        results.append("pyttsx3 no disponible")
    except Exception as e:
        results.append(f"TTS error: {e}")
    
    success = any("OK" in result for result in results)
    return success, "; ".join(results)

def test_network_connectivity() -> Dict[str, Tuple[bool, str]]:
    """Verifica conectividad de red."""
    results = {}
    
    # Verificar conectividad básica
    try:
        import requests
        response = requests.get('http://httpbin.org/status/200', timeout=5)
        if response.status_code == 200:
            results['internet'] = (True, "Conectividad a Internet OK")
        else:
            results['internet'] = (False, f"Error HTTP: {response.status_code}")
    except ImportError:
        results['internet'] = (False, "requests no disponible")
    except requests.exceptions.RequestException as e:
        results['internet'] = (False, f"Sin conectividad: {e}")
    
    # Verificar puerto local
    try:
        import socket
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(1)
        result = sock.connect_ex(('localhost', 8000))
        sock.close()
        
        if result == 0:
            results['local_port'] = (False, "Puerto 8000 ocupado")
        else:
            results['local_port'] = (True, "Puerto 8000 disponible")
    except Exception as e:
        results['local_port'] = (False, f"Error verificando puerto: {e}")
    
    return results

def test_system_resources() -> Dict[str, Tuple[bool, str]]:
    """Verifica recursos del sistema."""
    results = {}
    
    try:
        import psutil
        
        # CPU
        cpu_percent = psutil.cpu_percent(interval=1)
        cpu_count = psutil.cpu_count()
        results['cpu'] = (True, f"CPU: {cpu_percent}% uso, {cpu_count} núcleos")
        
        # Memoria
        memory = psutil.virtual_memory()
        memory_gb = memory.total / (1024**3)
        memory_percent = memory.percent
        results['memory'] = (True, f"RAM: {memory_percent}% usado, {memory_gb:.1f} GB total")
        
        # Disco
        disk = psutil.disk_usage('/')
        disk_gb = disk.total / (1024**3)
        disk_percent = (disk.used / disk.total) * 100
        results['disk'] = (True, f"Disco: {disk_percent:.1f}% usado, {disk_gb:.1f} GB total")
        
        # Temperatura (si está disponible)
        try:
            temps = psutil.sensors_temperatures()
            if temps:
                temp_info = []
                for name, entries in temps.items():
                    for entry in entries:
                        if entry.current:
                            temp_info.append(f"{entry.current}°C")
                if temp_info:
                    results['temperature'] = (True, f"Temperatura: {', '.join(temp_info)}")
            else:
                results['temperature'] = (False, "Sensores de temperatura no disponibles")
        except:
            results['temperature'] = (False, "No se pueden leer sensores de temperatura")
            
    except ImportError:
        results['system'] = (False, "psutil no disponible")
    except Exception as e:
        results['system'] = (False, f"Error del sistema: {e}")
    
    return results

def run_all_tests():
    """Ejecuta todas las pruebas."""
    print(f"{Colors.BOLD}{Colors.BLUE}🤖 Prudencio - Verificador de Componentes{Colors.RESET}")
    print(f"{Colors.BLUE}{'='*60}{Colors.RESET}")
    
    total_tests = 0
    passed_tests = 0
    
    # 1. Versión de Python
    print_header("Versión de Python")
    status, details = test_python_version()
    print_test("Python Version", status, details)
    total_tests += 1
    if status: passed_tests += 1
    
    # 2. Paquetes requeridos
    print_header("Paquetes Python Requeridos")
    package_results = test_required_packages()
    for package, (status, details) in package_results.items():
        print_test(f"Paquete: {package}", status, details)
        total_tests += 1
        if status: passed_tests += 1
    
    # 3. Paquetes opcionales
    print_header("Paquetes Python Opcionales")
    optional_results = test_optional_packages()
    for package, (status, details) in optional_results.items():
        print_test(f"Opcional: {package}", status, details)
        total_tests += 1
        if status: passed_tests += 1
    
    # 4. Estructura del proyecto
    print_header("Estructura del Proyecto")
    structure_results = test_project_structure()
    for item, (status, details) in structure_results.items():
        print_test(details, status)
        total_tests += 1
        if status: passed_tests += 1
    
    # 5. Configuración
    print_header("Configuración")
    status, details = test_configuration()
    print_test("Archivo de configuración", status, details)
    total_tests += 1
    if status: passed_tests += 1
    
    # 6. Puertos serie
    print_header("Puertos Serie")
    serial_results = test_serial_ports()
    for port, (status, details) in serial_results.items():
        print_test(details, status)
        total_tests += 1
        if status: passed_tests += 1
    
    # 7. Cámara
    print_header("Cámara")
    status, details = test_camera()
    print_test("Cámara", status, details)
    total_tests += 1
    if status: passed_tests += 1
    
    # 8. Audio
    print_header("Audio")
    status, details = test_audio()
    print_test("Sistema de audio", status, details)
    total_tests += 1
    if status: passed_tests += 1
    
    # 9. Red
    print_header("Conectividad de Red")
    network_results = test_network_connectivity()
    for test_name, (status, details) in network_results.items():
        print_test(details, status)
        total_tests += 1
        if status: passed_tests += 1
    
    # 10. Recursos del sistema
    print_header("Recursos del Sistema")
    system_results = test_system_resources()
    for resource, (status, details) in system_results.items():
        print_test(details, status)
        total_tests += 1
        if status: passed_tests += 1
    
    # Resumen final
    print_header("Resumen de Pruebas")
    success_rate = (passed_tests / total_tests) * 100 if total_tests > 0 else 0
    
    color = Colors.GREEN if success_rate >= 80 else Colors.YELLOW if success_rate >= 60 else Colors.RED
    print(f"{color}{Colors.BOLD}Pruebas pasadas: {passed_tests}/{total_tests} ({success_rate:.1f}%){Colors.RESET}")
    
    if success_rate >= 80:
        print(f"{Colors.GREEN}🎉 ¡Sistema listo para usar!{Colors.RESET}")
        return True
    elif success_rate >= 60:
        print(f"{Colors.YELLOW}⚠️  Sistema funcional con algunas limitaciones{Colors.RESET}")
        return True
    else:
        print(f"{Colors.RED}❌ Sistema necesita configuración adicional{Colors.RESET}")
        return False

def main():
    """Función principal."""
    try:
        success = run_all_tests()
        sys.exit(0 if success else 1)
    except KeyboardInterrupt:
        print(f"\n{Colors.YELLOW}Pruebas interrumpidas por el usuario.{Colors.RESET}")
        sys.exit(1)
    except Exception as e:
        print(f"\n{Colors.RED}Error inesperado: {e}{Colors.RESET}")
        sys.exit(1)

if __name__ == "__main__":
    main()
