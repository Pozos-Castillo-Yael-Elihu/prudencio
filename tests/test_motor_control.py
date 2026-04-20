import unittest

class DummyMotorDriver:
    def __init__(self):
        self.speed = 0

    def set_speed(self, speed):
        self.speed = speed

class TestMotorControl(unittest.TestCase):
    def test_set_speed(self):
        driver = DummyMotorDriver()
        driver.set_speed(80)
        self.assertEqual(driver.speed, 80)

if __name__ == "__main__":
    unittest.main()