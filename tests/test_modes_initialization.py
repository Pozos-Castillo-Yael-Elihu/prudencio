from src.navegacion.automatico import AutomaticMode
from src.navegacion.demostracion import DemoMode

class DummyRobotController:
    def __init__(self):
        self.initialized = True

def test_automatic_mode_initialization():
    controller = DummyRobotController()
    mode = AutomaticMode(controller)
    assert hasattr(mode, "robot_controller")
    assert mode.robot_controller is controller

def test_demo_mode_initialization():
    controller = DummyRobotController()
    mode = DemoMode(controller)
    assert hasattr(mode, "robot_controller")
    assert mode.robot_controller is controller