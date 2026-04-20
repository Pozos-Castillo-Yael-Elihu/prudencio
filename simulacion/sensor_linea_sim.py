import random

class SensorLineaSim:
    def read(self):
        value = random.randint(0, 1023)
        print(f"[SensorLineaSim] Line sensor value: {value}")
        return value