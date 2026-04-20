"""
Robot controllers module for Prudencio.

This module contains various robot controller implementations
for different robot types and control strategies.
"""

# Module will be implemented in future versions
"""Controllers module for Prudencio robot system."""

from .movement_controller import MovementController, MovementDirection
from .camera_controller import CameraController, CameraMode

__all__ = [
    "MovementController",
    "MovementDirection", 
    "CameraController",
    "CameraMode"
]

__version__ = "1.0.0"
__all__ = []
