import unittest
from src.control.pid_controller import PIDController

class TestPIDController(unittest.TestCase):
    def test_pid_response(self):
        pid = PIDController(kp=1.0, ki=0.1, kd=0.05)
        output = pid.compute(10, 8)
        self.assertIsInstance(output, (int, float))

    def test_pid_zero_error(self):
        pid = PIDController(kp=1.0, ki=0.1, kd=0.05)
        output = pid.compute(5, 5)
        self.assertAlmostEqual(output, 0.0, places=2)

if __name__ == "__main__":
    unittest.main()