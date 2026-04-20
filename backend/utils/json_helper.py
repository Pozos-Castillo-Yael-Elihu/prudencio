import json

def load_config(file_path):
    """Carga configuraciones desde un archivo JSON."""
    with open(file_path, "r") as file:
        return json.load(file)