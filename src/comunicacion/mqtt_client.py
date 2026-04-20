import paho.mqtt.client as mqtt

class MQTTClient:
    def __init__(self, broker, port, topic):
        """
        Inicializa el cliente MQTT.
        :param broker: Dirección del broker MQTT.
        :param port: Puerto del broker MQTT.
        :param topic: Tema MQTT para suscribirse.
        """
        self.broker = broker
        self.port = port
        self.topic = topic
        self.client = mqtt.Client()

    def connect(self):
        """
        Conecta al broker MQTT.
        """
        self.client.connect(self.broker, self.port, 60)

    def publish(self, message):
        """
        Publica un mensaje en el tema configurado.
        :param message: Mensaje a publicar.
        """
        self.client.publish(self.topic, message)

    def start(self):
        """
        Inicia el cliente MQTT.
        """
        self.client.loop_start()