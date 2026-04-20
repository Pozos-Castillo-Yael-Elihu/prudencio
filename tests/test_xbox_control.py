import unittest

class DummyXboxController:
    def __init__(self):
        self.last_command = None

    def send_command(self, command):
        self.last_command = command

class TestXboxControl(unittest.TestCase):
    def test_send_command(self):
        controller = DummyXboxController()
        controller.send_command("forward")
        self.assertEqual(controller.last_command, "forward")

if __name__ == "__main__":
    unittest.main()