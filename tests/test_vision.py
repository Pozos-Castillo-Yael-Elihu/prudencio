import unittest
from src.vision.camera_handler import CameraHandler
from unittest.mock import MagicMock
from src.vision.object_detection import ObjectDetectionModel

class TestCameraHandler(unittest.TestCase):
    def test_initialization(self):
        camera = CameraHandler(camera_index=0)
        self.assertIsNotNone(camera)

class TestObjectDetectionModel(unittest.TestCase):
    def test_model_init(self):
        # Mock model_path and label_map
        model = ObjectDetectionModel(model_path="dummy.tflite", label_map={0: "obj"})
        self.assertIsNotNone(model)

    def test_detect_objects_empty(self):
        model = ObjectDetectionModel(model_path="dummy.tflite", label_map={0: "obj"})
        model.interpreter = MagicMock()
        model.interpreter.get_input_details.return_value = [{"shape": [1, 224, 224, 3], "index": 0}]
        model.interpreter.get_output_details.return_value = [{"index": 0}, {"index": 1}, {"index": 2}]
        model.interpreter.get_tensor.return_value = [[0]], [[0]], [[0]]
        result = model.detect_objects([[0]*224]*224)
        self.assertIsInstance(result, list)

if __name__ == "__main__":
    unittest.main()