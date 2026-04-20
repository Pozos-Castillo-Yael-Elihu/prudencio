class ArduinoSim:
    def __init__(self):
        self.connected = True
        self.last_command = None

    def send_command(self, command):
        self.last_command = command
        print(f"[ArduinoSim] Command received: {command}")
        if command == "PING":
            return "PONG"
        elif command.startswith("MOTOR:"):
            return "ACK:MOTOR"
        elif command.startswith("SERVO:"):
            return "ACK:SERVO"
        elif command == "STOP":
            return "ACK:STOP"
        else:
            return "ERROR:UNKNOWN_COMMAND"

    def read_sensors(self):
        # Simula valores de sensores
        return {"LINE": 512, "DIST": 123}

    def is_connected(self):
        return self.connected