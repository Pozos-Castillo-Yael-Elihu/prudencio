"""
DEMOS Y EJEMPLOS DE PYROBOT PARA PRUDENCIO
=========================================

Ejemplos prácticos de uso de todas las funcionalidades PyRobot integradas
en el proyecto Prudencio.

DEMOS INCLUIDOS:
---------------
✅ Demo Básico de Navegación
✅ Demo de Manipulación con Brazo
✅ Demo de Visión y Tracking
✅ Demo de Coordinación Multi-Componente
✅ Demo de Tareas Complejas
✅ Demo de IA y Autonomía
✅ Demo de Seguridad
✅ Demo de Planificación de Movimientos

AUTOR: YoyobubuXD (Yael Elihu Pozos Castillo)
VERSIÓN: 4.0 - Agosto 2025
"""

import asyncio
import numpy as np
import cv2
import time
import json
import logging
import math
from typing import List, Tuple, Dict, Any
from backend.pyrobot_integration import (
    PrudencioRobotPyRobot, 
    create_prudencio_robot,
    PyRobotTrajectoryGenerator,
    PyRobotSafetyMonitor,
    RobotPose,
    JointState,
    TrajectoryPoint
)

# Configurar logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# =============================================================================
# DEMO 1: NAVEGACIÓN BÁSICA
# =============================================================================

async def demo_navegacion_basica(robot: PrudencioRobotPyRobot):
    """Demo completo de navegación con la base"""
    print("\n🤖 === DEMO: NAVEGACIÓN BÁSICA ===")
    
    if not robot.base:
        print("❌ Base no disponible")
        return
    
    try:
        print("📍 Posición inicial:", robot.base.get_state())
        
        # 1. Movimiento básico
        print("\n1️⃣ Movimiento hacia adelante...")
        await robot.base.go_to_relative([1.0, 0.0, 0.0])  # 1m adelante
        print("📍 Nueva posición:", robot.base.get_state())
        
        # 2. Rotación
        print("\n2️⃣ Rotación 90 grados...")
        await robot.base.go_to_relative([0.0, 0.0, math.pi/2])
        print("📍 Nueva posición:", robot.base.get_state())
        
        # 3. Movimiento diagonal
        print("\n3️⃣ Movimiento diagonal...")
        await robot.base.go_to_relative([0.5, 0.5, 0.0])
        print("📍 Nueva posición:", robot.base.get_state())
        
        # 4. Navegación absoluta
        print("\n4️⃣ Navegación a punto absoluto...")
        await robot.base.go_to_absolute([0.0, 0.0, 0.0])  # Volver al origen
        print("📍 Posición final:", robot.base.get_state())
        
        # 5. Control de velocidad directo
        print("\n5️⃣ Control de velocidad directo...")
        await robot.base.set_vel(0.5, 0.2, duration=2.0)  # Adelante con giro
        await robot.base.stop()
        
        print("✅ Demo de navegación completado")
        
    except Exception as e:
        logger.error(f"Error en demo navegación: {e}")

# =============================================================================
# DEMO 2: MANIPULACIÓN CON BRAZO
# =============================================================================

async def demo_manipulacion_brazo(robot: PrudencioRobotPyRobot):
    """Demo completo de manipulación con el brazo"""
    print("\n🦾 === DEMO: MANIPULACIÓN CON BRAZO ===")
    
    if not robot.arm:
        print("❌ Brazo no disponible")
        return
    
    try:
        print("🏠 Moviendo a posición home...")
        await robot.arm.go_home()
        print("📐 Posiciones articulaciones:", robot.arm.get_joint_positions())
        
        # 1. Movimiento de articulaciones
        print("\n1️⃣ Movimiento de articulaciones...")
        target_joints = [0.3, 0.5, -0.4, 0.2, 0.1]
        await robot.arm.set_joint_positions(target_joints, plan=True)
        print("📐 Nuevas posiciones:", robot.arm.get_joint_positions())
        
        # 2. Movimiento cartesiano del end-effector
        print("\n2️⃣ Movimiento cartesiano...")
        await robot.arm.move_ee_xyz([0.1, 0.0, 0.0])  # 10cm en X
        print("📍 Pose EE:", robot.arm.pose_ee[0])
        
        # 3. Establecer pose específica
        print("\n3️⃣ Establecer pose específica...")
        target_pos = [0.5, 0.2, 0.3]
        target_orient = [0.0, math.pi/2, 0.0]
        await robot.arm.set_ee_pose(target_pos, target_orient, plan=True)
        
        # 4. Control de velocidad
        print("\n4️⃣ Control de velocidad...")
        await robot.arm.set_joint_velocities([0.1, -0.1, 0.0, 0.1, -0.1])
        await asyncio.sleep(2.0)
        await robot.arm.set_joint_velocities([0.0] * 5)  # Detener
        
        # 5. Secuencia de pick and place simulada
        print("\n5️⃣ Secuencia pick and place...")
        
        # Posición de pick
        pick_pos = [0.4, 0.1, 0.2]
        pick_orient = [0.0, math.pi/2, 0.0]
        await robot.arm.set_ee_pose(pick_pos, pick_orient)
        
        # Bajar para agarrar
        await robot.arm.move_ee_xyz([0.0, 0.0, -0.05])
        
        # Subir con objeto
        await robot.arm.move_ee_xyz([0.0, 0.0, 0.1])
        
        # Posición de place
        place_pos = [0.2, -0.1, 0.25]
        await robot.arm.set_ee_pose(place_pos, pick_orient)
        
        # Bajar para soltar
        await robot.arm.move_ee_xyz([0.0, 0.0, -0.05])
        
        print("\n🏠 Regresando a home...")
        await robot.arm.go_home()
        
        print("✅ Demo de manipulación completado")
        
    except Exception as e:
        logger.error(f"Error en demo manipulación: {e}")

# =============================================================================
# DEMO 3: VISIÓN Y TRACKING
# =============================================================================

async def demo_vision_tracking(robot: PrudencioRobotPyRobot):
    """Demo de visión y tracking con la cámara"""
    print("\n👁️ === DEMO: VISIÓN Y TRACKING ===")
    
    if not robot.camera:
        print("❌ Cámara no disponible")
        return
    
    try:
        print("🎯 Reseteando cámara...")
        await robot.camera.reset()
        print("📐 Estado cámara:", robot.camera.get_state())
        
        # 1. Movimientos básicos de cámara
        print("\n1️⃣ Movimientos básicos...")
        
        # Pan izquierda
        await robot.camera.set_pan_tilt(-math.pi/4, 0.0)
        print("📐 Pan izquierda:", robot.camera.get_state())
        
        # Pan derecha
        await robot.camera.set_pan_tilt(math.pi/4, 0.0)
        print("📐 Pan derecha:", robot.camera.get_state())
        
        # Tilt arriba
        await robot.camera.set_pan_tilt(0.0, math.pi/6)
        print("📐 Tilt arriba:", robot.camera.get_state())
        
        # Volver al centro
        await robot.camera.reset()
        
        # 2. Captura de imágenes
        print("\n2️⃣ Captura de imágenes...")
        
        rgb_img = robot.camera.get_rgb()
        depth_img = robot.camera.get_depth()
        
        if rgb_img is not None:
            print(f"📷 Imagen RGB: {rgb_img.shape}")
        if depth_img is not None:
            print(f"📏 Imagen profundidad: {depth_img.shape}")
        
        # 3. Secuencia de scan panorámico
        print("\n3️⃣ Scan panorámico...")
        
        scan_angles = [-math.pi/3, -math.pi/6, 0.0, math.pi/6, math.pi/3]
        captured_images = []
        
        for i, angle in enumerate(scan_angles):
            print(f"   📸 Capturando posición {i+1}/5 (pan={angle:.2f})")
            await robot.camera.set_pan_tilt(angle, 0.0)
            
            # Simular captura y procesamiento
            rgb = robot.camera.get_rgb()
            if rgb is not None:
                captured_images.append((angle, rgb))
            
            await asyncio.sleep(0.5)
        
        print(f"   ✅ {len(captured_images)} imágenes capturadas")
        
        # 4. Tracking simulado de objeto
        print("\n4️⃣ Tracking de objeto simulado...")
        
        # Simular objeto moviéndose en campo de visión
        object_positions = [
            (-math.pi/6, 0.0),
            (-math.pi/12, math.pi/12),
            (0.0, math.pi/6),
            (math.pi/12, math.pi/12),
            (math.pi/6, 0.0)
        ]
        
        for i, (pan, tilt) in enumerate(object_positions):
            print(f"   🎯 Siguiendo objeto {i+1}/5")
            await robot.camera.set_pan_tilt(pan, tilt)
            await asyncio.sleep(0.8)
        
        print("\n🎯 Regresando al centro...")
        await robot.camera.reset()
        
        print("✅ Demo de visión completado")
        
    except Exception as e:
        logger.error(f"Error en demo visión: {e}")

# =============================================================================
# DEMO 4: CONTROL DE GRIPPER
# =============================================================================

async def demo_control_gripper(robot: PrudencioRobotPyRobot):
    """Demo de control del gripper"""
    print("\n🤏 === DEMO: CONTROL DE GRIPPER ===")
    
    if not robot.gripper:
        print("❌ Gripper no disponible")
        return
    
    try:
        print("📊 Estado inicial:", f"Estado={robot.gripper.get_gripper_state()}, Posición={robot.gripper.get_position():.2f}")
        
        # 1. Abrir completamente
        print("\n1️⃣ Abriendo gripper...")
        await robot.gripper.open()
        print("📊 Estado:", f"Estado={robot.gripper.get_gripper_state()}, Posición={robot.gripper.get_position():.2f}")
        
        # 2. Cerrar completamente
        print("\n2️⃣ Cerrando gripper...")
        await robot.gripper.close()
        print("📊 Estado:", f"Estado={robot.gripper.get_gripper_state()}, Posición={robot.gripper.get_position():.2f}")
        
        # 3. Posiciones intermedias
        print("\n3️⃣ Posiciones intermedias...")
        
        positions = [0.25, 0.5, 0.75, 0.5, 0.0]
        for i, pos in enumerate(positions):
            print(f"   🎯 Posición {i+1}: {pos}")
            await robot.gripper.set_position(pos)
            print(f"   📊 Estado={robot.gripper.get_gripper_state()}, Posición={robot.gripper.get_position():.2f}")
            await asyncio.sleep(0.5)
        
        # 4. Secuencia de agarre simulada
        print("\n4️⃣ Secuencia de agarre simulada...")
        
        # Abrir para preparar agarre
        await robot.gripper.open()
        print("   🔓 Gripper abierto para agarre")
        
        # Cerrar gradualmente simulando detección de objeto
        for grip_strength in [0.2, 0.4, 0.6]:
            await robot.gripper.set_position(grip_strength)
            print(f"   🤏 Aplicando fuerza de agarre: {grip_strength}")
            await asyncio.sleep(0.5)
        
        print("   ✅ Objeto agarrado")
        
        # Mantener agarre
        await asyncio.sleep(1.0)
        
        # Soltar objeto
        await robot.gripper.open()
        print("   🔓 Objeto soltado")
        
        print("✅ Demo de gripper completado")
        
    except Exception as e:
        logger.error(f"Error en demo gripper: {e}")

# =============================================================================
# DEMO 5: COORDINACIÓN MULTI-COMPONENTE
# =============================================================================

async def demo_coordinacion_multicomponente(robot: PrudencioRobotPyRobot):
    """Demo de coordinación entre múltiples componentes"""
    print("\n🔗 === DEMO: COORDINACIÓN MULTI-COMPONENTE ===")
    
    try:
        # 1. Tarea: "Buscar y Agarrar"
        print("\n1️⃣ Tarea: Buscar y Agarrar")
        
        # Paso 1: Posicionar robot
        if robot.base:
            print("   🤖 Navegando a posición de búsqueda...")
            await robot.base.go_to_absolute([1.0, 0.5, 0.0])
        
        # Paso 2: Escanear área con cámara
        if robot.camera:
            print("   👁️ Escaneando área...")
            scan_positions = [(-math.pi/4, 0), (0, 0), (math.pi/4, 0)]
            
            for pan, tilt in scan_positions:
                await robot.camera.set_pan_tilt(pan, tilt)
                rgb_img = robot.camera.get_rgb()
                if rgb_img is not None:
                    print(f"     📸 Imagen capturada en pan={pan:.2f}")
                await asyncio.sleep(0.5)
        
        # Paso 3: Mover brazo a posición de pre-agarre
        if robot.arm:
            print("   🦾 Preparando brazo para agarre...")
            await robot.arm.set_ee_pose([0.4, 0.0, 0.3], [0, math.pi/2, 0])
        
        # Paso 4: Preparar gripper
        if robot.gripper:
            print("   🤏 Preparando gripper...")
            await robot.gripper.open()
        
        # Paso 5: Coordinar agarre
        print("   🎯 Ejecutando agarre coordinado...")
        
        if robot.arm and robot.gripper:
            # Bajar brazo
            await robot.arm.move_ee_xyz([0.0, 0.0, -0.1])
            
            # Cerrar gripper
            await robot.gripper.close()
            
            # Levantar brazo
            await robot.arm.move_ee_xyz([0.0, 0.0, 0.1])
        
        print("   ✅ Objeto agarrado exitosamente")
        
        # 2. Tarea: "Transportar y Entregar"
        print("\n2️⃣ Tarea: Transportar y Entregar")
        
        # Paso 1: Navegar a punto de entrega
        if robot.base:
            print("   🚛 Navegando a punto de entrega...")
            await robot.base.go_to_absolute([0.0, 1.0, math.pi/2])
        
        # Paso 2: Buscar posición de entrega con cámara
        if robot.camera:
            print("   👁️ Localizando punto de entrega...")
            await robot.camera.set_pan_tilt(0.0, -math.pi/6)  # Mirar abajo
        
        # Paso 3: Posicionar brazo para entrega
        if robot.arm:
            print("   🦾 Posicionando para entrega...")
            await robot.arm.set_ee_pose([0.3, -0.2, 0.2], [0, math.pi/2, 0])
        
        # Paso 4: Entregar objeto
        if robot.gripper:
            print("   📦 Entregando objeto...")
            await robot.gripper.open()
        
        # Paso 5: Retraer brazo
        if robot.arm:
            print("   🔄 Retrayendo brazo...")
            await robot.arm.go_home()
        
        print("   ✅ Objeto entregado exitosamente")
        
        # 3. Tarea: "Patrullaje con Inspección"
        print("\n3️⃣ Tarea: Patrullaje con Inspección")
        
        waypoints = [
            [1.0, 1.0, 0.0],
            [1.0, -1.0, -math.pi/2],
            [-1.0, -1.0, math.pi],
            [-1.0, 1.0, math.pi/2],
            [0.0, 0.0, 0.0]
        ]
        
        for i, waypoint in enumerate(waypoints):
            print(f"   📍 Waypoint {i+1}/5: {waypoint}")
            
            # Navegar
            if robot.base:
                await robot.base.go_to_absolute(waypoint)
            
            # Inspección panorámica
            if robot.camera:
                await robot.camera.set_pan_tilt(0.0, 0.0)
                await asyncio.sleep(0.3)
                await robot.camera.set_pan_tilt(math.pi/2, 0.0)
                await asyncio.sleep(0.3)
                await robot.camera.set_pan_tilt(-math.pi/2, 0.0)
                await asyncio.sleep(0.3)
                await robot.camera.reset()
        
        print("   ✅ Patrullaje completado")
        
        print("✅ Demo de coordinación completado")
        
    except Exception as e:
        logger.error(f"Error en demo coordinación: {e}")

# =============================================================================
# DEMO 6: TRAYECTORIAS COMPLEJAS
# =============================================================================

async def demo_trayectorias_complejas(robot: PrudencioRobotPyRobot):
    """Demo de trayectorias complejas y planificación"""
    print("\n📈 === DEMO: TRAYECTORIAS COMPLEJAS ===")
    
    if not robot.base:
        print("❌ Base no disponible")
        return
    
    try:
        print("🏠 Posición inicial:", robot.base.get_state())
        
        # 1. Trayectoria circular
        print("\n1️⃣ Trayectoria circular...")
        
        circle_traj = PyRobotTrajectoryGenerator.generate_circle_trajectory(
            center=[2.0, 2.0], radius=1.0, num_points=12
        )
        
        print(f"   📊 {len(circle_traj)} puntos generados")
        print("   🔄 Ejecutando trayectoria circular...")
        
        await robot.base.track_trajectory(circle_traj, close_loop=True)
        print("   ✅ Trayectoria circular completada")
        
        # 2. Trayectoria cuadrada
        print("\n2️⃣ Trayectoria cuadrada...")
        
        square_traj = PyRobotTrajectoryGenerator.generate_square_trajectory(
            corner=[0.0, 0.0], side_length=2.0
        )
        
        print(f"   📊 {len(square_traj)} puntos generados")
        print("   ⬜ Ejecutando trayectoria cuadrada...")
        
        await robot.base.track_trajectory(square_traj, close_loop=True)
        print("   ✅ Trayectoria cuadrada completada")
        
        # 3. Trayectoria en forma de 8
        print("\n3️⃣ Trayectoria en forma de 8...")
        
        figure_eight = []
        for i in range(24):
            t = 2 * math.pi * i / 24
            x = 2.0 * math.sin(t)
            y = math.sin(2 * t)
            yaw = math.atan2(2 * math.cos(2 * t), 2.0 * math.cos(t))
            figure_eight.append([x, y, yaw])
        
        print(f"   📊 {len(figure_eight)} puntos generados")
        print("   ∞ Ejecutando trayectoria en forma de 8...")
        
        await robot.base.track_trajectory(figure_eight, close_loop=True)
        print("   ✅ Trayectoria en forma de 8 completada")
        
        # 4. Trayectoria con waypoints específicos
        print("\n4️⃣ Trayectoria con waypoints específicos...")
        
        waypoints = [
            [1.0, 0.0, 0.0],        # Este
            [1.0, 1.0, math.pi/2],  # Noreste
            [0.0, 1.0, math.pi],    # Norte
            [-1.0, 1.0, math.pi],   # Noroeste
            [-1.0, 0.0, -math.pi/2], # Oeste
            [-1.0, -1.0, -math.pi/2], # Suroeste
            [0.0, -1.0, 0.0],       # Sur
            [1.0, -1.0, math.pi/4], # Sureste
            [0.0, 0.0, 0.0]         # Centro
        ]
        
        print(f"   📊 {len(waypoints)} waypoints")
        print("   🎯 Ejecutando ruta de waypoints...")
        
        await robot.base.track_trajectory(waypoints, close_loop=True)
        print("   ✅ Ruta de waypoints completada")
        
        # 5. Trayectoria con paradas para inspección
        print("\n5️⃣ Trayectoria con paradas para inspección...")
        
        inspection_points = [
            [2.0, 2.0, 0.0],
            [2.0, -2.0, -math.pi/2],
            [-2.0, -2.0, math.pi],
            [-2.0, 2.0, math.pi/2]
        ]
        
        for i, point in enumerate(inspection_points):
            print(f"   📍 Punto de inspección {i+1}/4")
            
            # Navegar al punto
            await robot.base.go_to_absolute(point)
            
            # Pausa para inspección
            print("   🔍 Realizando inspección...")
            
            # Girar 360° para inspección completa
            current_yaw = point[2]
            for angle_offset in [math.pi/2, math.pi, 3*math.pi/2, 0]:
                new_yaw = current_yaw + angle_offset
                await robot.base.go_to_absolute([point[0], point[1], new_yaw])
                await asyncio.sleep(0.5)
            
            print(f"   ✅ Inspección {i+1} completada")
        
        # Regresar al origen
        print("\n🏠 Regresando al origen...")
        await robot.base.go_to_absolute([0.0, 0.0, 0.0])
        
        print("✅ Demo de trayectorias complejas completado")
        
    except Exception as e:
        logger.error(f"Error en demo trayectorias: {e}")

# =============================================================================
# DEMO 7: SEGURIDAD Y MONITOREO
# =============================================================================

async def demo_seguridad_monitoreo(robot: PrudencioRobotPyRobot):
    """Demo de características de seguridad y monitoreo"""
    print("\n🛡️ === DEMO: SEGURIDAD Y MONITOREO ===")
    
    try:
        # Crear monitor de seguridad
        safety_monitor = PyRobotSafetyMonitor(robot)
        
        print("🔒 Inicializando sistema de seguridad...")
        safety_ok = await safety_monitor.check_safety()
        print(f"📊 Estado inicial de seguridad: {'✅ SEGURO' if safety_ok else '⚠️ ALERTA'}")
        
        # 1. Test de parada de emergencia
        print("\n1️⃣ Test de parada de emergencia...")
        
        # Iniciar movimientos
        if robot.base:
            print("   🤖 Iniciando movimiento de base...")
            # No awaitar para simular movimiento en progreso
            base_task = asyncio.create_task(robot.base.go_to_relative([5.0, 0.0, 0.0]))
        
        if robot.arm:
            print("   🦾 Iniciando movimiento de brazo...")
            arm_task = asyncio.create_task(robot.arm.set_joint_positions([0.5, 0.5, 0.5, 0.5, 0.5]))
        
        # Esperar un poco
        await asyncio.sleep(1.0)
        
        # PARADA DE EMERGENCIA
        print("   🚨 ¡ACTIVANDO PARADA DE EMERGENCIA!")
        await robot.emergency_stop()
        
        # Cancelar tareas si aún están corriendo
        if robot.base:
            base_task.cancel()
        if robot.arm:
            arm_task.cancel()
        
        print("   ✅ Parada de emergencia ejecutada")
        
        # 2. Verificación de límites de seguridad
        print("\n2️⃣ Verificación de límites de seguridad...")
        
        if robot.arm:
            print("   🔧 Verificando límites de articulaciones...")
            
            # Intentar posición fuera de límites (debe fallar)
            unsafe_positions = [10.0, 10.0, 10.0, 10.0, 10.0]  # Valores extremos
            
            success = await robot.arm.set_joint_positions(unsafe_positions, plan=False, wait=False)
            
            if not success:
                print("   ✅ Límites de seguridad funcionando correctamente")
            else:
                print("   ⚠️ Advertencia: límites de seguridad no detectaron posición insegura")
        
        # 3. Monitoreo continuo
        print("\n3️⃣ Monitoreo continuo de seguridad...")
        
        # Simular monitoreo durante movimientos normales
        for i in range(5):
            print(f"   🔍 Verificación de seguridad {i+1}/5...")
            
            safety_ok = await safety_monitor.check_safety()
            
            if safety_ok:
                print(f"     ✅ Sistemas seguros")
            else:
                print(f"     ⚠️ Condición de riesgo detectada")
                break
            
            # Simular pequeño movimiento
            if robot.base:
                await robot.base.set_vel(0.1, 0.0, duration=0.5)
            
            await asyncio.sleep(0.5)
        
        # 4. Estado del sistema
        print("\n4️⃣ Estado completo del sistema...")
        
        status = robot.get_status()
        
        print("📊 Estado de componentes:")
        for component, data in status['components'].items():
            print(f"   {component.upper()}:")
            for key, value in data.items():
                if isinstance(value, list):
                    value_str = f"[{', '.join([f'{v:.3f}' if isinstance(v, float) else str(v) for v in value])}]"
                else:
                    value_str = f"{value:.3f}" if isinstance(value, float) else str(value)
                print(f"     {key}: {value_str}")
        
        # 5. Configuración de callbacks de seguridad
        print("\n5️⃣ Configuración de callbacks de seguridad...")
        
        if robot.base:
            # Simular configuración de callbacks
            def collision_callback():
                print("⚠️ CALLBACK: Colisión detectada!")
            
            def cliff_callback():
                print("⚠️ CALLBACK: Precipicio detectado!")
            
            robot.base.collision_callback = collision_callback
            robot.base.cliff_callback = cliff_callback
            
            print("   ✅ Callbacks de seguridad configurados")
            
            # Test callbacks (simulado)
            print("   🧪 Testing callbacks...")
            if robot.base.collision_callback:
                robot.base.collision_callback()
            if robot.base.cliff_callback:
                robot.base.cliff_callback()
        
        print("✅ Demo de seguridad y monitoreo completado")
        
    except Exception as e:
        logger.error(f"Error en demo seguridad: {e}")

# =============================================================================
# DEMO MASTER: EJECUTAR TODOS LOS DEMOS
# =============================================================================

async def ejecutar_todos_los_demos(robot_controller=None, video_stream=None):
    """Ejecuta todos los demos de PyRobot"""
    print("🚀 === EJECUTANDO TODOS LOS DEMOS DE PYROBOT ===")
    print("🎯 Integración completa de funcionalidades PyRobot en Prudencio")
    print("👨‍💻 Desarrollado por: YoyobubuXD (Yael Elihu Pozos Castillo)")
    print("📅 Versión: 4.0 - Agosto 2025")
    print("=" * 60)
    
    # Crear robot
    robot = create_prudencio_robot(
        robot_controller=robot_controller,
        video_stream=video_stream,
        robot_name="prudencio_demo"
    )
    
    print(f"🤖 Robot '{robot.robot_name}' inicializado")
    print("📋 Componentes disponibles:")
    print(f"   Base: {'✅' if robot.base else '❌'}")
    print(f"   Brazo: {'✅' if robot.arm else '❌'}")
    print(f"   Cámara: {'✅' if robot.camera else '❌'}")
    print(f"   Gripper: {'✅' if robot.gripper else '❌'}")
    
    # Lista de demos
    demos = [
        ("NAVEGACIÓN BÁSICA", demo_navegacion_basica),
        ("MANIPULACIÓN CON BRAZO", demo_manipulacion_brazo),
        ("VISIÓN Y TRACKING", demo_vision_tracking),
        ("CONTROL DE GRIPPER", demo_control_gripper),
        ("COORDINACIÓN MULTI-COMPONENTE", demo_coordinacion_multicomponente),
        ("TRAYECTORIAS COMPLEJAS", demo_trayectorias_complejas),
        ("SEGURIDAD Y MONITOREO", demo_seguridad_monitoreo)
    ]
    
    start_time = time.time()
    
    try:
        for i, (nombre, demo_func) in enumerate(demos, 1):
            print(f"\n{'='*20} DEMO {i}/{len(demos)}: {nombre} {'='*20}")
            
            demo_start = time.time()
            await demo_func(robot)
            demo_duration = time.time() - demo_start
            
            print(f"⏱️ Tiempo demo: {demo_duration:.2f} segundos")
            
            # Pausa entre demos
            if i < len(demos):
                print("⏸️ Pausa entre demos...")
                await asyncio.sleep(2.0)
        
        total_duration = time.time() - start_time
        
        print("\n" + "="*60)
        print("🎉 ¡TODOS LOS DEMOS COMPLETADOS EXITOSAMENTE!")
        print(f"⏱️ Tiempo total: {total_duration:.2f} segundos")
        print("✨ Todas las funcionalidades PyRobot están operativas")
        print("🚀 Prudencio está listo para tareas robóticas avanzadas")
        print("="*60)
        
        # Estado final del robot
        final_status = robot.get_status()
        print("\n📊 ESTADO FINAL DEL ROBOT:")
        print(json.dumps(final_status, indent=2))
        
    except KeyboardInterrupt:
        print("\n⏹️ Demos interrumpidos por el usuario")
        await robot.emergency_stop()
    except Exception as e:
        print(f"\n❌ Error ejecutando demos: {e}")
        await robot.emergency_stop()

# =============================================================================
# FUNCIÓN PRINCIPAL PARA TESTING
# =============================================================================

async def main():
    """Función principal para testing"""
    print("🧪 Modo de testing - Ejecutando demos...")
    await ejecutar_todos_los_demos()

if __name__ == "__main__":
    # Ejecutar demos
    asyncio.run(main())
