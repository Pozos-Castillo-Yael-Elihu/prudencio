import unittest

class DummyObjectDetectionModel:
    def detect_objects(self, frame):
        return [{"label": "objeto", "score": 0.9}]

class TestObjectDetectionModel(unittest.TestCase):
    def test_detect_objects(self):
        model = DummyObjectDetectionModel()
        result = model.detect_objects(None)
        self.assertIsInstance(result, list)
        self.assertGreaterEqual(result[0]["score"], 0.0)

if __name__ == "__main__":
    unittest.main()