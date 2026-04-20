#!/usr/bin/env python3
"""
DEMO COMPLETO - PRUDENCIO ROBOT INTEGRACIÓN AVANZADA
====================================================

Script de demostración que muestra todas las capacidades integradas
de MediaPipe y CARLA en el proyecto Prudencio.

AUTOR: YoyobubuXD (Yael Elihu Pozos Castillo)
FECHA: Agosto 2025

USO:
    python demo_integration.py [--mode MODE] [--duration SECONDS]

MODOS DISPONIBLES:
    - vision: Solo demostración de visión avanzada
    - simulation: Solo demostración de simulación CARLA
    - navigation: Demostración de navegación avanzada
    - gestures: Demostración de control gestual
    - full: Demostración completa (por defecto)
"""

import asyncio
import argparse
import logging
import time
import cv2
import signal
import sys
from typing import Optional

# Configurar logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Importar sistema integrado
try:
    from backend.integration_advanced import (
        PrudencioAdvancedIntegration,
        IntegrationConfig,
        IntegrationMode,
        AdvancedCapability,
        create_default_integration,
        create_simulation_only_integration,
        create_development_integration
    )
    INTEGRATION_AVAILABLE = True
except ImportError as e:
    INTEGRATION_AVAILABLE = False
    logger.error(f"Sistema de integración no disponible: {e}")

class DemoRunner:
    """Ejecutor de demostraciones del sistema integrado"""
    
    def __init__(self):
        self.integration: Optional[PrudencioAdvancedIntegration] = None
        self.running = False
        self.demo_start_time = 0.0
        
        # Configurar manejo de señales
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)
    
    def _signal_handler(self, signum, frame):
        """Maneja señales para cierre limpio"""
        logger.info("Señal de cierre recibida, deteniendo demo...")
        self.running = False
    
    async def run_vision_demo(self, duration: int = 30):
        """
        Demostración de capacidades de visión avanzada
        
        Args:
            duration: Duración en segundos
        """
        logger.info("=== DEMO: VISIÓN AVANZADA ===")
        
        try:
            # Configuración solo visión
            config = IntegrationConfig(
                mode=IntegrationMode.REAL_ONLY,
                enabled_capabilities=[
                    AdvancedCapability.MEDIAPIPE_VISION,
                    AdvancedCapability.GESTURE_CONTROL
                ],
                enable_face_detection=True,
                enable_hand_tracking=True,
                enable_pose_estimation=True,
                enable_gesture_recognition=True
            )
            
            self.integration = PrudencioAdvancedIntegration(config)
            
            # Callbacks para mostrar detecciones
            async def on_vision_processed(event_data):
                if event_data['faces']:
                    print("👤 Cara detectada")
                if event_data['hands']:
                    print("✋ Manos detectadas")
                if event_data['gesture'] != 'unknown':
                    print(f"🎯 Gesto: {event_data['gesture']}")
                if event_data['scene_description']:
                    print(f"🔍 Escena: {event_data['scene_description']}")
            
            self.integration.register_event_callback('vision_processed', on_vision_processed)
            
            # Inicializar e iniciar
            if await self.integration.initialize():
                await self._run_timed_demo(duration, "procesando visión avanzada...")
            else:
                logger.error("Error inicializando demo de visión")
                
        except Exception as e:
            logger.error(f"Error en demo de visión: {e}")
        finally:
            await self._cleanup()
    
    async def run_simulation_demo(self, duration: int = 60):
        """
        Demostración de simulación CARLA
        
        Args:
            duration: Duración en segundos
        """
        logger.info("=== DEMO: SIMULACIÓN CARLA ===")
        
        try:
            self.integration = create_simulation_only_integration()
            
            # Callbacks para eventos de simulación
            async def on_collision(event_data):
                print(f"💥 COLISIÓN detectada! Intensidad: {event_data['intensity']}")
            
            async def on_waypoint_reached(event_data):
                print(f"🎯 Waypoint alcanzado: {event_data['position']}")
            
            self.integration.register_event_callback('collision_detected', on_collision)
            self.integration.register_event_callback('waypoint_reached', on_waypoint_reached)
            
            # Inicializar
            if await self.integration.initialize():
                print("🏁 Robot virtual generado en CARLA")
                
                # Añadir algunos waypoints para navegación
                await self.integration.add_navigation_goal((20.0, 0.0, 0.0))
                await self.integration.add_navigation_goal((20.0, 20.0, 0.0))
                await self.integration.add_navigation_goal((0.0, 20.0, 0.0))
                await self.integration.add_navigation_goal((0.0, 0.0, 0.0))
                
                print("📍 Objetivos de navegación configurados")
                
                await self._run_timed_demo(duration, "navegando en simulación CARLA...")
            else:
                logger.error("Error inicializando simulación CARLA")
                
        except Exception as e:
            logger.error(f"Error en demo de simulación: {e}")
        finally:
            await self._cleanup()
    
    async def run_navigation_demo(self, duration: int = 45):
        """
        Demostración de navegación avanzada
        
        Args:
            duration: Duración en segundos
        """
        logger.info("=== DEMO: NAVEGACIÓN AVANZADA ===")
        
        try:
            config = IntegrationConfig(
                mode=IntegrationMode.HYBRID,
                enabled_capabilities=[
                    AdvancedCapability.ADVANCED_NAVIGATION,
                    AdvancedCapability.OBSTACLE_AVOIDANCE,
                    AdvancedCapability.SLAM_MAPPING
                ]
            )
            
            self.integration = PrudencioAdvancedIntegration(config)
            
            # Callbacks para navegación
            async def on_navigation_state_change(event_data):
                print(f"🧭 Estado navegación: {event_data['old_state']} → {event_data['new_state']}")
            
            self.integration.register_event_callback('navigation_state_changed', on_navigation_state_change)
            
            if await self.integration.initialize():
                # Crear ruta cuadrada
                points = [
                    (5.0, 0.0, 0.0),   # Adelante
                    (5.0, 5.0, 0.0),   # Derecha
                    (0.0, 5.0, 0.0),   # Atrás
                    (0.0, 0.0, 0.0)    # Origen
                ]
                
                for i, point in enumerate(points):
                    await self.integration.add_navigation_goal(point)
                    print(f"📍 Objetivo {i+1}: {point}")
                
                await self._run_timed_demo(duration, "ejecutando navegación avanzada...")
            else:
                logger.error("Error inicializando navegación")
                
        except Exception as e:
            logger.error(f"Error en demo de navegación: {e}")
        finally:
            await self._cleanup()
    
    async def run_gesture_demo(self, duration: int = 60):
        """
        Demostración de control gestual
        
        Args:
            duration: Duración en segundos
        """
        logger.info("=== DEMO: CONTROL GESTUAL ===")
        
        print("""
        🎮 CONTROLES GESTUALES DISPONIBLES:
        
        ✋ STOP          - Detener robot
        👆 FORWARD       - Avanzar
        👇 BACKWARD      - Retroceder  
        👈 LEFT          - Girar izquierda
        👉 RIGHT         - Girar derecha
        🤝 FOLLOW_ME     - Seguir persona
        📸 TAKE_PHOTO    - Tomar foto
        👍 THUMBS_UP     - Confirmar comando
        
        ¡Muestra estos gestos a la cámara para controlar el robot!
        """)
        
        try:
            config = IntegrationConfig(
                mode=IntegrationMode.REAL_ONLY,
                enabled_capabilities=[
                    AdvancedCapability.MEDIAPIPE_VISION,
                    AdvancedCapability.GESTURE_CONTROL,
                    AdvancedCapability.PERSON_FOLLOWING
                ],
                enable_gesture_recognition=True,
                enable_gesture_control=True
            )
            
            self.integration = PrudencioAdvancedIntegration(config)
            
            # Callbacks para gestos
            async def on_gesture_executed(event_data):
                gesture = event_data.get('gesture', 'unknown')
                if gesture != 'unknown':
                    print(f"🎯 EJECUTANDO: {gesture}")
                    
                    # Feedback específico por gesto
                    feedback = {
                        'stop': '🛑 Robot detenido',
                        'forward': '⬆️ Avanzando',
                        'backward': '⬇️ Retrocediendo', 
                        'left': '⬅️ Girando izquierda',
                        'right': '➡️ Girando derecha',
                        'follow_me': '🚶 Modo seguimiento activado',
                        'take_photo': '📸 ¡Foto tomada!',
                        'thumbs_up': '👍 ¡Comando confirmado!'
                    }
                    
                    if gesture in feedback:
                        print(f"   {feedback[gesture]}")
            
            self.integration.register_event_callback('vision_processed', on_gesture_executed)
            
            if await self.integration.initialize():
                await self._run_timed_demo(duration, "esperando gestos...")
            else:
                logger.error("Error inicializando control gestual")
                
        except Exception as e:
            logger.error(f"Error en demo gestual: {e}")
        finally:
            await self._cleanup()
    
    async def run_full_demo(self, duration: int = 120):
        """
        Demostración completa con todas las capacidades
        
        Args:
            duration: Duración en segundos
        """
        logger.info("=== DEMO: INTEGRACIÓN COMPLETA ===")
        
        try:
            # Usar configuración de desarrollo con todo habilitado
            self.integration = create_development_integration()
            
            # Registrar todos los callbacks
            async def on_any_event(event_data):
                print(f"📢 Evento: {event_data}")
            
            # Eventos específicos
            events = [
                'vision_processed', 'collision_detected', 
                'waypoint_reached', 'navigation_state_changed'
            ]
            
            for event in events:
                self.integration.register_event_callback(event, on_any_event)
            
            if await self.integration.initialize():
                print("🚀 Sistema completo inicializado!")
                print("   ✅ Visión avanzada activa")
                print("   ✅ Simulación CARLA activa")
                print("   ✅ Navegación avanzada activa")
                print("   ✅ Control gestual activo")
                print("   ✅ Seguimiento de personas activo")
                
                # Configurar navegación inicial
                await self.integration.add_navigation_goal((10.0, 0.0, 0.0))
                await self.integration.add_navigation_goal((10.0, 10.0, 0.0))
                
                await self._run_timed_demo(duration, "ejecutando demostración completa...")
            else:
                logger.error("Error inicializando demo completo")
                
        except Exception as e:
            logger.error(f"Error en demo completo: {e}")
        finally:
            await self._cleanup()
    
    async def _run_timed_demo(self, duration: int, description: str):
        """Ejecuta demo por tiempo limitado con estadísticas"""
        self.demo_start_time = time.time()
        self.running = True
        
        # Crear tarea del sistema
        system_task = asyncio.create_task(self.integration.start_system())
        
        print(f"🎬 Iniciando demo: {description}")
        print(f"⏱️ Duración: {duration} segundos")
        print("   (Ctrl+C para detener antes)")
        
        # Monitoreo cada 5 segundos
        last_stats_time = 0
        
        while self.running and (time.time() - self.demo_start_time) < duration:
            current_time = time.time()
            
            # Mostrar estadísticas cada 5 segundos
            if current_time - last_stats_time >= 5.0:
                if self.integration:
                    stats = self.integration.get_system_stats()
                    elapsed = current_time - self.demo_start_time
                    remaining = max(0, duration - elapsed)
                    
                    print(f"📊 [{elapsed:.0f}s] FPS: {stats['fps']:.1f} | "
                          f"Frames: {stats['frames_processed']} | "
                          f"Comandos: {stats['commands_executed']} | "
                          f"Restante: {remaining:.0f}s")
                
                last_stats_time = current_time
            
            await asyncio.sleep(1.0)
        
        # Detener sistema
        if self.integration:
            await self.integration.stop_system()
        
        # Cancelar tarea
        system_task.cancel()
        try:
            await system_task
        except asyncio.CancelledError:
            pass
        
        print("✅ Demo completado")
    
    async def _cleanup(self):
        """Limpia recursos del demo"""
        if self.integration:
            try:
                await self.integration.stop_system()
            except Exception as e:
                logger.error(f"Error en cleanup: {e}")
            finally:
                self.integration = None

async def main():
    """Función principal del demo"""
    parser = argparse.ArgumentParser(
        description="Demo de integración avanzada Prudencio Robot"
    )
    parser.add_argument(
        '--mode', 
        choices=['vision', 'simulation', 'navigation', 'gestures', 'full'],
        default='full',
        help='Modo de demostración'
    )
    parser.add_argument(
        '--duration', 
        type=int, 
        default=60,
        help='Duración del demo en segundos'
    )
    
    args = parser.parse_args()
    
    if not INTEGRATION_AVAILABLE:
        print("❌ Sistema de integración no disponible")
        print("   Verifica que los módulos estén instalados correctamente")
        return 1
    
    print("🤖 PRUDENCIO ROBOT - DEMO INTEGRACIÓN AVANZADA")
    print("=" * 50)
    print(f"Modo: {args.mode}")
    print(f"Duración: {args.duration} segundos")
    print("=" * 50)
    
    demo = DemoRunner()
    
    try:
        if args.mode == 'vision':
            await demo.run_vision_demo(args.duration)
        elif args.mode == 'simulation':
            await demo.run_simulation_demo(args.duration)
        elif args.mode == 'navigation':
            await demo.run_navigation_demo(args.duration)
        elif args.mode == 'gestures':
            await demo.run_gesture_demo(args.duration)
        elif args.mode == 'full':
            await demo.run_full_demo(args.duration)
        
        print("\n🎉 ¡Demo completado exitosamente!")
        return 0
        
    except KeyboardInterrupt:
        print("\n⏹️ Demo interrumpido por usuario")
        return 0
    except Exception as e:
        logger.error(f"Error en demo: {e}")
        return 1

if __name__ == "__main__":
    try:
        exit_code = asyncio.run(main())
        sys.exit(exit_code)
    except Exception as e:
        logger.error(f"Error crítico: {e}")
        sys.exit(1)
