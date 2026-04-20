import json
import os

def load_config(config_path):
    if not os.path.exists(config_path):
        default_config = {
            "debug": True,
            "log_file": "/home/yoyobubuxd/Escritorio/Prudencio/logs/debug.log",
            "websocket": {"host": "0.0.0.0", "port": 8000},
            "mqtt": {"broker": "localhost", "port": 1883, "topic": "prudencio/commands"},
            "robot": {"serial_port": "/dev/ttyUSB0", "baudrate": 9600},
        }
        with open(config_path, "w") as config_file:
            json.dump(default_config, config_file, indent=4)
    with open(config_path, "r") as config_file:
        return json.load(config_file)