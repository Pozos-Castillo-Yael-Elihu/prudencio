"""Movement controller for Prudencio robot."""

import asyncio
import math
from typing import Tuple, Optional, Dict, Any
from enum import Enum
from backend.utils.logger import log_error, debug_print

class MovementDirection(Enum):
    """Movement directions."""
    FORWARD = "forward"
    BACKWARD = "backward"
    LEFT = "left"
    RIGHT = "right"
    STOP = "stop"

class MovementController:
    """Controls robot movement and navigation."""
    
    def __init__(self, robot_controller=None):
        self.robot_controller = robot_controller
        self.current_speed = 0.0
        self.current_direction = MovementDirection.STOP
        self.max_speed = 100.0
        self.min_speed = 0.0
        self.turn_speed = 50.0
        self.is_moving = False
        
    async def move_forward(self, speed: float = None, duration: float = None) -> bool:
        """Move robot forward."""
        try:
            speed = speed or self.max_speed * 0.7
            speed = max(self.min_speed, min(speed, self.max_speed))
            
            debug_print(f"Moving forward at speed {speed}")
            
            if self.robot_controller:
                await self.robot_controller.move_forward(speed)
            
            self.current_speed = speed
            self.current_direction = MovementDirection.FORWARD
            self.is_moving = True
            
            if duration:
                await asyncio.sleep(duration)
                await self.stop()
            
            return True
        except Exception as e:
            log_error(f"Failed to move forward: {e}")
            return False
    
    async def move_backward(self, speed: float = None, duration: float = None) -> bool:
        """Move robot backward."""
        try:
            speed = speed or self.max_speed * 0.5
            speed = max(self.min_speed, min(speed, self.max_speed))
            
            debug_print(f"Moving backward at speed {speed}")
            
            if self.robot_controller:
                await self.robot_controller.move_backward(speed)
            
            self.current_speed = speed
            self.current_direction = MovementDirection.BACKWARD
            self.is_moving = True
            
            if duration:
                await asyncio.sleep(duration)
                await self.stop()
            
            return True
        except Exception as e:
            log_error(f"Failed to move backward: {e}")
            return False
    
    async def turn_left(self, angle: float = None, speed: float = None) -> bool:
        """Turn robot left."""
        try:
            angle = angle or 90.0  # Default 90 degrees
            speed = speed or self.turn_speed
            
            debug_print(f"Turning left {angle} degrees at speed {speed}")
            
            if self.robot_controller:
                await self.robot_controller.turn_left(angle, speed)
            
            self.current_direction = MovementDirection.LEFT
            self.is_moving = True
            
            # Calculate turn duration (approximate)
            turn_duration = abs(angle) / 90.0  # Rough estimate
            await asyncio.sleep(turn_duration)
            await self.stop()
            
            return True
        except Exception as e:
            log_error(f"Failed to turn left: {e}")
            return False
    
    async def turn_right(self, angle: float = None, speed: float = None) -> bool:
        """Turn robot right."""
        try:
            angle = angle or 90.0  # Default 90 degrees
            speed = speed or self.turn_speed
            
            debug_print(f"Turning right {angle} degrees at speed {speed}")
            
            if self.robot_controller:
                await self.robot_controller.turn_right(angle, speed)
            
            self.current_direction = MovementDirection.RIGHT
            self.is_moving = True
            
            # Calculate turn duration (approximate)
            turn_duration = abs(angle) / 90.0  # Rough estimate
            await asyncio.sleep(turn_duration)
            await self.stop()
            
            return True
        except Exception as e:
            log_error(f"Failed to turn right: {e}")
            return False
    
    async def stop(self) -> bool:
        """Stop robot movement."""
        try:
            debug_print("Stopping robot movement")
            
            if self.robot_controller:
                await self.robot_controller.stop()
            
            self.current_speed = 0.0
            self.current_direction = MovementDirection.STOP
            self.is_moving = False
            
            return True
        except Exception as e:
            log_error(f"Failed to stop robot: {e}")
            return False
    
    async def move_to_position(self, x: float, y: float, speed: float = None) -> bool:
        """Move robot to specific coordinates."""
        try:
            speed = speed or self.max_speed * 0.6
            debug_print(f"Moving to position ({x}, {y}) at speed {speed}")
            
            if self.robot_controller:
                await self.robot_controller.move_to_position(x, y, speed)
            
            return True
        except Exception as e:
            log_error(f"Failed to move to position ({x}, {y}): {e}")
            return False
    
    async def rotate_to_angle(self, angle: float, speed: float = None) -> bool:
        """Rotate robot to specific angle."""
        try:
            speed = speed or self.turn_speed
            debug_print(f"Rotating to angle {angle} degrees")
            
            if self.robot_controller:
                await self.robot_controller.rotate_to_angle(angle, speed)
            
            return True
        except Exception as e:
            log_error(f"Failed to rotate to angle {angle}: {e}")
            return False
    
    def get_movement_status(self) -> Dict[str, Any]:
        """Get current movement status."""
        return {
            "is_moving": self.is_moving,
            "current_speed": self.current_speed,
            "current_direction": self.current_direction.value,
            "max_speed": self.max_speed,
            "turn_speed": self.turn_speed
        }
    
    def set_speed_limits(self, max_speed: float, min_speed: float = 0.0):
        """Set speed limits for movement."""
        self.max_speed = max(min_speed, max_speed)
        self.min_speed = max(0.0, min_speed)
        debug_print(f"Speed limits set: min={self.min_speed}, max={self.max_speed}")
    
    def set_turn_speed(self, turn_speed: float):
        """Set turning speed."""
        self.turn_speed = max(0.0, min(turn_speed, self.max_speed))
        debug_print(f"Turn speed set to {self.turn_speed}")
    
    async def emergency_stop(self) -> bool:
        """Emergency stop - immediate halt."""
        try:
            debug_print("EMERGENCY STOP activated!")
            
            if self.robot_controller:
                await self.robot_controller.emergency_stop()
            
            self.current_speed = 0.0
            self.current_direction = MovementDirection.STOP
            self.is_moving = False
            
            return True
        except Exception as e:
            log_error(f"Emergency stop failed: {e}")
            return False
