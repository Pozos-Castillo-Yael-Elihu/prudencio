import paho.mqtt.client as mqtt
import time
from backend.utils.logger import get_logger

logger = get_logger(__name__)

class MQTTHandler:
    def __init__(self, broker, port, topics, on_message_callback=None, client_id=None, keepalive=60, reconnect_delay=5):
        """
        Inicializa el manejador MQTT.
        :param broker: Dirección del broker MQTT.
        :param port: Puerto del broker MQTT.
        :param topics: Tema o lista de temas MQTT para suscribirse.
        :param on_message_callback: Callback para manejar mensajes recibidos.
        :param client_id: ID opcional del cliente MQTT.
        :param keepalive: Tiempo de keepalive para la conexión.
        :param reconnect_delay: Tiempo de espera entre reintentos de reconexión.
        """
        self.broker = broker
        self.port = port
        self.topics = topics if isinstance(topics, list) else [topics]
        self.on_message_callback = on_message_callback
        self.keepalive = keepalive
        self.reconnect_delay = reconnect_delay
        self.client = mqtt.Client(client_id=client_id)
        self.client.on_connect = self.on_connect
        self.client.on_message = self.on_message
        self.client.on_disconnect = self.on_disconnect

    def on_connect(self, client, userdata, flags, rc):
        """
        Callback para manejar la conexión al broker MQTT.
        """
        if rc == 0:
            logger.info(f"Conectado al broker MQTT: {self.broker}:{self.port}")
            for topic in self.topics:
                try:
                    client.subscribe(topic)
                    logger.info(f"Suscrito al tópico: {topic}")
                except Exception as e:
                    logger.error(f"Error al suscribirse al tópico {topic}: {e}")
        else:
            logger.error(f"Error al conectar al broker MQTT: Código {rc}")

    def on_message(self, client, userdata, msg):
        """
        Callback para manejar mensajes recibidos.
        """
        try:
            payload = msg.payload.decode(errors="replace")
            logger.info(f"Mensaje recibido en {msg.topic}: {payload}")
            if self.on_message_callback:
                self.on_message_callback(msg.topic, payload)
        except Exception as e:
            logger.error(f"Error procesando mensaje MQTT: {e}")

    def on_disconnect(self, client, userdata, rc):
        if rc != 0:
            logger.error("Desconectado inesperadamente del broker MQTT. Intentando reconectar...")
            self._reconnect()
        else:
            logger.info("Desconectado del broker MQTT.")

    def _reconnect(self):
        while True:
            try:
                self.client.reconnect()
                logger.info("Reconexión exitosa al broker MQTT")
                break
            except Exception as e:
                logger.error(f"Error al reconectar: {e}")
                time.sleep(self.reconnect_delay)

    def publish(self, topic, message, qos=0, retain=False):
        """
        Publica un mensaje en el tópico especificado.
        :param topic: Tópico MQTT.
        :param message: Mensaje a publicar.
        :param qos: Calidad de servicio.
        :param retain: Retener mensaje en el broker.
        """
        try:
            result = self.client.publish(topic, message, qos=qos, retain=retain)
            if result.rc == mqtt.MQTT_ERR_SUCCESS:
                logger.info(f"Mensaje publicado en {topic}: {message}")
                return True
            else:
                logger.error(f"Error al publicar en {topic}: {result.rc}")
                return False
        except Exception as e:
            logger.error(f"Excepción al publicar en {topic}: {e}")
            return False

    def start(self):
        """
        Inicia el cliente MQTT y maneja reconexiones automáticas.
        """
        logger.info("Iniciando cliente MQTT...")
        try:
            self.client.connect(self.broker, self.port, self.keepalive)
            self.client.loop_start()
            logger.info("Cliente MQTT iniciado correctamente.")
        except Exception as e:
            logger.error(f"Error al conectar al broker MQTT: {e}")
            self._reconnect()

    def stop(self):
        """
        Detiene el cliente MQTT y libera recursos.
        """
        try:
            self.client.loop_stop()
            self.client.disconnect()
            logger.info("Cliente MQTT detenido correctamente.")
        except Exception as e:
            logger.error(f"Error al detener el cliente MQTT: {e}")