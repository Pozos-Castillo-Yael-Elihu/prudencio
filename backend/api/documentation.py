"""
Documentación OpenAPI mejorada para el proyecto Prudencio.
Define esquemas, ejemplos y descripciones detalladas para la API.
"""

from fastapi import FastAPI, APIRouter
from fastapi.openapi.utils import get_openapi
from typing import Dict, Any

def custom_openapi_schema(app: FastAPI) -> Dict[str, Any]:
    """
    Genera un esquema OpenAPI personalizado con documentación mejorada.
    """
    if app.openapi_schema:
        return app.openapi_schema
    
    openapi_schema = get_openapi(
        title="Prudencio Robot API",
        version="2.0.0",
        description="""
        ## API del Sistema Robótico Prudencio
        
        Esta API proporciona control completo sobre el robot autónomo Prudencio,
        incluyendo navegación, sensores, IA, y gestión de flota.
        
        ### Características Principales
        
        - 🤖 **Control de Robot**: Movimiento, sensores, actuadores
        - 🧠 **Inteligencia Artificial**: Visión, detección de objetos, emociones
        - 🚗 **Navegación Autónoma**: Planificación de rutas, evasión de obstáculos
        - 👥 **Gestión de Flota**: Coordinación de múltiples robots
        - 🔐 **Seguridad**: Autenticación JWT, autorización por roles
        - 📊 **Monitoreo**: Métricas en tiempo real, logs, alertas
        - 🌐 **Integración**: Webhooks, MQTT, WebSocket
        
        ### Autenticación
        
        La API utiliza JWT (JSON Web Tokens) para autenticación. 
        Incluye el token en el header `Authorization: Bearer <token>`.
        
        ### Rate Limiting
        
        - **Público**: 100 requests/minuto
        - **Autenticado**: 1000 requests/minuto
        - **Admin**: Sin límite
        
        ### WebSocket
        
        Para datos en tiempo real, conecta al endpoint WebSocket:
        `ws://localhost:8000/ws`
        
        ### Códigos de Error Comunes
        
        - `400`: Bad Request - Parámetros inválidos
        - `401`: Unauthorized - Token faltante o inválido
        - `403`: Forbidden - Permisos insuficientes
        - `404`: Not Found - Recurso no encontrado
        - `422`: Validation Error - Error de validación de datos
        - `500`: Internal Server Error - Error interno del servidor
        """,
        routes=app.routes,
        contact={
            "name": "Equipo Prudencio",
            "email": "soporte@prudencio.dev",
            "url": "https://prudencio.dev"
        },
        license_info={
            "name": "MIT License",
            "url": "https://opensource.org/licenses/MIT"
        }
    )
    
    # Añadir información adicional de servidores
    openapi_schema["servers"] = [
        {
            "url": "http://localhost:8000",
            "description": "Servidor de desarrollo local"
        },
        {
            "url": "https://api.prudencio.dev",
            "description": "Servidor de producción"
        }
    ]
    
    # Añadir tags personalizados
    openapi_schema["tags"] = [
        {
            "name": "robot",
            "description": "Control básico del robot (movimiento, sensores)"
        },
        {
            "name": "navigation",
            "description": "Navegación autónoma y planificación de rutas"
        },
        {
            "name": "ai",
            "description": "Funciones de inteligencia artificial"
        },
        {
            "name": "fleet",
            "description": "Gestión de flota de robots"
        },
        {
            "name": "auth",
            "description": "Autenticación y autorización"
        },
        {
            "name": "users",
            "description": "Gestión de usuarios"
        },
        {
            "name": "system",
            "description": "Estado del sistema y configuración"
        },
        {
            "name": "webhooks",
            "description": "Gestión de webhooks para integraciones"
        },
        {
            "name": "notifications",
            "description": "Sistema de notificaciones"
        },
        {
            "name": "cloud",
            "description": "Integración con servicios en la nube"
        }
    ]
    
    # Añadir ejemplos de schemas
    openapi_schema["components"]["examples"] = {
        "RobotMoveCommand": {
            "summary": "Comando de movimiento básico",
            "value": {
                "direction": "forward",
                "speed": 50,
                "duration": 2.0
            }
        },
        "AIDetectionResult": {
            "summary": "Resultado de detección de IA",
            "value": {
                "objects": [
                    {
                        "label": "person",
                        "confidence": 0.95,
                        "bbox": [100, 150, 200, 300]
                    }
                ],
                "timestamp": "2024-01-15T10:30:00Z"
            }
        },
        "TaskCreation": {
            "summary": "Creación de tarea para la flota",
            "value": {
                "type": "patrol",
                "description": "Patrullar área designada",
                "priority": 5,
                "parameters": {
                    "area": "warehouse_section_a",
                    "duration": 3600
                },
                "required_capabilities": ["navigation", "obstacle_avoidance"]
            }
        }
    }
    
    # Añadir esquemas de seguridad
    openapi_schema["components"]["securitySchemes"] = {
        "BearerAuth": {
            "type": "http",
            "scheme": "bearer",
            "bearerFormat": "JWT",
            "description": "JWT token obtenido del endpoint /auth/login"
        },
        "ApiKeyAuth": {
            "type": "apiKey",
            "in": "header",
            "name": "X-API-Key",
            "description": "API Key para acceso programático"
        }
    }
    
    app.openapi_schema = openapi_schema
    return app.openapi_schema

# Ejemplos de respuesta para diferentes endpoints
API_EXAMPLES = {
    "robot_status": {
        "summary": "Estado actual del robot",
        "value": {
            "id": "robot-001",
            "name": "Prudencio",
            "status": "active",
            "location": {"x": 10.5, "y": 20.3, "z": 0.0},
            "battery_level": 85.5,
            "sensors": {
                "ultrasonic": {"distance": 45.2, "unit": "cm"},
                "camera": {"active": True, "resolution": "1080p"},
                "imu": {"pitch": 0.1, "roll": -0.2, "yaw": 90.5}
            },
            "last_update": "2024-01-15T10:30:00Z"
        }
    },
    "system_health": {
        "summary": "Estado de salud del sistema",
        "value": {
            "overall_status": "healthy",
            "components": {
                "api": {"status": "healthy", "response_time": 15},
                "database": {"status": "healthy", "connections": 5},
                "mqtt": {"status": "healthy", "connected": True},
                "ai_models": {"status": "healthy", "loaded": 3}
            },
            "uptime": 86400,
            "memory_usage": 45.6,
            "cpu_usage": 23.1,
            "timestamp": "2024-01-15T10:30:00Z"
        }
    },
    "error_response": {
        "summary": "Respuesta de error estándar",
        "value": {
            "status": "error",
            "message": "Comando de robot inválido",
            "error_code": "INVALID_COMMAND",
            "details": {
                "field": "direction",
                "issue": "Debe ser uno de: forward, backward, left, right, stop"
            },
            "timestamp": "2024-01-15T10:30:00Z",
            "request_id": "req-123456"
        }
    }
}

# Documentación adicional para endpoints específicos
ENDPOINT_DOCS = {
    "/robot/move": {
        "summary": "Mover el robot",
        "description": """
        Envía un comando de movimiento al robot.
        
        **Parámetros:**
        - `direction`: Dirección del movimiento (forward, backward, left, right, stop)
        - `speed`: Velocidad de 0-100 (porcentaje)
        - `duration`: Duración del movimiento en segundos (opcional)
        
        **Ejemplo de uso:**
        ```python
        import requests
        
        response = requests.post('http://localhost:8000/robot/move', json={
            'direction': 'forward',
            'speed': 50,
            'duration': 2.0
        })
        ```
        """,
        "responses": {
            200: {
                "description": "Comando ejecutado exitosamente",
                "content": {
                    "application/json": {
                        "example": {
                            "status": "success",
                            "message": "Robot moviendo hacia adelante",
                            "command_id": "cmd-123456"
                        }
                    }
                }
            }
        }
    },
    "/ai/detect": {
        "summary": "Detección de objetos con IA",
        "description": """
        Ejecuta detección de objetos en la imagen actual de la cámara.
        
        **Funcionalidades:**
        - Detección de objetos múltiples
        - Reconocimiento facial
        - Detección de emociones
        - Estimación de pose
        
        **Modelos disponibles:**
        - `yolo`: Detección general de objetos
        - `face`: Reconocimiento facial
        - `emotion`: Detección de emociones
        - `pose`: Estimación de pose corporal
        """,
        "responses": {
            200: {
                "description": "Detección completada",
                "content": {
                    "application/json": {
                        "example": API_EXAMPLES["AIDetectionResult"]["value"]
                    }
                }
            }
        }
    }
}

def setup_api_documentation(app: FastAPI):
    """
    Configura la documentación personalizada de la API.
    """
    app.openapi = lambda: custom_openapi_schema(app)
    
    # Configurar Swagger UI
    app.swagger_ui_parameters = {
        "deepLinking": True,
        "displayRequestDuration": True,
        "docExpansion": "list",
        "operationsSorter": "method",
        "filter": True,
        "syntaxHighlight.theme": "tomorrow-night"
    }
    
    return app
