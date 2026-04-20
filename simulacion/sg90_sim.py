class SG90Sim:
    def __init__(self):
        self.angle = 90

    def set_angle(self, angle):
        self.angle = max(0, min(180, angle))
        print(f"[SG90Sim] Angle set to {self.angle}")

    def get_angle(self):
        return self.angle