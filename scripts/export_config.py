#!/usr/bin/env python3
import json
import os

CONFIG_PATH = os.path.join(os.path.dirname(__file__), '..', 'config', 'config.json')
EXPORT_PATH = os.path.join(os.path.dirname(__file__), '..', 'config', 'config_export.json')

def export_config():
    if not os.path.exists(CONFIG_PATH):
        print(f"No existe el archivo de configuración: {CONFIG_PATH}")
        return
    with open(CONFIG_PATH, 'r') as f:
        config = json.load(f)
    with open(EXPORT_PATH, 'w') as f:
        json.dump(config, f, indent=2)
    print(f"Configuración exportada a {EXPORT_PATH}")

if __name__ == "__main__":
    export_config()