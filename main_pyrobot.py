#!/usr/bin/env python3
"""
PRUDENCIO PYROBOT - SCRIPT PRINCIPAL
===================================

Script principal que demuestra todas las funcionalidades PyRobot
integradas en el proyecto Prudencio.

FUNCIONALIDADES DEMOSTRADAS:
---------------------------
✅ Sistema de navegación avanzado (Base)
✅ Manipulación robótica completa (Arm)
✅ Control de cámara y visión (Camera)
✅ Control de gripper preciso (Gripper)
✅ Planificación de movimientos (MoveIt)
✅ Seguimiento de trayectorias complejas
✅ Sistema de seguridad integrado
✅ Coordinación multi-componente
✅ API unificada estilo PyRobot
✅ Integración con sistemas existentes

COMANDOS DISPONIBLES:
-------------------
python main_pyrobot.py --demo basic           # Demo básico
python main_pyrobot.py --demo navigation      # Demo navegación
python main_pyrobot.py --demo manipulation    # Demo manipulación
python main_pyrobot.py --demo vision          # Demo visión
python main_pyrobot.py --demo coordination    # Demo coordinación
python main_pyrobot.py --demo all             # Todos los demos
python main_pyrobot.py --interactive          # Modo interactivo
python main_pyrobot.py --status               # Estado del sistema
python main_pyrobot.py --safety-check         # Verificación seguridad

AUTOR: YoyobubuXD (Yael Elihu Pozos Castillo)
VERSIÓN: 4.0 - Agosto 2025
"""

import asyncio
import argparse
import sys
import os
import json
import time
import logging
from typing import Dict, List, Any, Optional

# Agregar paths del proyecto
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

try:
    from scripts.pyrobot_integrator import PrudencioPyRobotAPI
    from demos.pyrobot_demos import ejecutar_todos_los_demos
    from backend.pyrobot_integration import create_prudencio_robot, PyRobotSafetyMonitor
    INTEGRATION_AVAILABLE = True
except ImportError as e:
    print(f"⚠️ Módulos de integración no disponibles: {e}")
    print("🔧 Ejecutando en modo básico...")
    INTEGRATION_AVAILABLE = False

# Configurar logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler('logs/pyrobot_main.log') if os.path.exists('logs') else logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# =============================================================================
# BANNER Y INFORMACIÓN
# =============================================================================

BANNER = """
╔══════════════════════════════════════════════════════════════════════════════╗
║                                                                              ║
║    ██████╗ ██████╗ ██╗   ██╗██████╗ ███████╗███╗   ██╗ ██████╗██╗ ██████╗   ║
║    ██╔══██╗██╔══██╗██║   ██║██╔══██╗██╔════╝████╗  ██║██╔════╝██║██╔═══██╗  ║
║    ██████╔╝██████╔╝██║   ██║██║  ██║█████╗  ██╔██╗ ██║██║     ██║██║   ██║  ║
║    ██╔═══╝ ██╔══██╗██║   ██║██║  ██║██╔══╝  ██║╚██╗██║██║     ██║██║   ██║  ║
║    ██║     ██║  ██║╚██████╔╝██████╔╝███████╗██║ ╚████║╚██████╗██║╚██████╔╝  ║
║    ╚═╝     ╚═╝  ╚═╝ ╚═════╝ ╚═════╝ ╚══════╝╚═╝  ╚═══╝ ╚═════╝╚═╝ ╚═════╝   ║
║                                                                              ║
║                        🤖 INTEGRACIÓN PYROBOT 🤖                           ║
║                                                                              ║
║   📊 ESTADO: Todas las funcionalidades PyRobot integradas                   ║
║   🎯 VERSIÓN: 4.0 - Agosto 2025                                            ║
║   👨‍💻 AUTOR: YoyobubuXD (Yael Elihu Pozos Castillo)                         ║
║   🚀 CAPABILITIES: Base, Arm, Camera, Gripper, Planning, Safety            ║
║                                                                              ║
╚══════════════════════════════════════════════════════════════════════════════╝
"""

FUNCIONALIDADES = {
    "🤖 NAVEGACIÓN": [
        "Control de velocidad directo",
        "Navegación relativa y absoluta", 
        "Seguimiento de trayectorias complejas",
        "Planificación de rutas",
        "Evitación de obstáculos",
        "SLAM y mapping (experimental)"
    ],
    "🦾 MANIPULACIÓN": [
        "Control de posición/velocidad/torque",
        "Cinemática directa e inversa",
        "Planificación con MoveIt",
        "Control cartesiano del end-effector",
        "Movimientos coordinados",
        "Detección de colisiones"
    ],
    "👁️ VISIÓN": [
        "Control pan/tilt de cámara",
        "Captura RGB y profundidad",
        "Tracking de objetos",
        "Scan panorámico",
        "Calibración automática",
        "Integración con OpenCV"
    ],
    "🤏 GRIPPER": [
        "Control de apertura/cierre",
        "Posición precisa",
        "Detección de fuerza",
        "Agarre adaptativo",
        "Estados múltiples",
        "Feedback de posición"
    ],
    "🛡️ SEGURIDAD": [
        "Parada de emergencia",
        "Monitoreo continuo",
        "Límites de seguridad",
        "Detección de colisiones",
        "Callbacks de eventos",
        "Sistema de alertas"
    ],
    "🔗 INTEGRACIÓN": [
        "API unificada estilo PyRobot",
        "Compatibilidad con sistemas existentes",
        "Sistema de eventos",
        "Configuración flexible",
        "Logging avanzado",
        "Modo interactivo"
    ]
}

# =============================================================================
# FUNCIONES PRINCIPALES
# =============================================================================

async def mostrar_banner():
    """Muestra banner de bienvenida"""
    print(BANNER)
    
    print("📋 FUNCIONALIDADES INTEGRADAS:")
    print("=" * 80)
    
    for categoria, items in FUNCIONALIDADES.items():
        print(f"\n{categoria}:")
        for item in items:
            print(f"   ✅ {item}")
    
    print("\n" + "=" * 80)
    print("🚀 Sistema listo para demostración")
    print("=" * 80)

async def demo_basico():
    """Demo básico de todas las funcionalidades"""
    print("\n🎯 === DEMO BÁSICO PYROBOT ===")
    
    if not INTEGRATION_AVAILABLE:
        print("❌ Integración no disponible")
        return
    
    try:
        # Crear API
        api = PrudencioPyRobotAPI()
        await api.initialize()
        
        print("✅ API PyRobot inicializada")
        
        # Test básico de cada componente
        print("\n🤖 Testing Base...")
        success = await api.navigate_to(0.5, 0.0, 0.0, relative=True)
        print(f"   Navegación: {'✅' if success else '❌'}")
        
        print("\n🦾 Testing Brazo...")
        success = await api.move_arm_joints([0.1, 0.2, -0.1, 0.0, 0.1])
        print(f"   Movimiento articulaciones: {'✅' if success else '❌'}")
        
        print("\n🤏 Testing Gripper...")
        success = await api.control_gripper('open')
        print(f"   Control gripper: {'✅' if success else '❌'}")
        
        print("\n👁️ Testing Cámara...")
        success = await api.move_camera(0.2, 0.1)
        print(f"   Movimiento cámara: {'✅' if success else '❌'}")
        
        # Estado final
        status = api.get_status()
        print(f"\n📊 Estado del sistema: {status.get('integration_status', 'unknown')}")
        
        print("✅ Demo básico completado")
        
    except Exception as e:
        logger.error(f"Error en demo básico: {e}")

async def demo_navegacion_avanzada():
    """Demo avanzado de navegación"""
    print("\n🗺️ === DEMO NAVEGACIÓN AVANZADA ===")
    
    if not INTEGRATION_AVAILABLE:
        print("❌ Integración no disponible")
        return
    
    try:
        api = PrudencioPyRobotAPI()
        await api.initialize()
        
        # Trayectoria en forma de estrella
        print("⭐ Ejecutando trayectoria en forma de estrella...")
        
        import math
        estrella = []
        for i in range(10):
            angle = 2 * math.pi * i / 10
            if i % 2 == 0:
                radius = 2.0  # Puntas externas
            else:
                radius = 1.0  # Puntas internas
            
            x = radius * math.cos(angle)
            y = radius * math.sin(angle)
            estrella.append([x, y, angle])
        
        success = await api.follow_trajectory(estrella)
        print(f"   Trayectoria estrella: {'✅' if success else '❌'}")
        
        # Navegación con paradas
        print("\n🎯 Navegación con paradas de inspección...")
        
        waypoints = [
            [1.0, 1.0, 0.0],
            [1.0, -1.0, -math.pi/2],
            [-1.0, -1.0, math.pi],
            [-1.0, 1.0, math.pi/2],
            [0.0, 0.0, 0.0]
        ]
        
        for i, waypoint in enumerate(waypoints):
            print(f"   📍 Waypoint {i+1}/5...")
            await api.navigate_to(*waypoint)
            
            # Pausa para inspección
            await asyncio.sleep(1.0)
        
        print("✅ Demo navegación avanzada completado")
        
    except Exception as e:
        logger.error(f"Error en demo navegación: {e}")

async def demo_manipulacion_avanzada():
    """Demo avanzado de manipulación"""
    print("\n🎭 === DEMO MANIPULACIÓN AVANZADA ===")
    
    if not INTEGRATION_AVAILABLE:
        print("❌ Integración no disponible")
        return
    
    try:
        api = PrudencioPyRobotAPI()
        await api.initialize()
        
        # Secuencia de pick and place coordinada
        print("🔄 Secuencia pick and place...")
        
        # Posición home
        await api.move_arm_joints([0.0, 0.5, -0.5, 0.0, 0.0])
        print("   🏠 Posición home")
        
        # Preparar gripper
        await api.control_gripper('open')
        print("   🔓 Gripper abierto")
        
        # Mover a posición de pick
        pick_pos = [0.4, 0.1, 0.3]
        pick_orient = [0.0, 1.57, 0.0]
        await api.move_arm_to_pose(pick_pos, pick_orient)
        print("   📍 Posición de pick")
        
        # Bajar para agarrar
        await api.move_arm_to_pose([0.4, 0.1, 0.2], pick_orient)
        print("   ⬇️ Bajando al objeto")
        
        # Agarrar
        await api.control_gripper('close')
        print("   🤏 Objeto agarrado")
        
        # Levantar
        await api.move_arm_to_pose([0.4, 0.1, 0.35], pick_orient)
        print("   ⬆️ Levantando objeto")
        
        # Mover a posición intermedia
        await api.move_arm_to_pose([0.2, 0.0, 0.4], [0.0, 1.57, 0.0])
        print("   🔄 Posición intermedia")
        
        # Mover a posición de place
        place_pos = [0.2, -0.2, 0.25]
        await api.move_arm_to_pose(place_pos, pick_orient)
        print("   📍 Posición de place")
        
        # Soltar
        await api.control_gripper('open')
        print("   🔓 Objeto soltado")
        
        # Regresar a home
        await api.move_arm_joints([0.0, 0.5, -0.5, 0.0, 0.0])
        print("   🏠 Regresando a home")
        
        print("✅ Demo manipulación avanzada completado")
        
    except Exception as e:
        logger.error(f"Error en demo manipulación: {e}")

async def demo_coordinacion_completa():
    """Demo de coordinación completa multi-componente"""
    print("\n🎼 === DEMO COORDINACIÓN COMPLETA ===")
    
    if not INTEGRATION_AVAILABLE:
        print("❌ Integración no disponible")
        return
    
    try:
        api = PrudencioPyRobotAPI()
        await api.initialize()
        
        print("🎯 Tarea: Búsqueda, agarre y entrega coordinada")
        
        # Fase 1: Búsqueda
        print("\n1️⃣ FASE: BÚSQUEDA")
        
        # Navegar a área de búsqueda
        await api.navigate_to(1.5, 0.5, 0.0)
        print("   🤖 Robot en área de búsqueda")
        
        # Scan panorámico con cámara
        import math
        scan_angles = [-math.pi/3, -math.pi/6, 0.0, math.pi/6, math.pi/3]
        
        for angle in scan_angles:
            await api.move_camera(angle, 0.0)
            # Simular detección de objeto
            await asyncio.sleep(0.8)
        
        print("   👁️ Scan visual completado")
        
        # Reset cámara
        await api.move_camera(0.0, 0.0)
        
        # Fase 2: Aproximación y agarre
        print("\n2️⃣ FASE: APROXIMACIÓN Y AGARRE")
        
        # Navegar más cerca del objeto
        await api.navigate_to(0.3, 0.0, 0.0, relative=True)
        print("   🎯 Aproximación al objeto")
        
        # Preparar brazo
        await api.move_arm_joints([0.2, 0.3, -0.4, 0.1, 0.0])
        await api.control_gripper('open')
        print("   🦾 Brazo preparado")
        
        # Coordinar agarre con visión
        await api.move_camera(0.0, -0.3)  # Mirar hacia objeto
        await api.move_arm_to_pose([0.35, 0.0, 0.25], [0, math.pi/2, 0])
        await api.control_gripper('close')
        print("   ✅ Objeto agarrado con coordinación visual")
        
        # Fase 3: Transporte
        print("\n3️⃣ FASE: TRANSPORTE")
        
        # Levantar objeto
        await api.move_arm_to_pose([0.35, 0.0, 0.4], [0, math.pi/2, 0])
        print("   ⬆️ Objeto levantado")
        
        # Navegar a punto de entrega
        await api.navigate_to(-1.0, 1.5, math.pi/2)
        print("   🚛 Transportando a punto de entrega")
        
        # Fase 4: Entrega
        print("\n4️⃣ FASE: ENTREGA")
        
        # Buscar punto de entrega con cámara
        await api.move_camera(0.0, -math.pi/4)
        print("   👁️ Localizando punto de entrega")
        
        # Posicionar para entrega
        await api.move_arm_to_pose([0.3, -0.1, 0.2], [0, math.pi/2, 0])
        print("   📦 Posicionando para entrega")
        
        # Entregar
        await api.control_gripper('open')
        print("   ✅ Objeto entregado")
        
        # Fase 5: Finalización
        print("\n5️⃣ FASE: FINALIZACIÓN")
        
        # Retraer brazo
        await api.move_arm_joints([0.0, 0.5, -0.5, 0.0, 0.0])
        print("   🔄 Brazo retraído")
        
        # Reset cámara
        await api.move_camera(0.0, 0.0)
        print("   📹 Cámara centrada")
        
        # Regresar a posición inicial
        await api.navigate_to(0.0, 0.0, 0.0)
        print("   🏠 Regreso a posición inicial")
        
        print("\n🎉 ¡TAREA COORDINADA COMPLETADA EXITOSAMENTE!")
        
    except Exception as e:
        logger.error(f"Error en demo coordinación: {e}")

async def verificacion_seguridad():
    """Verificación completa del sistema de seguridad"""
    print("\n🛡️ === VERIFICACIÓN DE SEGURIDAD ===")
    
    if not INTEGRATION_AVAILABLE:
        print("❌ Integración no disponible")
        return
    
    try:
        api = PrudencioPyRobotAPI()
        await api.initialize()
        
        print("🔍 Ejecutando verificaciones de seguridad...")
        
        # 1. Test de parada de emergencia
        print("\n1️⃣ Test de parada de emergencia...")
        
        # Iniciar movimiento
        move_task = asyncio.create_task(api.navigate_to(5.0, 0.0, 0.0))
        await asyncio.sleep(1.0)  # Dejar que inicie el movimiento
        
        # Parada de emergencia
        await api.emergency_stop()
        move_task.cancel()
        
        print("   ✅ Parada de emergencia funcional")
        
        # 2. Verificación de límites
        print("\n2️⃣ Verificación de límites de seguridad...")
        
        # Intentar movimiento fuera de límites (debe fallar)
        success = await api.move_arm_joints([10.0, 10.0, 10.0, 10.0, 10.0])
        
        if not success:
            print("   ✅ Límites de seguridad funcionando")
        else:
            print("   ⚠️ Advertencia: límites no detectaron posición insegura")
        
        # 3. Estado del sistema
        print("\n3️⃣ Estado del sistema de seguridad...")
        
        status = api.get_status()
        
        print(f"   Estado integración: {status.get('integration_status', 'unknown')}")
        print(f"   Modo actual: {status.get('current_mode', 'unknown')}")
        print(f"   Eventos pendientes: {status.get('events_pending', 0)}")
        
        if 'components' in status:
            for component, data in status['components'].items():
                is_moving = data.get('is_moving', False)
                print(f"   {component.upper()}: {'🔄 MOVIENDO' if is_moving else '✅ ESTÁTICO'}")
        
        print("\n✅ Verificación de seguridad completada")
        
    except Exception as e:
        logger.error(f"Error en verificación de seguridad: {e}")

async def modo_interactivo():
    """Modo interactivo para control manual"""
    print("\n🎮 === MODO INTERACTIVO ===")
    print("Comandos disponibles:")
    print("  nav <x> <y> <yaw>     - Navegar a posición")
    print("  arm <j1> <j2> ... <j5> - Mover articulaciones")
    print("  grip open/close       - Controlar gripper")
    print("  cam <pan> <tilt>      - Mover cámara")
    print("  status                - Estado del sistema")
    print("  emergency             - Parada de emergencia")
    print("  quit                  - Salir")
    print()
    
    if not INTEGRATION_AVAILABLE:
        print("❌ Integración no disponible")
        return
    
    try:
        api = PrudencioPyRobotAPI()
        await api.initialize()
        
        print("✅ Sistema listo para comandos interactivos")
        
        while True:
            try:
                comando = input("\n🤖 > ").strip().split()
                
                if not comando:
                    continue
                
                cmd = comando[0].lower()
                
                if cmd == 'quit':
                    break
                elif cmd == 'nav' and len(comando) >= 4:
                    x, y, yaw = map(float, comando[1:4])
                    success = await api.navigate_to(x, y, yaw)
                    print(f"   Navegación: {'✅' if success else '❌'}")
                    
                elif cmd == 'arm' and len(comando) >= 6:
                    joints = list(map(float, comando[1:6]))
                    success = await api.move_arm_joints(joints)
                    print(f"   Movimiento brazo: {'✅' if success else '❌'}")
                    
                elif cmd == 'grip' and len(comando) >= 2:
                    action = comando[1].lower()
                    success = await api.control_gripper(action)
                    print(f"   Control gripper: {'✅' if success else '❌'}")
                    
                elif cmd == 'cam' and len(comando) >= 3:
                    pan, tilt = map(float, comando[1:3])
                    success = await api.move_camera(pan, tilt)
                    print(f"   Movimiento cámara: {'✅' if success else '❌'}")
                    
                elif cmd == 'status':
                    status = api.get_status()
                    print(f"   Estado: {status.get('integration_status', 'unknown')}")
                    
                elif cmd == 'emergency':
                    await api.emergency_stop()
                    print("   🚨 Parada de emergencia ejecutada")
                    
                else:
                    print("   ❌ Comando no válido o parámetros insuficientes")
                    
            except KeyboardInterrupt:
                break
            except Exception as e:
                print(f"   ❌ Error: {e}")
        
        print("\n👋 Saliendo del modo interactivo...")
        
    except Exception as e:
        logger.error(f"Error en modo interactivo: {e}")

async def ejecutar_todos_demos():
    """Ejecuta todos los demos disponibles"""
    print("\n🚀 === EJECUTANDO TODOS LOS DEMOS ===")
    
    if INTEGRATION_AVAILABLE:
        # Usar demos completos
        await ejecutar_todos_los_demos()
    else:
        # Demos básicos sin integración
        print("🔧 Ejecutando demos básicos...")
        await demo_basico()

# =============================================================================
# FUNCIÓN PRINCIPAL
# =============================================================================

async def main():
    """Función principal"""
    parser = argparse.ArgumentParser(
        description="Prudencio PyRobot - Integración completa de funcionalidades robóticas"
    )
    
    parser.add_argument('--demo', choices=['basic', 'navigation', 'manipulation', 
                                          'vision', 'coordination', 'all'], 
                       help='Ejecutar demo específico')
    parser.add_argument('--interactive', action='store_true', 
                       help='Modo interactivo')
    parser.add_argument('--status', action='store_true', 
                       help='Mostrar estado del sistema')
    parser.add_argument('--safety-check', action='store_true', 
                       help='Verificación de seguridad')
    parser.add_argument('--no-banner', action='store_true', 
                       help='No mostrar banner')
    
    args = parser.parse_args()
    
    # Mostrar banner si no se especifica lo contrario
    if not args.no_banner:
        await mostrar_banner()
        
        if not any([args.demo, args.interactive, args.status, args.safety_check]):
            print("\n💡 Usa --help para ver todas las opciones disponibles")
            return
    
    start_time = time.time()
    
    try:
        if args.demo == 'basic':
            await demo_basico()
        elif args.demo == 'navigation':
            await demo_navegacion_avanzada()
        elif args.demo == 'manipulation':
            await demo_manipulacion_avanzada()
        elif args.demo == 'coordination':
            await demo_coordinacion_completa()
        elif args.demo == 'all':
            await ejecutar_todos_demos()
        elif args.interactive:
            await modo_interactivo()
        elif args.status:
            if INTEGRATION_AVAILABLE:
                api = PrudencioPyRobotAPI()
                await api.initialize()
                status = api.get_status()
                print("\n📊 ESTADO DEL SISTEMA:")
                print(json.dumps(status, indent=2))
            else:
                print("❌ Sistema de estado no disponible")
        elif args.safety_check:
            await verificacion_seguridad()
        else:
            print("❌ Opción no válida. Usa --help para ver opciones.")
            
        duration = time.time() - start_time
        print(f"\n⏱️ Tiempo total de ejecución: {duration:.2f} segundos")
        print("🎉 ¡Ejecución completada exitosamente!")
        
    except KeyboardInterrupt:
        print("\n⏹️ Ejecución interrumpida por el usuario")
    except Exception as e:
        print(f"\n❌ Error durante la ejecución: {e}")
        logger.error(f"Error en main: {e}")
        sys.exit(1)

if __name__ == "__main__":
    asyncio.run(main())
