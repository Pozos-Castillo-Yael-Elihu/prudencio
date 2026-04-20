import unittest

class DummyServo:
    def __init__(self):
        self.angle = 0

    def set_angle(self, angle):
        self.angle = angle

class TestServoControl(unittest.TestCase):
    def test_set_angle(self):
        servo = DummyServo()
        servo.set_angle(45)
        self.assertEqual(servo.angle, 45)

if __name__ == "__main__":
    unittest.main()