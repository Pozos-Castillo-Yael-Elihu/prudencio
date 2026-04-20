import unittest

class DummyEmotionDetectionModel:
    def detect_emotion(self, frame):
        return "Feliz"

class TestEmotionDetectionModel(unittest.TestCase):
    def test_detect_emotion(self):
        model = DummyEmotionDetectionModel()
        emotion = model.detect_emotion(None)
        self.assertEqual(emotion, "Feliz")

if __name__ == "__main__":
    unittest.main()