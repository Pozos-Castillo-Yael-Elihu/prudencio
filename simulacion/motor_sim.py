class MotorSim:
    def __init__(self):
        self.speed = 0
        self.direction = "stopped"

    def set_speed(self, speed):
        self.speed = max(0, min(255, speed))
        print(f"[MotorSim] Speed set to {self.speed}")

    def set_direction(self, direction):
        self.direction = direction
        print(f"[MotorSim] Direction set to {self.direction}")

    def stop(self):
        self.speed = 0
        self.direction = "stopped"
        print("[MotorSim] Motor stopped")