class MonsterMotorShieldSim:
    def __init__(self):
        self.left_speed = 0
        self.right_speed = 0
        self.status = "stopped"

    def forward(self, speed=100):
        self.left_speed = speed
        self.right_speed = speed
        self.status = "forward"
        print(f"[ShieldSim] Moving forward at speed {speed}")

    def reverse(self, speed=100):
        self.left_speed = -speed
        self.right_speed = -speed
        self.status = "reverse"
        print(f"[ShieldSim] Reversing at speed {speed}")

    def stop(self):
        self.left_speed = 0
        self.right_speed = 0
        self.status = "stopped"
        print("[ShieldSim] Stopped")

    def turn_left(self, speed=100):
        self.left_speed = 0
        self.right_speed = speed
        self.status = "left"
        print(f"[ShieldSim] Turning left at speed {speed}")

    def turn_right(self, speed=100):
        self.left_speed = speed
        self.right_speed = 0
        self.status = "right"
        print(f"[ShieldSim] Turning right at speed {speed}")

    def get_status(self):
        return {
            "left_speed": self.left_speed,
            "right_speed": self.right_speed,
            "status": self.status
        }