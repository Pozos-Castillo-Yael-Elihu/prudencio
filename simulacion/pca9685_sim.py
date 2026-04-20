class PCA9685Sim:
    def __init__(self):
        self.channels = [0] * 16

    def set_pwm(self, channel, value):
        if 0 <= channel < 16:
            self.channels[channel] = value
            print(f"[PCA9685Sim] Channel {channel} set to {value}")

    def get_pwm(self, channel):
        return self.channels[channel] if 0 <= channel < 16 else None