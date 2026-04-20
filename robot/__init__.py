"""
ROBOT MODULE - PRUDENCIO HUMANOID ROBOT
=====================================

Este módulo contiene todas las funcionalidades del robot humanoide Prudencio,
incluyendo control de brazos, expresiones faciales, diálogos y movimientos.

COMPONENTES PRINCIPALES:
-----------------------
- BrazosController: Control de movimientos de brazos y gestos
- ExpresionesController: Gestión de expresiones faciales y emociones
- DialogosManager: Sistema de diálogos y conversaciones
- MovimientoCabezaController: Control de movimientos de cabeza
- SeguirMiradaController: Sistema de seguimiento visual

AUTOR: YoyobubuXD (Yael Elihu Pozos Castillo)
FECHA: Agosto 2025
VERSIÓN: 2.0
LICENCIA: MIT
"""

__version__ = "2.0.0"
__author__ = "YoyobubuXD (Yael Elihu Pozos Castillo)"
__email__ = "yael.pozos@prudencio.ai"

# Importaciones principales del módulo robot
from .brasos import BrazosController, GestureType, BrazoPosition
from .dialogos import DialogosManager, DialogoContext, EmotionalState
from .expresiones import ExpresionesController, FacialExpression, EmotionIntensity
from .movimiento_cabeza import MovimientoCabezaController, HeadMovement, HeadPosition
from .seguir_mirada import SeguirMiradaController, GazeTracker, TrackingMode

# Clases principales exportadas
__all__ = [
    # Controllers principales
    "BrazosController",
    "DialogosManager", 
    "ExpresionesController",
    "MovimientoCabezaController",
    "SeguirMiradaController",
    
    # Enums y tipos
    "GestureType",
    "BrazoPosition",
    "DialogoContext",
    "EmotionalState",
    "FacialExpression",
    "EmotionIntensity",
    "HeadMovement",
    "HeadPosition",
    "GazeTracker",
    "TrackingMode",
    
    # Funciones de utilidad
    "create_robot_instance",
    "initialize_robot_systems",
    "shutdown_robot_systems"
]

# Configuración global del robot
ROBOT_CONFIG = {
    "servo_pins": {
        "brazo_izq_hombro": 2,
        "brazo_izq_codo": 3,
        "brazo_der_hombro": 4,
        "brazo_der_codo": 5,
        "cabeza_pan": 6,
        "cabeza_tilt": 7,
        "expresion_cejas": 8,
        "expresion_ojos": 9
    },
    "movement_limits": {
        "brazo_min": 0,
        "brazo_max": 180,
        "cabeza_pan_min": -90,
        "cabeza_pan_max": 90,
        "cabeza_tilt_min": -45,
        "cabeza_tilt_max": 45
    },
    "timing": {
        "gesture_duration": 2000,  # ms
        "expression_duration": 1500,  # ms
        "head_movement_speed": 50,  # degrees/second
        "smooth_movement": True
    }
}

class PrudencioRobot:
    """
    Clase principal que integra todos los sistemas del robot Prudencio.
    
    Coordina el funcionamiento de brazos, expresiones, diálogos y movimientos
    de cabeza para crear un comportamiento coherente y natural.
    """
    
    def __init__(self):
        self.brazos = None
        self.dialogos = None
        self.expresiones = None
        self.movimiento_cabeza = None
        self.seguir_mirada = None
        self.is_initialized = False
        
    async def initialize(self):
        """Inicializa todos los sistemas del robot."""
        try:
            self.brazos = BrazosController()
            self.dialogos = DialogosManager()
            self.expresiones = ExpresionesController()
            self.movimiento_cabeza = MovimientoCabezaController()
            self.seguir_mirada = SeguirMiradaController()
            
            await self.brazos.initialize()
            await self.dialogos.initialize()
            await self.expresiones.initialize()
            await self.movimiento_cabeza.initialize()
            await self.seguir_mirada.initialize()
            
            self.is_initialized = True
            return True
            
        except Exception as e:
            print(f"Error inicializando robot: {e}")
            return False
    
    async def shutdown(self):
        """Apaga todos los sistemas del robot de forma segura."""
        if self.brazos:
            await self.brazos.shutdown()
        if self.dialogos:
            await self.dialogos.shutdown()
        if self.expresiones:
            await self.expresiones.shutdown()
        if self.movimiento_cabeza:
            await self.movimiento_cabeza.shutdown()
        if self.seguir_mirada:
            await self.seguir_mirada.shutdown()
            
        self.is_initialized = False

# Funciones de utilidad del módulo
def create_robot_instance():
    """Crea una nueva instancia del robot Prudencio."""
    return PrudencioRobot()

async def initialize_robot_systems():
    """Inicializa todos los sistemas del robot."""
    robot = create_robot_instance()
    success = await robot.initialize()
    return robot if success else None

async def shutdown_robot_systems(robot_instance):
    """Apaga todos los sistemas del robot."""
    if robot_instance and robot_instance.is_initialized:
        await robot_instance.shutdown()

# Información del módulo
def get_module_info():
    """Retorna información del módulo robot."""
    return {
        "name": "Prudencio Robot Module",
        "version": __version__,
        "author": __author__,
        "components": len(__all__),
        "config": ROBOT_CONFIG
    }