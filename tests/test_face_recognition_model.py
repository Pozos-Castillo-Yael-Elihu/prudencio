import unittest

class DummyFaceRecognitionModel:
    def recognize_faces(self, frame):
        return [("Persona", (0, 0, 10, 10))]

class TestFaceRecognitionModel(unittest.TestCase):
    def test_recognize_faces(self):
        model = DummyFaceRecognitionModel()
        result = model.recognize_faces(None)
        self.assertIsInstance(result, list)
        self.assertEqual(result[0][0], "Persona")

if __name__ == "__main__":
    unittest.main()