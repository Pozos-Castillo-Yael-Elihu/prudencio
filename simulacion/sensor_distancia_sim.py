import random

class SensorDistanciaSim:
    def read(self):
        value = random.randint(10, 200)
        print(f"[SensorDistanciaSim] Distance sensor value: {value} cm")
        return value