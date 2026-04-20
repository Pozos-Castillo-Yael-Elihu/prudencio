"""Simulation mode for Prudencio robot system."""

import asyncio
import logging
from typing import Optional, Dict, Any
from backend.robot_controller_sim import RobotControllerSim
from backend.utils.logger import log_error, debug_print

# Global simulation instance
_sim_instance = None

class SimulationMode:
    """Simulation mode controller for robot operations."""
    
    def __init__(self):
        self.is_active = False
        self.robot_controller: Optional[RobotControllerSim] = None
        self.simulation_config = {
            "physics_enabled": True,
            "environment": "test_track",
            "time_scale": 1.0,
            "debug_mode": True
        }
        
    async def initialize(self) -> bool:
        """Initialize simulation mode."""
        try:
            debug_print("Initializing simulation mode...")
            self.robot_controller = RobotControllerSim()
            await self.robot_controller.initialize()
            self.is_active = True
            debug_print("Simulation mode initialized successfully")
            return True
        except Exception as e:
            log_error(f"Failed to initialize simulation mode: {e}")
            return False
    
    async def start_simulation(self, config: Optional[Dict[str, Any]] = None) -> bool:
        """Start the simulation."""
        if not self.is_active:
            await self.initialize()
        
        if config:
            self.simulation_config.update(config)
        
        try:
            debug_print(f"Starting simulation with config: {self.simulation_config}")
            if self.robot_controller:
                await self.robot_controller.start_simulation(self.simulation_config)
            return True
        except Exception as e:
            log_error(f"Failed to start simulation: {e}")
            return False
    
    async def stop_simulation(self) -> bool:
        """Stop the simulation."""
        try:
            debug_print("Stopping simulation...")
            if self.robot_controller:
                await self.robot_controller.stop_simulation()
            self.is_active = False
            debug_print("Simulation stopped successfully")
            return True
        except Exception as e:
            log_error(f"Failed to stop simulation: {e}")
            return False
    
    async def reset_simulation(self) -> bool:
        """Reset simulation to initial state."""
        try:
            debug_print("Resetting simulation...")
            if self.robot_controller:
                await self.robot_controller.reset()
            debug_print("Simulation reset successfully")
            return True
        except Exception as e:
            log_error(f"Failed to reset simulation: {e}")
            return False
    
    def get_simulation_status(self) -> Dict[str, Any]:
        """Get current simulation status."""
        return {
            "is_active": self.is_active,
            "config": self.simulation_config,
            "robot_status": self.robot_controller.get_status() if self.robot_controller else None
        }
    
    async def set_physics_enabled(self, enabled: bool) -> bool:
        """Enable or disable physics simulation."""
        try:
            self.simulation_config["physics_enabled"] = enabled
            if self.robot_controller:
                await self.robot_controller.set_physics_enabled(enabled)
            debug_print(f"Physics simulation {'enabled' if enabled else 'disabled'}")
            return True
        except Exception as e:
            log_error(f"Failed to set physics state: {e}")
            return False
    
    async def set_time_scale(self, scale: float) -> bool:
        """Set simulation time scale."""
        try:
            if scale <= 0:
                raise ValueError("Time scale must be positive")
            
            self.simulation_config["time_scale"] = scale
            if self.robot_controller:
                await self.robot_controller.set_time_scale(scale)
            debug_print(f"Time scale set to {scale}x")
            return True
        except Exception as e:
            log_error(f"Failed to set time scale: {e}")
            return False
    
    async def load_environment(self, environment_name: str) -> bool:
        """Load a specific simulation environment."""
        try:
            self.simulation_config["environment"] = environment_name
            if self.robot_controller:
                await self.robot_controller.load_environment(environment_name)
            debug_print(f"Loaded environment: {environment_name}")
            return True
        except Exception as e:
            log_error(f"Failed to load environment {environment_name}: {e}")
            return False
    
    async def shutdown(self):
        """Shutdown simulation mode and cleanup resources."""
        try:
            debug_print("Shutting down simulation mode...")
            await self.stop_simulation()
            if self.robot_controller:
                await self.robot_controller.shutdown()
            self.robot_controller = None
            self.is_active = False
            debug_print("Simulation mode shutdown complete")
        except Exception as e:
            log_error(f"Error during simulation shutdown: {e}")

def get_sim_robot_controller() -> RobotControllerSim:
    """
    Get or create simulation robot controller instance.
    """
    global _sim_instance
    if _sim_instance is None:
        _sim_instance = SimulationMode()
    return _sim_instance.robot_controller or RobotControllerSim()

def setup_sim_modes(robot_controller: RobotControllerSim):
    """
    Initialize simulation modes for virtual robot.
    """
    try:
        # Import simulation-specific navigation modes
        from src.navegacion.automatico.automatic_mode import AutomaticMode
        from src.navegacion.demostracion.demo_mode import DemoMode
        
        automatic_mode = AutomaticMode(robot_controller)
        demo_mode = DemoMode(robot_controller)
        
        debug_print("Simulation modes initialized successfully")
        return automatic_mode, demo_mode
    except ImportError as e:
        log_error(f"Failed to import navigation modes: {e}")
        return None, None
    except Exception as e:
        log_error(f"Failed to setup simulation modes: {e}")
        return None, None

async def shutdown_sim_event():
    """
    Shutdown event for simulation mode.
    """
    global _sim_instance
    if _sim_instance:
        await _sim_instance.shutdown()
        _sim_instance = None
    debug_print("Simulation shutdown event completed")
