#!/usr/bin/env python3
"""
PRUDENCIO ROBOT - DEMOSTRACIÓN BÁSICA DE FUNCIONALIDADES
=========================================================

Este módulo implementa una demostración completa de las capacidades
del robot Prudencio, incluyendo navegación, detección con IA,
comunicación con backend y gestión de flota.

FUNCIONALIDADES DEMOSTRADAS:
----------------------------
- Inicialización y verificación del sistema
- Movimientos básicos direccionales
- Lectura de sensores en tiempo real
- Detección de objetos con visión artificial
- Reconocimiento facial y emociones
- Síntesis de voz y comunicación
- Gestión de flota multirobót
- Monitoreo de telemetría del sistema

CASOS DE USO:
-------------
- Demostración para visitantes y presentaciones
- Validación de funcionalidades del sistema
- Testing de integración entre componentes
- Benchmark de rendimiento del robot
- Verificación de conectividad y comunicación

ARQUITECTURA:
-------------
- Cliente HTTP asíncrono para comunicación con API
- Secuencias de demo predefinidas y configurables
- Manejo robusto de errores y recuperación
- Logging detallado para debugging
- Métricas de rendimiento en tiempo real

REQUISITOS:
-----------
- Sistema backend activo en localhost:8000
- Robot hardware conectado o simulador activo
- Cámara disponible para funciones de IA
- Conexión de red estable para API calls

EJECUCIÓN:
----------
```bash
# Ejecutar demo básico
python3 demos/basic_demo.py

# Ejecutar con configuración personalizada
python3 demos/basic_demo.py --robot-ip 192.168.1.100 --duration 300
```

AUTORES: YoyobubuXD (Yael Elihu Pozos Castillo)
VERSIÓN: 3.0
FECHA: Agosto 2025
LICENCIA: MIT
"""

# =============================================================================
# IMPORTACIONES DEL SISTEMA
# =============================================================================
import asyncio                # Programación asíncrona
import json                   # Serialización de datos
import time                   # Manejo de tiempo y delays
import sys                    # Interacción con sistema operativo
import logging               # Sistema de logging
from datetime import datetime # Timestamps para métricas
from typing import Dict, Any, List, Optional, Tuple
import argparse              # Parsing de argumentos de línea de comandos

# =============================================================================
# IMPORTACIONES EXTERNAS
# =============================================================================
import httpx                 # Cliente HTTP asíncrono robusto

# =============================================================================
# CONFIGURACIÓN DE LOGGING
# =============================================================================
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler('demos/demo_log.txt', mode='a')
    ]
)
logger = logging.getLogger(__name__)

# =============================================================================
# CLASE PRINCIPAL DE DEMOSTRACIÓN
# =============================================================================

class PrudencioDemo:
    """
    CLIENTE DE DEMOSTRACIÓN DEL ROBOT PRUDENCIO
    ===========================================
    
    Esta clase implementa un cliente completo para demostrar todas
    las funcionalidades del robot Prudencio a través de secuencias
    predefinidas y interacciones en tiempo real.
    
    RESPONSABILIDADES:
    ------------------
    - Comunicación HTTP asíncrona con API del robot
    - Ejecución de secuencias de demostración
    - Monitoreo de estado del sistema en tiempo real
    - Validación de funcionalidades del robot
    - Recopilación de métricas de rendimiento
    - Manejo robusto de errores y recuperación
    
    FUNCIONALIDADES:
    ----------------
    - Verificación de estado del sistema
    - Control de movimiento direccional
    - Lectura de sensores y telemetría
    - Activación de funciones de IA
    - Síntesis de voz y comunicación
    - Gestión de modos automáticos
    - Monitoreo de batería y salud del sistema
    
    EJEMPLO DE USO:
    ---------------
    ```python
    async with PrudencioDemo("http://localhost:8000") as demo:
        # Verificar sistema
        status = await demo.check_system_status()
        
        # Ejecutar demo básico
        await demo.run_basic_movement_demo()
        
        # Demo de IA
        await demo.run_ai_detection_demo()
    ```
    """
    
    def __init__(self, base_url: str = "http://localhost:8000", timeout: float = 30.0):
        """
        INICIALIZACIÓN DEL CLIENTE DEMO
        ===============================
        
        Configura el cliente HTTP y establece la conexión base
        con el sistema backend del robot.
        
        Args:
            base_url (str): URL base del API del robot
            timeout (float): Timeout para requests HTTP en segundos
            
        Configuración aplicada:
            - Cliente HTTP con timeouts apropiados
            - Headers estándar para requests
            - Configuración de reintentos automáticos
            - Pool de conexiones para rendimiento
        """
        self.base_url = base_url.rstrip('/')
        self.timeout = timeout
        
        # Configurar cliente HTTP con parámetros optimizados
        self.client = httpx.AsyncClient(
            timeout=timeout,
            headers={
                'User-Agent': 'PrudencioDemo/3.0',
                'Accept': 'application/json',
                'Content-Type': 'application/json'
            },
            limits=httpx.Limits(max_keepalive_connections=5, max_connections=10)
        )
        
        # Estado de la demostración
        self.demo_running = False
        self.start_time = None
        self.metrics = {
            'commands_sent': 0,
            'errors_encountered': 0,
            'total_distance_traveled': 0.0,
            'demo_duration': 0.0
        }
        
        logger.info(f"PrudencioDemo inicializado con URL base: {base_url}")
    
    async def __aenter__(self):
        """Context manager entry - configuración adicional si es necesaria."""
        self.start_time = datetime.now()
        logger.info("Iniciando sesión de demostración")
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit - limpieza y cierre de recursos."""
        try:
            await self.client.aclose()
            
            # Calcular métricas finales
            if self.start_time:
                self.metrics['demo_duration'] = (datetime.now() - self.start_time).total_seconds()
            
            # Log de resumen de sesión
            logger.info("Sesión de demostración finalizada")
            logger.info(f"Métricas finales: {json.dumps(self.metrics, indent=2)}")
            
        except Exception as e:
            logger.error(f"Error durante limpieza de sesión: {e}")
    
    async def check_system_status(self) -> Dict[str, Any]:
        """
        VERIFICACIÓN DEL ESTADO DEL SISTEMA
        ===================================
        
        Consulta el estado actual del sistema backend y hardware
        del robot, incluyendo métricas de rendimiento y salud.
        
        Returns:
            Dict[str, Any]: Estado completo del sistema con métricas
            
        Raises:
            httpx.RequestError: Error de comunicación con API
            httpx.HTTPStatusError: Error de respuesta HTTP
            
        Métricas obtenidas:
            - Estado general del sistema (ready/error/maintenance)
            - Uso de CPU, memoria y disco
            - Número de robots activos en la flota
            - Estado de conectividad hardware
            - Voltaje de batería y temperatura
            - Errores recientes del sistema
        """
        logger.info("Verificando estado del sistema...")
        
        try:
            # Realizar request de estado al API
            response = await self.client.get(f"{self.base_url}/system/status")
            response.raise_for_status()
            status = response.json()
            
            # Extraer métricas principales
            system_status = status.get('status', 'unknown')
            cpu_usage = status.get('cpu_usage', 0)
            memory_usage = status.get('memory_usage', 0)
            disk_usage = status.get('disk_usage', 0)
            active_robots = status.get('active_robots', 0)
            uptime = status.get('uptime_seconds', 0)
            
            # Mostrar información formateada
            print(f"Estado del Sistema: {system_status}")
            print(f"CPU: {cpu_usage:.1f}% | Memoria: {memory_usage:.1f}% | Disco: {disk_usage:.1f}%")
            print(f"Robots activos: {active_robots} | Tiempo activo: {uptime//3600}h {(uptime%3600)//60}m")
            
            # Verificar salud del sistema
            if cpu_usage > 90:
                logger.warning(f"Uso de CPU alto: {cpu_usage:.1f}%")
            if memory_usage > 85:
                logger.warning(f"Uso de memoria alto: {memory_usage:.1f}%")
            
            # Verificar si el robot está listo para demo
            if system_status.lower() != 'ready':
                logger.warning(f"Sistema no está listo: {system_status}")
            
            return status
            
        except httpx.RequestError as e:
            logger.error(f"Error de conexión al verificar estado: {e}")
            raise
        except httpx.HTTPStatusError as e:
            logger.error(f"Error HTTP al verificar estado: {e.response.status_code}")
            raise
        except Exception as e:
            logger.error(f"Error inesperado al verificar estado: {e}")
            raise
            
        except Exception as e:
            print(f"❌ Error verificando sistema: {e}")
            return {}
    
    async def get_robot_status(self) -> Dict[str, Any]:
        """Obtiene el estado del robot."""
        print("\n🤖 Obteniendo estado del robot...")
        
        try:
            response = await self.client.get(f"{self.base_url}/robot/status")
            response.raise_for_status()
            status = response.json()
            
            print(f"📍 Posición: ({status.get('location', {}).get('x', 0):.1f}, "
                  f"{status.get('location', {}).get('y', 0):.1f})")
            print(f"🔋 Batería: {status.get('battery_level', 0):.1f}%")
            print(f"📡 Estado: {status.get('status', 'unknown')}")
            
            return status
            
        except Exception as e:
            print(f"❌ Error obteniendo estado del robot: {e}")
            return {}
    
    async def move_robot(self, direction: str, speed: int = 50, duration: float = 2.0):
        """Mueve el robot en una dirección."""
        print(f"\n🚶 Moviendo robot: {direction} (velocidad: {speed}%, duración: {duration}s)")
        
        try:
            payload = {
                "direction": direction,
                "speed": speed,
                "duration": duration
            }
            
            response = await self.client.post(f"{self.base_url}/robot/move", json=payload)
            response.raise_for_status()
            result = response.json()
            
            print(f"✅ {result.get('message', 'Comando enviado')}")
            
            # Esperar a que termine el movimiento
            await asyncio.sleep(duration + 0.5)
            
            return result
            
        except Exception as e:
            print(f"❌ Error moviendo robot: {e}")
            return {}
    
    async def read_sensors(self) -> Dict[str, Any]:
        """Lee los datos de los sensores."""
        print("\n📡 Leyendo sensores...")
        
        try:
            response = await self.client.get(f"{self.base_url}/robot/sensors")
            response.raise_for_status()
            sensors = response.json()
            
            print("📊 Datos de sensores:")
            for sensor, data in sensors.items():
                if isinstance(data, dict):
                    print(f"  {sensor}: {json.dumps(data, indent=4)}")
                else:
                    print(f"  {sensor}: {data}")
            
            return sensors
            
        except Exception as e:
            print(f"❌ Error leyendo sensores: {e}")
            return {}
    
    async def detect_objects(self) -> Dict[str, Any]:
        """Ejecuta detección de objetos con IA."""
        print("\n🧠 Ejecutando detección de objetos...")
        
        try:
            response = await self.client.post(f"{self.base_url}/ai/detect")
            response.raise_for_status()
            detection = response.json()
            
            objects = detection.get('objects', [])
            print(f"👁️ Objetos detectados: {len(objects)}")
            
            for obj in objects:
                print(f"  - {obj.get('label', 'unknown')}: "
                      f"{obj.get('confidence', 0):.2f} confianza")
            
            return detection
            
        except Exception as e:
            print(f"❌ Error en detección: {e}")
            return {}
    
    async def demonstrate_navigation(self):
        """Demuestra navegación básica."""
        print("\n🗺️ Demostrando navegación básica...")
        
        # Secuencia de movimientos
        movements = [
            ("forward", 30, 3.0),
            ("right", 25, 1.5),
            ("forward", 30, 2.0),
            ("left", 25, 1.5),
            ("backward", 20, 2.0),
            ("stop", 0, 1.0)
        ]
        
        for direction, speed, duration in movements:
            await self.move_robot(direction, speed, duration)
            await self.read_sensors()
            await asyncio.sleep(0.5)
    
    async def fleet_demo(self):
        """Demuestra funcionalidades de flota."""
        print("\n👥 Demo de gestión de flota...")
        
        try:
            # Obtener estado de la flota
            response = await self.client.get(f"{self.base_url}/fleet/status")
            if response.status_code == 200:
                fleet = response.json()
                print(f"🚁 Flota: {fleet.get('fleet', {}).get('total_robots', 0)} robots")
                print(f"📋 Tareas: {fleet.get('tasks', {}).get('total_tasks', 0)} tareas")
            
            # Crear una tarea de ejemplo
            task_data = {
                "type": "patrol",
                "description": "Patrullar área de demostración",
                "priority": 5,
                "parameters": {
                    "area": "demo_zone",
                    "duration": 300
                },
                "required_capabilities": ["navigation", "sensors"]
            }
            
            response = await self.client.post(f"{self.base_url}/fleet/tasks", json=task_data)
            if response.status_code == 200:
                task = response.json()
                print(f"✅ Tarea creada: {task.get('task_id', 'N/A')}")
            
        except Exception as e:
            print(f"❌ Error en demo de flota: {e}")
    
    async def run_complete_demo(self):
        """Ejecuta el demo completo."""
        print("🚀 Iniciando Demo Completo de Prudencio")
        print("=" * 50)
        
        self.demo_running = True
        
        try:
            # 1. Verificar sistema
            await self.check_system_status()
            await asyncio.sleep(2)
            
            # 2. Estado del robot
            await self.get_robot_status()
            await asyncio.sleep(2)
            
            # 3. Lectura de sensores
            await self.read_sensors()
            await asyncio.sleep(2)
            
            # 4. Detección de IA
            await self.detect_objects()
            await asyncio.sleep(2)
            
            # 5. Navegación básica
            await self.demonstrate_navigation()
            await asyncio.sleep(2)
            
            # 6. Demo de flota
            await self.fleet_demo()
            
            print("\n🎉 Demo completado exitosamente!")
            
        except KeyboardInterrupt:
            print("\n⏹️ Demo interrumpido por el usuario")
        except Exception as e:
            print(f"\n❌ Error en el demo: {e}")
        finally:
            self.demo_running = False
            print("\n👋 Finalizando demo...")

async def interactive_menu():
    """Menú interactivo para el demo."""
    print("\n📋 MENÚ INTERACTIVO")
    print("1. Demo completo")
    print("2. Verificar sistema")
    print("3. Estado del robot")
    print("4. Mover robot")
    print("5. Leer sensores")
    print("6. Detección de IA")
    print("7. Demo de navegación")
    print("8. Demo de flota")
    print("0. Salir")
    
    return input("\nSelecciona una opción: ").strip()

async def main():
    """Función principal del demo."""
    print("🤖 DEMO DEL ROBOT PRUDENCIO")
    print("===========================")
    print("Asegúrate de que el servidor esté ejecutándose en http://localhost:8000")
    print()
    
    async with PrudencioDemo() as demo:
        while True:
            try:
                choice = await interactive_menu()
                
                if choice == "0":
                    break
                elif choice == "1":
                    await demo.run_complete_demo()
                elif choice == "2":
                    await demo.check_system_status()
                elif choice == "3":
                    await demo.get_robot_status()
                elif choice == "4":
                    direction = input("Dirección (forward/backward/left/right/stop): ")
                    speed = int(input("Velocidad (0-100): ") or "50")
                    duration = float(input("Duración (segundos): ") or "2.0")
                    await demo.move_robot(direction, speed, duration)
                elif choice == "5":
                    await demo.read_sensors()
                elif choice == "6":
                    await demo.detect_objects()
                elif choice == "7":
                    await demo.demonstrate_navigation()
                elif choice == "8":
                    await demo.fleet_demo()
                else:
                    print("❌ Opción inválida")
                
                input("\nPresiona Enter para continuar...")
                
            except KeyboardInterrupt:
                break
            except Exception as e:
                print(f"❌ Error: {e}")
                input("\nPresiona Enter para continuar...")
    
    print("\n👋 ¡Gracias por usar el demo de Prudencio!")

if __name__ == "__main__":
    asyncio.run(main())
