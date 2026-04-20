"""
MQTT message handler implementation.

This module provides an MQTT client implementation based on the paho-mqtt library
and integrated with the application configuration and logging systems.
"""

import asyncio
import ssl
import time
from typing import Any, Dict, Optional, Union, List, Tuple

import paho.mqtt.client as mqtt

from backend.config import get_config
from backend.handlers.base_handler import ConnectionError, MessageHandler
from backend.utils.logger import get_logger, log_context

# Type hints
Topic = str
QoS = int
Payload = Union[str, bytes, Dict[str, Any]]

# Get a logger for this module
logger = get_logger(__name__)


class MQTTConnectionError(ConnectionError):
    """Exception raised for MQTT connection errors."""
    pass


class MQTTHandler(MessageHandler):
    """
    Handler for MQTT message protocol.
    
    This class provides a high-level interface for connecting to an MQTT broker,
    subscribing to topics, and publishing/receiving messages.
    """
    
    def __init__(
        self,
        client_id: Optional[str] = None,
        clean_session: bool = True,
        name: str = "mqtt"
    ):
        """
        Initialize the MQTT handler.
        
        Args:
            client_id: MQTT client ID. If None, uses the one from config
            clean_session: Whether to start a clean session
            name: Name for this handler instance (for logging)
        """
        super().__init__(name=name)
        
        # Load config
        config = get_config()
        self.broker = config.mqtt.broker
        self.port = config.mqtt.port
        self.default_topic = config.mqtt.topic
        self.qos = config.mqtt.qos
        self.keepalive = config.mqtt.keepalive
        self.username = config.mqtt.username
        self.password = config.mqtt.password
        
        # Use client_id from config if not provided
        if client_id is None:
            client_id = config.mqtt.client_id
        
        # Crear cliente MQTT (paho) con clean_session opcional
        self.client = mqtt.Client(client_id=client_id, clean_session=clean_session)
        
        # Set up authentication if provided
        if self.username:
            self.client.username_pw_set(self.username, self.password)
        
        # Configurar callbacks core (conexión, desconexión y recepción)
        self.client.on_connect = self._on_connect
        self.client.on_disconnect = self._on_disconnect
        self.client.on_message = self._on_message
        
        # State tracking
        self._connected = False
        self._subscribed_topics: List[Tuple[str, int]] = []
        self._reconnect_task: Optional[asyncio.Task] = None
        # Control de reconexión exponencial
        self._reconnect_delay = 1.0  # Start with 1 second delay
        self._max_reconnect_delay = 60.0  # Maximum delay of 60 seconds
    
    def _on_connect(self, client, userdata, flags, rc):
        """
        Callback for when the client connects to the broker.
        
        Args:
            client: MQTT client instance
            userdata: User data passed to the client constructor
            flags: Connection flags
            rc: Result code
        """
        with log_context(broker=self.broker, port=self.port, rc=rc):
            if rc == 0:
                self._connected = True
                self.logger.info("Connected to MQTT broker")
                
                # Resubscribe to topics
                for topic, qos in self._subscribed_topics:
                    self.logger.debug(f"Resubscribing to topic: {topic}")
                    client.subscribe(topic, qos)
            else:
                error_messages = {
                    1: "Connection refused - incorrect protocol version",
                    2: "Connection refused - invalid client identifier",
                    3: "Connection refused - server unavailable",
                    4: "Connection refused - bad username or password",
                    5: "Connection refused - not authorised"
                }
                error_msg = error_messages.get(rc, f"Unknown error code: {rc}")
                self.logger.error(f"Failed to connect to MQTT broker: {error_msg}")
                self._connected = False
                self._handle_error(MQTTConnectionError(error_msg))
    
    def _on_disconnect(self, client, userdata, rc):
        """
        Callback for when the client disconnects from the broker.
        
        Args:
            client: MQTT client instance
            userdata: User data passed to the client constructor
            rc: Result code (0 for clean disconnect)
        """
        self._connected = False
        
        if rc == 0:
            self.logger.info("Disconnected from MQTT broker")
        else:
            self.logger.warning("Unexpected disconnection from MQTT broker")
            # Start a reconnection task if not already running
            if not self._stopping and (
                self._reconnect_task is None or 
                self._reconnect_task.done()
            ):
                self._reconnect_task = asyncio.create_task(self._reconnect_loop())
    
    def _on_message(self, client, userdata, msg):
        """
        Callback for when a message is received from the broker.
        
        Args:
            client: MQTT client instance
            userdata: User data passed to the client constructor
            msg: Message received from the broker
        """
        with log_context(topic=msg.topic):
            self.logger.debug(f"Received message on topic {msg.topic}")
            self._handle_message(msg.topic, msg.payload)
    
    async def _reconnect_loop(self):
        """
        Asynchronous reconnection loop.
        
        This method attempts to reconnect to the MQTT broker with exponential backoff.
        """
        delay = self._reconnect_delay
        
        while not self._stopping and not self._connected:
            with log_context(broker=self.broker, port=self.port, delay=delay):
                self.logger.info(f"Attempting to reconnect to MQTT broker in {delay:.1f} seconds")
                
                # Wait before attempting reconnection
                await asyncio.sleep(delay)
                
                try:
                    # Attempt reconnection
                    self.client.reconnect()
                    self.logger.info("MQTT reconnection successful")
                    
                    # Reset delay on successful connection
                    self._reconnect_delay = 1.0
                    break
                except Exception as e:
                    self.logger.error(f"MQTT reconnection failed: {e}")
                    self._handle_error(MQTTConnectionError(f"Reconnection failed: {e}"))
                    
                    # Exponential backoff with jitter
                    delay = min(delay * 1.5, self._max_reconnect_delay)
                    delay = delay * (0.9 + 0.2 * (asyncio.get_event_loop().time() % 1.0))
                    self._reconnect_delay = delay
    
    async def connect(self) -> bool:
        """
        Connect to the MQTT broker.
        
        Returns:
            True if connection was successful
            
        Raises:
            MQTTConnectionError: If connection fails
        """
        if self._connected:
            return True
            
        try:
            with log_context(broker=self.broker, port=self.port):
                self.logger.info("Connecting to MQTT broker")
                self.client.connect_async(self.broker, self.port, self.keepalive)
                self.client.loop_start()
                
                # Wait for connection or timeout
                start_time = time.time()
                while not self._connected and time.time() - start_time < 10:
                    await asyncio.sleep(0.1)
                
                if not self._connected:
                    raise MQTTConnectionError("Connection timeout")
                
                return True
        except Exception as e:
            self.logger.error(f"Failed to connect to MQTT broker: {e}")
            raise MQTTConnectionError(f"Failed to connect: {e}") from e
    
    async def disconnect(self) -> None:
        """
        Disconnect from the MQTT broker.
        
        Returns:
            None
        """
        self._stopping = True
        
        # Cancel reconnect task if running
        if self._reconnect_task and not self._reconnect_task.done():
            self._reconnect_task.cancel()
            try:
                await self._reconnect_task
            except asyncio.CancelledError:
                pass
        
        # Disconnect the client
        self.logger.info("Disconnecting from MQTT broker")
        self.client.disconnect()
        self.client.loop_stop()
        self._connected = False
        self._stopping = False
    
    async def subscribe(self, topic: str, qos: int = 0) -> bool:
        """
        Subscribe to an MQTT topic.
        
        Args:
            topic: Topic to subscribe to
            qos: Quality of service level (0, 1, or 2)
            
        Returns:
            True if subscription was successful, False otherwise
            
        Raises:
            MQTTConnectionError: If not connected to the broker
        """
        if not self._connected:
            await self.connect()
        
        result, mid = self.client.subscribe(topic, qos)
        
        if result == mqtt.MQTT_ERR_SUCCESS:
            self.logger.info(f"Subscribed to topic: {topic} (QoS {qos})")
            
            # Save subscription for reconnection
            if (topic, qos) not in self._subscribed_topics:
                self._subscribed_topics.append((topic, qos))
                
            return True
        else:
            self.logger.error(f"Failed to subscribe to topic: {topic} (result: {result})")
            return False
    
    async def subscribe_multiple(self, topics: List[Tuple[str, int]]) -> bool:
        """
        Subscribe to multiple MQTT topics.
        
        Args:
            topics: List of (topic, qos) tuples
            
        Returns:
            True if all subscriptions were successful, False otherwise
            
        Raises:
            MQTTConnectionError: If not connected to the broker
        """
        if not self._connected:
            await self.connect()
        
        result, _ = self.client.subscribe(topics)
        
        if result == mqtt.MQTT_ERR_SUCCESS:
            self.logger.info(f"Subscribed to multiple topics: {topics}")
            
            # Save subscriptions for reconnection
            for topic, qos in topics:
                if (topic, qos) not in self._subscribed_topics:
                    self._subscribed_topics.append((topic, qos))
                    
            return True
        else:
            self.logger.error(f"Failed to subscribe to multiple topics (result: {result})")
            return False
    
    async def unsubscribe(self, topic: str) -> bool:
        """
        Unsubscribe from an MQTT topic.
        
        Args:
            topic: Topic to unsubscribe from
            
        Returns:
            True if unsubscription was successful, False otherwise
            
        Raises:
            MQTTConnectionError: If not connected to the broker
        """
        if not self._connected:
            self.logger.warning("Cannot unsubscribe: not connected to broker")
            return False
        
        result, _ = self.client.unsubscribe(topic)
        
        if result == mqtt.MQTT_ERR_SUCCESS:
            self.logger.info(f"Unsubscribed from topic: {topic}")
            
            # Remove from saved subscriptions
            self._subscribed_topics = [
                (t, q) for t, q in self._subscribed_topics if t != topic
            ]
                
            return True
        else:
            self.logger.error(f"Failed to unsubscribe from topic: {topic} (result: {result})")
            return False
    
    async def send_message(
        self, 
        topic: str, 
        payload: Union[str, bytes, Dict[str, Any]],
        qos: Optional[int] = None,
        retain: bool = False
    ) -> bool:
        """
        Send a message to the specified MQTT topic.
        
        Args:
            topic: Topic to publish to
            payload: Message payload (string, bytes, or dict to be JSON-encoded)
            qos: Quality of service (0, 1, or 2). If None, uses default from config.
            retain: Whether the message should be retained by the broker
            
        Returns:
            True if message was sent successfully, False otherwise
            
        Raises:
            MQTTConnectionError: If not connected to the broker
            ValueError: If the payload cannot be serialized
        """
        if not self._connected:
            await self.connect()
        
        if qos is None:
            qos = self.qos
            
        try:
            # Format the payload
            formatted_payload = self._format_payload(payload)
            
            # Publish the message
            info = self.client.publish(topic, formatted_payload, qos=qos, retain=retain)
            
            # Check result
            if info.rc == mqtt.MQTT_ERR_SUCCESS:
                self.logger.debug(f"Published message to topic: {topic}")
                return True
            else:
                self.logger.error(f"Failed to publish message to topic: {topic} (result: {info.rc})")
                return False
                
        except ValueError as e:
            self.logger.error(f"Invalid payload: {e}")
            raise
        except Exception as e:
            self.logger.error(f"Error publishing message: {e}")
            self._handle_error(e)
            return False
    
    # Alias for compatibility with base handler interface
    async def publish(
        self, 
        topic: str, 
        payload: Union[str, bytes, Dict[str, Any]],
        qos: Optional[int] = None,
        retain: bool = False
    ) -> bool:
        """
        Alias for send_message.
        """
        return await self.send_message(topic, payload, qos, retain)
    
    def enable_tls(
        self,
        ca_certs: Optional[str] = None,
        certfile: Optional[str] = None,
        keyfile: Optional[str] = None,
        cert_reqs: int = ssl.CERT_REQUIRED,
        tls_version: int = ssl.PROTOCOL_TLS,
        ciphers: Optional[str] = None
    ) -> None:
        """
        Enable SSL/TLS encryption for the MQTT connection.
        
        Args:
            ca_certs: Path to the Certificate Authority certificate files
            certfile: Path to the client certificate file
            keyfile: Path to the client key file
            cert_reqs: Certificate requirements (ssl.CERT_NONE, ssl.CERT_OPTIONAL, or ssl.CERT_REQUIRED)
            tls_version: SSL/TLS protocol version
            ciphers: Cipher suite string
            
        Returns:
            None
            
        Note:
            This method must be called before connect().
        """
        if self._connected:
            self.logger.warning(
                "TLS settings will take effect on the next connection. "
                "Please disconnect and reconnect to apply TLS changes."
            )
        
        try:
            self.client.tls_set(
                ca_certs=ca_certs,
                certfile=certfile,
                keyfile=keyfile,
                cert_reqs=cert_reqs,
                tls_version=tls_version,
                ciphers=ciphers
            )
            self.logger.info("TLS encryption enabled for MQTT connection")
        except Exception as e:
            self.logger.error(f"Failed to enable TLS: {e}")
            self._handle_error(e)
            raise
    
    def validate_message(self, payload: bytes) -> Dict[str, Any]:
        """
        Validate and parse an MQTT message as JSON.
        
        Args:
            payload: Message payload as bytes
            
        Returns:
            Parsed JSON as a dictionary
            
        Raises:
            MessageValidationError: If the message is not valid JSON
        """
        return self._validate_json_message(payload)
    
    async def get_status(self) -> Dict[str, Any]:
        """
        Get the current status of the MQTT connection.
        
        Returns:
            Dictionary with current status information
        """
        return {
            "connected": self._connected,
            "broker": self.broker,
            "port": self.port,
            "topics": [topic for topic, _ in self._subscribed_topics],
            "reconnecting": self._reconnect_task is not None and not self._reconnect_task.done(),
            "client_id": self.client._client_id.decode() if hasattr(self.client, '_client_id') else None,
            "protocol": "MQTT" + ("S" if self.client._ssl else ""),
        }
    
    def get_topic_count(self) -> int:
        """
        Get the number of subscribed topics.
        
        Returns:
            Number of topics subscribed to
        """
        return len(self._subscribed_topics)
    
    async def is_topic_subscribed(self, topic: str) -> bool:
        """
        Check if a topic is currently subscribed.
        
        Args:
            topic: Topic to check
            
        Returns:
            True if the topic is subscribed, False otherwise
        """
        return any(t == topic for t, _ in self._subscribed_topics)

    def __str__(self) -> str:
        """String representation of the MQTT handler."""
        status = "connected" if self._connected else "disconnected"
        topics = len(self._subscribed_topics)
        return f"MQTTHandler({self.name}, {status}, broker={self.broker}:{self.port}, topics={topics})"

    async def _connect_impl(self) -> bool:
        """Implementation-specific connection logic."""
        try:
            return await self.connect(self.broker, self.port)
        except Exception as e:
            self.logger.error(f"Error in _connect_impl: {e}")
            return False

    async def _disconnect_impl(self) -> bool:
        """Implementation-specific disconnection logic."""
        try:
            await self.disconnect()
            return True
        except Exception as e:
            self.logger.error(f"Error in _disconnect_impl: {e}")
            return False

    async def _send_message_impl(self, topic: str, payload: bytes) -> bool:
        """Implementation-specific message sending logic."""
        try:
            message = payload.decode('utf-8') if isinstance(payload, bytes) else str(payload)
            return await self.publish(topic, message)
        except Exception as e:
            self.logger.error(f"Error in _send_message_impl: {e}")
            return False
