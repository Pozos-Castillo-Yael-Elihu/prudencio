"""Helper MQTT legacy para pruebas rápidas (no usar en producción).

Este módulo es una implementación mínima de cliente MQTT sin integración con la
configuración central ni manejo robusto de reconexión. Úsalo solo como referencia
o para pruebas puntuales; la versión completa está en backend/handlers/mqtt_handler.py.
"""

import asyncio
import paho.mqtt.client as mqtt
from config import MQTT_BROKER, MQTT_PORT, MQTT_TOPIC
from utils.logger import log

class MQTTHandler:
    def __init__(self):
        self.client = mqtt.Client()

    def on_connect(self, client, userdata, flags, rc):
        if rc == 0:
            log(f"Conectado al broker MQTT: {MQTT_BROKER}:{MQTT_PORT}")
            client.subscribe(MQTT_TOPIC)
        else:
            log(f"Error al conectar al broker MQTT: Código {rc}", level="error")

    def on_disconnect(self, client, userdata, rc):
        log("Desconectado del broker MQTT. Intentando reconectar...", level="error")
        while True:
            try:
                client.reconnect()
                log("Reconexión exitosa al broker MQTT")
                break
            except Exception as e:
                log(f"Error al reconectar: {e}", level="error")
                asyncio.sleep(5)

    def on_message(self, client, userdata, msg):
        log(f"Mensaje recibido en {msg.topic}: {msg.payload.decode()}")

    async def start(self):
        log("Iniciando cliente MQTT (helper simple)...")
        self.client.on_connect = self.on_connect
        self.client.on_disconnect = self.on_disconnect
        self.client.on_message = self.on_message
        self.client.connect_async(MQTT_BROKER, MQTT_PORT, 60)
        self.client.loop_start()
        await asyncio.Future()  # Mantener el cliente corriendo