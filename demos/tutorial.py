#!/usr/bin/env python3
"""
Tutorial Completo de Prudencio
==============================

Tutorial paso a paso que enseña cómo usar todas las funcionalidades
del robot Prudencio, desde lo básico hasta funciones avanzadas.

Ejecutar: python3 demos/tutorial.py
"""

import asyncio
import json
import time
from typing import Dict, Any, List
import httpx

class PrudencioTutorial:
    """Tutorial interactivo para aprender a usar Prudencio."""
    
    def __init__(self, base_url: str = "http://localhost:8000"):
        self.base_url = base_url
        self.client = httpx.AsyncClient()
        self.current_lesson = 0
        self.completed_lessons = set()
    
    async def __aenter__(self):
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.client.aclose()
    
    def print_lesson_header(self, lesson_num: int, title: str):
        """Imprime el encabezado de una lección."""
        print(f"\n{'='*60}")
        print(f"📚 LECCIÓN {lesson_num}: {title}")
        print(f"{'='*60}")
    
    def print_step(self, step: str):
        """Imprime un paso del tutorial."""
        print(f"\n▶️ {step}")
    
    def print_code_example(self, code: str, language: str = "python"):
        """Imprime un ejemplo de código."""
        print(f"\n💻 Ejemplo de código ({language}):")
        print("```" + language)
        print(code)
        print("```")
    
    def wait_for_user(self, message: str = "Presiona Enter para continuar..."):
        """Espera a que el usuario continúe."""
        input(f"\n⏸️ {message}")
    
    async def lesson_1_introduction(self):
        """Lección 1: Introducción y configuración inicial."""
        self.print_lesson_header(1, "Introducción y Configuración Inicial")
        
        print("""
🎯 OBJETIVOS DE ESTA LECCIÓN:
• Entender qué es Prudencio
• Verificar que el sistema esté funcionando
• Conocer la estructura básica de la API

🤖 ¿QUÉ ES PRUDENCIO?
Prudencio es un robot autónomo avanzado que combina:
• Navegación inteligente
• Visión por computadora e IA
• Control remoto y local
• Gestión de flota
• Integración IoT
        """)
        
        self.wait_for_user()
        
        self.print_step("Verificando que el servidor esté activo...")
        
        try:
            response = await self.client.get(f"{self.base_url}/")
            if response.status_code == 200:
                print("✅ Servidor de Prudencio está activo!")
            else:
                print(f"⚠️ Servidor responde pero con código: {response.status_code}")
        except Exception as e:
            print(f"❌ No se puede conectar al servidor: {e}")
            print("💡 Asegúrate de ejecutar 'python backend/main.py' primero")
            return False
        
        self.print_step("Verificando estado del sistema...")
        
        try:
            response = await self.client.get(f"{self.base_url}/system/status")
            status = response.json()
            
            print(f"📊 Estado: {status.get('status', 'unknown')}")
            print(f"🔧 Componentes activos: {len(status.get('components', {}))}")
            print(f"⏱️ Tiempo activo: {status.get('uptime', 0)} segundos")
            
        except Exception as e:
            print(f"❌ Error obteniendo estado: {e}")
        
        self.print_code_example("""
# Estructura básica para interactuar con Prudencio
import httpx

async def check_status():
    async with httpx.AsyncClient() as client:
        response = await client.get("http://localhost:8000/system/status")
        return response.json()
        """)
        
        self.completed_lessons.add(1)
        self.wait_for_user("¡Lección 1 completada! Presiona Enter para continuar...")
        return True
    
    async def lesson_2_robot_basics(self):
        """Lección 2: Conceptos básicos del robot."""
        self.print_lesson_header(2, "Conceptos Básicos del Robot")
        
        print("""
🎯 OBJETIVOS:
• Entender el estado del robot
• Aprender comandos básicos de movimiento
• Leer datos de sensores

🤖 COMPONENTES DEL ROBOT:
• Motores para movimiento
• Sensores (ultrasonidos, cámara, IMU)
• Servomotores para dirección
• Sistema de alimentación (batería)
        """)
        
        self.wait_for_user()
        
        self.print_step("Obteniendo estado actual del robot...")
        
        try:
            response = await self.client.get(f"{self.base_url}/robot/status")
            status = response.json()
            
            print("📍 Estado del Robot:")
            print(json.dumps(status, indent=2, ensure_ascii=False))
            
        except Exception as e:
            print(f"❌ Error: {e}")
        
        self.print_step("Enviando comando básico de movimiento...")
        
        try:
            # Movimiento de prueba
            command = {
                "direction": "forward",
                "speed": 30,
                "duration": 1.0
            }
            
            print(f"📤 Enviando comando: {command}")
            response = await self.client.post(f"{self.base_url}/robot/move", json=command)
            result = response.json()
            
            print(f"📥 Respuesta: {result}")
            
        except Exception as e:
            print(f"❌ Error enviando comando: {e}")
        
        self.print_code_example("""
# Comandos básicos de movimiento
commands = [
    {"direction": "forward", "speed": 50, "duration": 2.0},
    {"direction": "right", "speed": 30, "duration": 1.0},
    {"direction": "backward", "speed": 40, "duration": 1.5},
    {"direction": "stop"}  # Parada inmediata
]

for cmd in commands:
    response = await client.post("/robot/move", json=cmd)
    await asyncio.sleep(cmd.get("duration", 0) + 0.5)
        """)
        
        self.completed_lessons.add(2)
        self.wait_for_user("¡Lección 2 completada!")
        return True
    
    async def lesson_3_sensors(self):
        """Lección 3: Trabajando con sensores."""
        self.print_lesson_header(3, "Trabajando con Sensores")
        
        print("""
🎯 OBJETIVOS:
• Leer datos de diferentes sensores
• Entender los tipos de datos que proporcionan
• Usar sensores para tomar decisiones

📡 TIPOS DE SENSORES:
• Ultrasonidos: Medición de distancia
• Cámara: Captura de imagen/video
• IMU: Orientación y aceleración
• Encoder: Posición de ruedas
        """)
        
        self.wait_for_user()
        
        self.print_step("Leyendo todos los sensores...")
        
        try:
            response = await self.client.get(f"{self.base_url}/robot/sensors")
            sensors = response.json()
            
            print("📊 Datos de Sensores:")
            for sensor_name, data in sensors.items():
                print(f"\n🔸 {sensor_name.upper()}:")
                if isinstance(data, dict):
                    for key, value in data.items():
                        print(f"   {key}: {value}")
                else:
                    print(f"   Valor: {data}")
                    
        except Exception as e:
            print(f"❌ Error leyendo sensores: {e}")
        
        self.print_step("Demostrando lectura continua de sensores...")
        
        print("📈 Leyendo sensores por 10 segundos...")
        start_time = time.time()
        
        while time.time() - start_time < 10:
            try:
                response = await self.client.get(f"{self.base_url}/robot/sensors")
                sensors = response.json()
                
                # Mostrar solo sensor de distancia para no saturar
                distance = sensors.get('ultrasonic', {}).get('distance', 'N/A')
                print(f"\r🎯 Distancia: {distance} cm", end='', flush=True)
                
                await asyncio.sleep(0.5)
                
            except:
                break
        
        print("\n✅ Lectura de sensores completada")
        
        self.print_code_example("""
# Función para evitar obstáculos usando sensores
async def avoid_obstacle():
    response = await client.get("/robot/sensors")
    sensors = response.json()
    
    distance = sensors.get('ultrasonic', {}).get('distance', 100)
    
    if distance < 20:  # Obstáculo a menos de 20cm
        print("🚧 Obstáculo detectado! Girando...")
        await client.post("/robot/move", json={
            "direction": "right", 
            "speed": 30, 
            "duration": 1.0
        })
    else:
        print("✅ Camino libre, avanzando...")
        await client.post("/robot/move", json={
            "direction": "forward", 
            "speed": 40, 
            "duration": 1.0
        })
        """)
        
        self.completed_lessons.add(3)
        self.wait_for_user("¡Lección 3 completada!")
        return True
    
    async def lesson_4_ai_vision(self):
        """Lección 4: Inteligencia Artificial y Visión."""
        self.print_lesson_header(4, "Inteligencia Artificial y Visión")
        
        print("""
🎯 OBJETIVOS:
• Usar la cámara para capturar imágenes
• Ejecutar detección de objetos
• Entender los resultados de IA

🧠 CAPACIDADES DE IA:
• Detección de objetos (YOLO)
• Reconocimiento facial
• Detección de emociones
• Análisis de escena
        """)
        
        self.wait_for_user()
        
        self.print_step("Capturando imagen de la cámara...")
        
        try:
            response = await self.client.get(f"{self.base_url}/robot/camera/capture")
            if response.status_code == 200:
                print("📸 Imagen capturada exitosamente")
            else:
                print(f"⚠️ Error capturando imagen: {response.status_code}")
        except Exception as e:
            print(f"❌ Error: {e}")
        
        self.print_step("Ejecutando detección de objetos...")
        
        try:
            response = await self.client.post(f"{self.base_url}/ai/detect")
            detection = response.json()
            
            print("🔍 Resultados de Detección:")
            objects = detection.get('objects', [])
            
            if objects:
                for i, obj in enumerate(objects, 1):
                    label = obj.get('label', 'desconocido')
                    confidence = obj.get('confidence', 0)
                    bbox = obj.get('bbox', [])
                    
                    print(f"   {i}. {label} (confianza: {confidence:.2f})")
                    if bbox:
                        print(f"      Posición: {bbox}")
            else:
                print("   No se detectaron objetos")
                
        except Exception as e:
            print(f"❌ Error en detección: {e}")
        
        self.print_step("Demostrando diferentes modelos de IA...")
        
        ai_models = ["objects", "faces", "emotions"]
        
        for model in ai_models:
            try:
                print(f"\n🔬 Probando modelo: {model}")
                response = await self.client.post(
                    f"{self.base_url}/ai/detect",
                    json={"model": model}
                )
                result = response.json()
                print(f"   Resultado: {result.get('message', 'Completado')}")
                
            except Exception as e:
                print(f"   ❌ Error con {model}: {e}")
        
        self.print_code_example("""
# Usando IA para navegación inteligente
async def intelligent_navigation():
    # Capturar imagen
    await client.get("/robot/camera/capture")
    
    # Detectar objetos
    response = await client.post("/ai/detect")
    detection = response.json()
    
    # Analizar resultados
    objects = detection.get('objects', [])
    
    for obj in objects:
        if obj['label'] == 'person' and obj['confidence'] > 0.8:
            print("👤 Persona detectada, deteniendo robot")
            await client.post("/robot/move", json={"direction": "stop"})
            break
        elif obj['label'] == 'obstacle':
            print("🚧 Obstáculo detectado, evadiendo")
            await client.post("/robot/move", json={"direction": "right"})
        """)
        
        self.completed_lessons.add(4)
        self.wait_for_user("¡Lección 4 completada!")
        return True
    
    async def lesson_5_fleet_management(self):
        """Lección 5: Gestión de flota."""
        self.print_lesson_header(5, "Gestión de Flota")
        
        print("""
🎯 OBJETIVOS:
• Entender el concepto de flota
• Crear y gestionar tareas
• Monitorear múltiples robots

👥 GESTIÓN DE FLOTA:
• Coordinación de múltiples robots
• Asignación automática de tareas
• Monitoreo centralizado
• Optimización de recursos
        """)
        
        self.wait_for_user()
        
        self.print_step("Verificando estado de la flota...")
        
        try:
            response = await self.client.get(f"{self.base_url}/fleet/status")
            fleet = response.json()
            
            print("🚁 Estado de la Flota:")
            print(json.dumps(fleet, indent=2, ensure_ascii=False))
            
        except Exception as e:
            print(f"❌ Error: {e}")
        
        self.print_step("Creando una tarea para la flota...")
        
        try:
            task_data = {
                "type": "inspection",
                "description": "Inspección de área designada - Tutorial",
                "priority": 7,
                "estimated_duration": 300,
                "parameters": {
                    "area": "tutorial_zone",
                    "checkpoints": ["A1", "B2", "C3"],
                    "report_interval": 60
                },
                "required_capabilities": ["navigation", "camera", "sensors"]
            }
            
            print(f"📋 Creando tarea: {task_data['description']}")
            response = await self.client.post(f"{self.base_url}/fleet/tasks", json=task_data)
            
            if response.status_code == 200:
                task = response.json()
                task_id = task.get('task_id')
                print(f"✅ Tarea creada con ID: {task_id}")
                
                # Verificar estado de la tarea
                await asyncio.sleep(2)
                response = await self.client.get(f"{self.base_url}/fleet/tasks/{task_id}")
                if response.status_code == 200:
                    task_status = response.json()
                    print(f"📊 Estado de la tarea: {task_status.get('status')}")
            else:
                print(f"❌ Error creando tarea: {response.status_code}")
                
        except Exception as e:
            print(f"❌ Error: {e}")
        
        self.print_code_example("""
# Sistema de gestión de flota avanzado
async def manage_fleet():
    # Obtener robots disponibles
    robots = await client.get("/fleet/robots")
    
    # Crear múltiples tareas
    tasks = [
        {"type": "patrol", "area": "zone_1"},
        {"type": "inspection", "area": "zone_2"},
        {"type": "delivery", "destination": "point_A"}
    ]
    
    for task_data in tasks:
        response = await client.post("/fleet/tasks", json=task_data)
        task = response.json()
        print(f"Tarea {task['task_id']} creada")
    
    # Monitorear progreso
    while True:
        fleet_status = await client.get("/fleet/status")
        active_tasks = fleet_status.json()['tasks']['active_tasks']
        
        if active_tasks == 0:
            print("Todas las tareas completadas")
            break
            
        await asyncio.sleep(10)
        """)
        
        self.completed_lessons.add(5)
        self.wait_for_user("¡Lección 5 completada!")
        return True
    
    async def lesson_6_advanced_features(self):
        """Lección 6: Funciones avanzadas."""
        self.print_lesson_header(6, "Funciones Avanzadas")
        
        print("""
🎯 OBJETIVOS:
• Configurar webhooks para integraciones
• Usar notificaciones del sistema
• Monitoreo y alertas

🚀 FUNCIONES AVANZADAS:
• Webhooks para integraciones externas
• Sistema de notificaciones
• Integración con servicios en la nube
• APIs personalizadas
        """)
        
        self.wait_for_user()
        
        self.print_step("Configurando webhook de ejemplo...")
        
        try:
            webhook_data = {
                "name": "Tutorial Webhook",
                "url": "https://httpbin.org/post",  # Servicio de prueba
                "events": ["robot.status.changed", "task.completed"],
                "secret": "tutorial_secret_123"
            }
            
            response = await self.client.post(f"{self.base_url}/webhooks", json=webhook_data)
            if response.status_code == 200:
                webhook = response.json()
                webhook_id = webhook.get('webhook_id')
                print(f"🔗 Webhook creado con ID: {webhook_id}")
                
                # Probar webhook
                test_response = await self.client.post(f"{self.base_url}/webhooks/{webhook_id}/test")
                if test_response.status_code == 200:
                    test_result = test_response.json()
                    print(f"✅ Prueba de webhook: {test_result.get('success')}")
            else:
                print(f"❌ Error creando webhook: {response.status_code}")
                
        except Exception as e:
            print(f"❌ Error: {e}")
        
        self.print_step("Enviando notificación personalizada...")
        
        try:
            notification_data = {
                "type": "info",
                "title": "Tutorial Completado",
                "message": "El usuario ha completado el tutorial de Prudencio",
                "channels": ["websocket"],
                "data": {
                    "user": "tutorial_user",
                    "completion_time": time.time()
                }
            }
            
            response = await self.client.post(f"{self.base_url}/notifications", json=notification_data)
            if response.status_code == 200:
                notification = response.json()
                print(f"📢 Notificación enviada: {notification.get('notification_id')}")
            else:
                print(f"❌ Error enviando notificación: {response.status_code}")
                
        except Exception as e:
            print(f"❌ Error: {e}")
        
        self.print_code_example("""
# Integración completa con servicios externos
async def advanced_integration():
    # Configurar webhook para Slack
    slack_webhook = {
        "name": "Slack Alerts",
        "url": "https://hooks.slack.com/your-webhook-url",
        "events": ["robot.error", "system.alert"],
        "secret": "your-secret-key"
    }
    
    await client.post("/webhooks", json=slack_webhook)
    
    # Configurar monitoreo automático
    monitoring_config = {
        "cpu_threshold": 80,
        "memory_threshold": 85,
        "battery_threshold": 20,
        "alert_channels": ["email", "slack", "webhook"]
    }
    
    await client.post("/system/monitoring", json=monitoring_config)
    
    # Subir datos a la nube
    cloud_sync = {
        "provider": "aws",
        "bucket": "prudencio-data",
        "auto_sync": True,
        "sync_interval": 3600
    }
    
    await client.post("/cloud/sync", json=cloud_sync)
        """)
        
        self.completed_lessons.add(6)
        self.wait_for_user("¡Lección 6 completada!")
        return True
    
    async def final_graduation(self):
        """Ceremonia final de graduación."""
        print(f"\n{'🎓'*20} GRADUACIÓN {'🎓'*20}")
        print("""
¡FELICITACIONES! 🎉

Has completado exitosamente el tutorial completo de Prudencio.
Ahora eres capaz de:

✅ Controlar el robot básicamente
✅ Leer y usar datos de sensores
✅ Implementar navegación inteligente con IA
✅ Gestionar flotas de robots
✅ Configurar integraciones avanzadas
✅ Monitorear y mantener el sistema

🚀 PRÓXIMOS PASOS:
• Explora la documentación completa de la API
• Experimenta con tus propias aplicaciones
• Únete a la comunidad de Prudencio
• Contribuye al proyecto open source

📚 RECURSOS ADICIONALES:
• Documentación: http://localhost:8000/docs
• Ejemplos: /demos/ directorio
• Código fuente: /backend/ y /frontend/
• Tests: /tests/ directorio

¡Que disfrutes programando con Prudencio! 🤖✨
        """)
        
        print(f"📊 RESUMEN DEL TUTORIAL:")
        print(f"   Lecciones completadas: {len(self.completed_lessons)}/6")
        print(f"   Tiempo total: Tutorial completo")
        print(f"   Estado: {'🏆 GRADUADO' if len(self.completed_lessons) >= 6 else '📚 EN PROGRESO'}")
    
    async def run_tutorial(self):
        """Ejecuta el tutorial completo."""
        print("🎓 TUTORIAL COMPLETO DE PRUDENCIO")
        print("=" * 50)
        print("""
Bienvenido al tutorial interactivo de Prudencio!

Este tutorial te guiará a través de todas las funcionalidades
del robot, desde conceptos básicos hasta funciones avanzadas.

Asegúrate de tener el servidor ejecutándose en:
http://localhost:8000
        """)
        
        self.wait_for_user("¿Estás listo para comenzar?")
        
        lessons = [
            self.lesson_1_introduction,
            self.lesson_2_robot_basics,
            self.lesson_3_sensors,
            self.lesson_4_ai_vision,
            self.lesson_5_fleet_management,
            self.lesson_6_advanced_features
        ]
        
        for i, lesson in enumerate(lessons, 1):
            try:
                success = await lesson()
                if not success:
                    print(f"❌ Error en la lección {i}. ¿Deseas continuar? (s/n)")
                    if input().lower() != 's':
                        break
            except KeyboardInterrupt:
                print("\n⏹️ Tutorial interrumpido por el usuario")
                break
            except Exception as e:
                print(f"❌ Error inesperado en lección {i}: {e}")
                self.wait_for_user("Presiona Enter para continuar o Ctrl+C para salir...")
        
        await self.final_graduation()

async def main():
    """Función principal del tutorial."""
    async with PrudencioTutorial() as tutorial:
        await tutorial.run_tutorial()

if __name__ == "__main__":
    asyncio.run(main())
