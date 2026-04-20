import unittest
from src.navegacion.automatico.automatic_mode import AutomaticMode

class DummyRobot:
    def __init__(self):
        self.last_command = None
    def stop(self):
        self.last_command = "stop"
    def move_forward(self, speed):
        self.last_command = f"forward_{speed}"

class TestAutomaticMode(unittest.TestCase):
    def test_step_obstacle(self):
        robot = DummyRobot()
        mode = AutomaticMode(robot)
        mode.start()
        mode.step({"obstacle": True})
        self.assertEqual(robot.last_command, "stop")

    def test_step_no_obstacle(self):
        robot = DummyRobot()
        mode = AutomaticMode(robot)
        mode.start()
        mode.step({"obstacle": False})
        self.assertTrue(robot.last_command.startswith("forward_"))

if __name__ == "__main__":
    unittest.main()