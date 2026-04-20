class ArduinoSensorShield5Sim:
    def __init__(self):
        self.pins = {}

    def set_pin(self, pin, value):
        self.pins[pin] = value
        print(f"[ArduinoSensorShield5Sim] Pin {pin} set to {value}")

    def get_pin(self, pin):
        return self.pins.get(pin, None)