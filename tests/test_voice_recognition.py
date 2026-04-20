import unittest
from unittest.mock import MagicMock

class DummyVoiceRecognitionModel:
    def listen(self):
        return "forward"

class TestVoiceRecognitionModel(unittest.TestCase):
    def test_listen(self):
        model = DummyVoiceRecognitionModel()
        command = model.listen()
        self.assertEqual(command, "forward")

if __name__ == "__main__":
    unittest.main()