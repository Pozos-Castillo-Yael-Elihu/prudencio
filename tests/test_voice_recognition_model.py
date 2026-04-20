import unittest

class DummyVoiceRecognitionModel:
    def listen(self):
        return "avanzar"

class TestVoiceRecognitionModel(unittest.TestCase):
    def test_listen(self):
        model = DummyVoiceRecognitionModel()
        command = model.listen()
        self.assertEqual(command, "avanzar")

if __name__ == "__main__":
    unittest.main()