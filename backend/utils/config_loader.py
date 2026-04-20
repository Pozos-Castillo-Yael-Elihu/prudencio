import json

def load_config(config_path):
    """
    Carga un archivo de configuración JSON desde la ruta especificada.

    Args:
        config_path (str): Ruta al archivo de configuración JSON.

    Returns:
        dict: Diccionario con los datos de configuración.
    """
    try:
        with open(config_path, "r") as config_file:
            return json.load(config_file)
    except FileNotFoundError:
        raise FileNotFoundError(f"El archivo de configuración no se encontró: {config_path}")
    except json.JSONDecodeError as e:
        raise ValueError(f"Error al decodificar el archivo JSON: {e}")