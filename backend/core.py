"""
PRUDENCIO ROBOT - NÚCLEO PRINCIPAL DEL SISTEMA BACKEND
======================================================

Este módulo implementa el núcleo central del sistema backend de Prudencio,
orquestando todos los servicios principales y manejando el ciclo de vida
completo del sistema robótico.

RESPONSABILIDADES PRINCIPALES:
------------------------------
- **Orquestación de Servicios**: Inicialización y coordinación de todos los subsistemas
- **Gestión de Ciclo de Vida**: Startup, funcionamiento y shutdown ordenado
- **Selección de Modo**: Detección automática entre simulación y hardware real
- **Manejo de Señales**: Interceptación de señales del sistema para apagado limpio
- **Gestión Asíncrona**: Coordinación de servicios con asyncio
- **Logging Centralizado**: Configuración y gestión de logs del sistema

ARQUITECTURA DEL SISTEMA:
-------------------------
```
PrudencioCore
├── Service Orchestration
│   ├── WebSocket Handler (tiempo real)
│   ├── MQTT Handler (IoT communication)
│   └── Robot Controller (hardware/simulation)
├── Lifecycle Management
│   ├── Initialization Sequence
│   ├── Service Coordination
│   └── Graceful Shutdown
└── Signal Handling
    ├── SIGINT (Ctrl+C)
    ├── SIGTERM (terminación)
    └── Clean Resource Cleanup
```

SERVICIOS ORQUESTADOS:
----------------------
1. **WebSocketHandler**: Comunicación en tiempo real con frontend
2. **MQTTHandler**: Comunicación IoT y telemetría remota
3. **RobotController**: Control de hardware físico o simulado

MODOS DE OPERACIÓN:
-------------------
- **Modo Real**: Conecta con hardware físico (Arduino, sensores, motores)
- **Modo Simulación**: Utiliza simuladores para desarrollo y testing

VARIABLES DE ENTORNO:
---------------------
- PRUDENCIO_SIM: "true" para modo simulación, "false" para hardware real

FLUJO DE EJECUCIÓN:
-------------------
1. Configuración de logging del sistema
2. Carga de configuración desde múltiples fuentes
3. Detección automática de modo de operación
4. Inicialización de servicios de manera asíncrona
5. Configuración de manejadores de señales
6. Ejecución concurrente de todos los servicios
7. Apagado ordenado al recibir señales de terminación

MANEJO DE ERRORES:
------------------
- Captura y logging de excepciones durante inicialización
- Recuperación graceful de fallos de servicios individuales
- Limpieza garantizada de recursos en caso de error
- Logging detallado para debugging y mantenimiento

CONEXIONES CON OTROS MÓDULOS:
-----------------------------
- backend/handlers/ws_handler.py: Comunicación WebSocket
- backend/handlers/mqtt_handler.py: Comunicación MQTT
- backend/robot_controller.py: Control de hardware real
- backend/robot_controller_sim.py: Control simulado
- backend/config.py: Gestión de configuración
- backend/utils/logger.py: Sistema de logging

DEPENDENCIAS:
-------------
- asyncio: Programación asíncrona y concurrencia
- signal: Manejo de señales del sistema operativo
- logging: Sistema de logs estructurado

EJEMPLO DE USO:
---------------
```bash
# Modo real (hardware físico)
python -m backend.core

# Modo simulación
PRUDENCIO_SIM=true python -m backend.core
```

AUTORES: YoyobubuXD (Yael Elihu Pozos Castillo)
VERSIÓN: 3.0
FECHA: Agosto 2025
LICENCIA: MIT
"""

# =============================================================================
# IMPORTACIONES DEL SISTEMA
# =============================================================================
import asyncio                 # Programación asíncrona y manejo de concurrencia
import signal                  # Manejo de señales del sistema operativo
import sys                     # Interacción con el intérprete de Python
import logging                 # Sistema de logging para monitoreo y debugging
import os                      # Variables de entorno y operaciones del SO

# =============================================================================
# IMPORTACIONES DE HANDLERS Y SERVICIOS
# =============================================================================
from backend.handlers.ws_handler import WebSocketHandler      # Comunicación WebSocket
from backend.handlers.mqtt_handler import MQTTHandler        # Comunicación MQTT/IoT
from backend.utils.logger import setup_logger                # Configuración de logging
from backend.config import get_config                        # Gestión de configuración

# =============================================================================
# SELECCIÓN DINÁMICA DE CONTROLADOR SEGÚN MODO DE OPERACIÓN
# =============================================================================
# Detecta modo de operación desde variable de entorno
IS_SIM = os.environ.get("PRUDENCIO_SIM", "false").lower() == "true"

if IS_SIM:
    # Modo simulación: Usar controlador simulado para development/testing
    from backend.robot_controller_sim import RobotControllerSim as RobotController
else:
    # Modo real: Usar controlador de hardware físico para producción
    from backend.robot_controller import PrudencioRobotController as RobotController

# =============================================================================
# FUNCIONES DE GESTIÓN DEL CICLO DE VIDA
# =============================================================================

async def shutdown(services):
    """
    APAGADO ORDENADO DE TODOS LOS SERVICIOS
    =======================================
    
    Ejecuta el apagado ordenado de todos los servicios del sistema,
    garantizando la liberación correcta de recursos y limpieza de estado.
    
    Args:
        services (list): Lista de servicios a apagar ordenadamente
        
    Características:
        - Manejo individual de errores por servicio
        - Soporte para shutdown síncrono y asíncrono
        - Logging detallado del proceso de apagado
        - Garantía de ejecución incluso con fallos parciales
        
    Proceso de apagado:
        1. Iterar sobre cada servicio en la lista
        2. Detectar si shutdown es asíncrono o síncrono
        3. Ejecutar shutdown apropiado con manejo de errores
        4. Registrar cualquier fallo sin interrumpir el proceso
    """
    for svc in services:
        try:
            # Verificar si el servicio tiene método shutdown
            if hasattr(svc, "shutdown"):
                # Determinar si shutdown es asíncrono
                if asyncio.iscoroutinefunction(svc.shutdown):
                    await svc.shutdown()  # Apagado asíncrono
                else:
                    svc.shutdown()        # Apagado síncrono
                    
            logging.info(f"Servicio {type(svc).__name__} apagado correctamente")
            
        except Exception as e:
            # Registrar error pero continuar con otros servicios
            logging.error(f"Error apagando servicio {type(svc).__name__}: {e}")

async def main():
    """
    FUNCIÓN PRINCIPAL DEL NÚCLEO PRUDENCIO
    ======================================
    
    Función principal que orquesta la inicialización, ejecución y finalización
    de todo el sistema backend de Prudencio.
    
    Secuencia de ejecución:
        1. Configuración del sistema de logging
        2. Carga de configuración desde múltiples fuentes
        3. Inicialización de servicios principales
        4. Configuración de manejadores de señales
        5. Ejecución concurrente de todos los servicios
        6. Apagado ordenado en caso de terminación
        
    Servicios inicializados:
        - WebSocketHandler: Comunicación en tiempo real
        - MQTTHandler: Comunicación IoT y telemetría
        - RobotController: Control de hardware/simulación
        
    Manejo de errores:
        - Captura de excepciones durante inicialización
        - Logging detallado de errores para debugging
        - Limpieza garantizada de recursos en finally
    """
    # =========================================================================
    # FASE 1: CONFIGURACIÓN INICIAL DEL SISTEMA
    # =========================================================================
    setup_logger()  # Configurar sistema de logging
    config = get_config()  # Cargar configuración del sistema
    logger = logging.getLogger("PrudencioCore")
    
    logger.info("=== INICIANDO BACKEND PRUDENCIO ===")
    logger.info(f"Modo de operación: {'SIMULACIÓN' if IS_SIM else 'HARDWARE REAL'}")
    
    # =========================================================================
    # FASE 2: INICIALIZACIÓN DE SERVICIOS PRINCIPALES
    # =========================================================================
    logger.info("Inicializando servicios principales...")
    
    # Crear instancias de todos los servicios
    ws_handler = WebSocketHandler()
    mqtt_handler = MQTTHandler()
    robot_controller = RobotController()
    
    # Lista de servicios para gestión centralizada
    services = [ws_handler, mqtt_handler, robot_controller]
    
    # Inicialización explícita asíncrona si está disponible
    if hasattr(robot_controller, "initialize") and asyncio.iscoroutinefunction(robot_controller.initialize):
        logger.info("Ejecutando inicialización asíncrona del controlador de robot")
        await robot_controller.initialize()
    
    # =========================================================================
    # FASE 3: CONFIGURACIÓN DE MANEJO DE SEÑALES
    # =========================================================================
    # Evento para coordinar el apagado ordenado
    stop_event = asyncio.Event()

    def handle_signal(sig, frame):
        """
        MANEJADOR DE SEÑALES DEL SISTEMA
        ================================
        
        Maneja las señales del sistema operativo para apagado ordenado.
        
        Args:
            sig: Señal recibida (SIGINT, SIGTERM, etc.)
            frame: Frame de ejecución actual
        """
        logger.info(f"Señal {sig.name} recibida - Iniciando apagado ordenado...")
        stop_event.set()  # Activar evento de parada
    
    # Registrar manejadores para señales comunes
    for sig in (signal.SIGINT, signal.SIGTERM):
        signal.signal(sig, handle_signal)
    
    logger.info("Manejadores de señales configurados correctamente")
    
    # =========================================================================
    # FASE 4: EJECUCIÓN CONCURRENTE DE SERVICIOS
    # =========================================================================
    try:
        logger.info("Iniciando ejecución concurrente de todos los servicios...")
        
        # Ejecutar todos los servicios de manera concurrente
        await asyncio.gather(
            ws_handler.start(),       # Servicio WebSocket
            mqtt_handler.start(),     # Servicio MQTT
            robot_controller.start(), # Controlador de robot
            stop_event.wait()         # Esperar señal de parada
        )
        
    except Exception as e:
        logger.exception(f"Error crítico durante ejecución del backend: {e}")
        
    finally:
        # =====================================================================
        # FASE 5: APAGADO ORDENADO Y LIMPIEZA
        # =====================================================================
        logger.info("Iniciando secuencia de apagado ordenado...")
        await shutdown(services)
        logger.info("=== BACKEND PRUDENCIO DETENIDO CORRECTAMENTE ===")

# =============================================================================
# PUNTO DE ENTRADA PRINCIPAL
# =============================================================================

if __name__ == "__main__":
    """
    PUNTO DE ENTRADA DEL SISTEMA PRUDENCIO
    ======================================
    
    Ejecuta el sistema principal con manejo de interrupciones del usuario.
    """
    try:
        # Ejecutar el núcleo principal del sistema
        asyncio.run(main())
        
    except KeyboardInterrupt:
        # Manejo elegante de Ctrl+C
        print("\n=== Backend detenido por el usuario ===")
        
    except Exception as e:
        # Manejo de errores críticos no capturados
        print(f"Error crítico no manejado: {e}")
        sys.exit(1)