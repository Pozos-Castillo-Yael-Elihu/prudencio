class ESP32Sim:
    def __init__(self):
        self.wifi_connected = True
        self.ip = "192.168.1.100"

    def connect_wifi(self, ssid, password):
        self.wifi_connected = True
        print(f"[ESP32Sim] Connected to WiFi SSID: {ssid}")

    def get_ip(self):
        return self.ip

    def send_data(self, data):
        print(f"[ESP32Sim] Data sent: {data}")