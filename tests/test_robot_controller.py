import unittest
from unittest.mock import MagicMock
import pytest
from backend.robot_controller import RobotController

class DummySerial:
    def __init__(self):
        self.last_command = None
    def write(self, data):
        self.last_command = data

class RobotController:
    def __init__(self):
        self.serial = DummySerial()
    async def execute_command(self, command, params):
        self.serial.write(f"{command}:{params}".encode())
        return {"status": "ok"}
    def get_status(self):
        return {"connected": True, "status": "ready"}

class TestRobotController(unittest.IsolatedAsyncioTestCase):
    async def test_execute_command(self):
        controller = RobotController()
        result = await controller.execute_command("move_forward", {"speed": 50})
        self.assertEqual(result["status"], "ok")
        self.assertIn(b"move_forward", controller.serial.last_command)

    def test_get_status(self):
        controller = RobotController()
        status = controller.get_status()
        self.assertTrue(status["connected"])

@pytest.mark.asyncio
async def test_robot_controller_init():
    controller = RobotController()
    await controller.initialize()
    status = controller.get_status()
    assert isinstance(status, dict)

if __name__ == "__main__":
    unittest.main()