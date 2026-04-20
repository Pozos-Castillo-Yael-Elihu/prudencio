class ESP32BaseShieldSim:
    def __init__(self):
        self.connected = True

    def connect(self):
        self.connected = True
        print("[ESP32BaseShieldSim] Shield connected")

    def disconnect(self):
        self.connected = False
        print("[ESP32BaseShieldSim] Shield disconnected")

    def status(self):
        return "connected" if self.connected else "disconnected"