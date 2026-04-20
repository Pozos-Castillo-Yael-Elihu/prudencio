"""
Servicio MQTT para comunicación IoT en el proyecto Prudencio.
Maneja la comunicación con dispositivos IoT, sensores y actuadores.
"""

import asyncio
import json
import logging
from datetime import datetime
from typing import Dict, List, Optional, Any, Callable
from enum import Enum
import ssl
from dataclasses import dataclass, asdict

try:
    import paho.mqtt.client as mqtt
    MQTT_AVAILABLE = True
except ImportError:
    MQTT_AVAILABLE = False
    
logger = logging.getLogger(__name__)

class MQTTQoS(int, Enum):
    """Niveles de calidad de servicio MQTT."""
    AT_MOST_ONCE = 0
    AT_LEAST_ONCE = 1
    EXACTLY_ONCE = 2

class ConnectionState(str, Enum):
    """Estados de conexión MQTT."""
    DISCONNECTED = "disconnected"
    CONNECTING = "connecting"
    CONNECTED = "connected"
    RECONNECTING = "reconnecting"
    ERROR = "error"

@dataclass
class MQTTConfig:
    """Configuración del cliente MQTT."""
    broker_host: str = "localhost"
    broker_port: int = 1883
    username: Optional[str] = None
    password: Optional[str] = None
    client_id: str = "prudencio_robot"
    keepalive: int = 60
    clean_session: bool = True
    use_ssl: bool = False
    ssl_ca_cert: Optional[str] = None
    ssl_cert_file: Optional[str] = None
    ssl_key_file: Optional[str] = None
    reconnect_delay: int = 5
    max_reconnect_attempts: int = 10

@dataclass
class MQTTMessage:
    """Estructura de mensaje MQTT."""
    topic: str
    payload: Any
    qos: MQTTQoS = MQTTQoS.AT_LEAST_ONCE
    retain: bool = False
    timestamp: datetime = None
    
    def __post_init__(self):
        if self.timestamp is None:
            self.timestamp = datetime.now()

class MQTTService:
    """
    Servicio principal para comunicación MQTT.
    
    Maneja conexiones, suscripciones, publicaciones y eventos MQTT
    para el robot Prudencio.
    """
    
    def __init__(self, config: MQTTConfig = None):
        """
        Inicializa el servicio MQTT.
        
        Args:
            config: Configuración MQTT personalizada
        """
        self.config = config or MQTTConfig()
        self.client: Optional[mqtt.Client] = None
        self.connection_state = ConnectionState.DISCONNECTED
        self.subscriptions: Dict[str, Callable] = {}
        self.message_queue: List[MQTTMessage] = []
        self.connection_callbacks: List[Callable] = []
        self.disconnection_callbacks: List[Callable] = []
        self.message_callbacks: Dict[str, List[Callable]] = {}
        self.reconnect_count = 0
        self.last_error: Optional[str] = None
        self._lock = asyncio.Lock()
        
        # Tópicos del robot Prudencio
        self.robot_topics = {
            "status": f"prudencio/{self.config.client_id}/status",
            "commands": f"prudencio/{self.config.client_id}/commands",
            "sensors": f"prudencio/{self.config.client_id}/sensors",
            "telemetry": f"prudencio/{self.config.client_id}/telemetry",
            "logs": f"prudencio/{self.config.client_id}/logs",
            "alerts": f"prudencio/{self.config.client_id}/alerts"
        }
        
        logger.info(f"MQTT Service initialized for client: {self.config.client_id}")

    async def initialize(self) -> bool:
        """
        Inicializa el cliente MQTT.
        
        Returns:
            bool: True si la inicialización fue exitosa
        """
        try:
            if not MQTT_AVAILABLE:
                logger.warning("paho-mqtt not available, using simulation mode")
                return await self._initialize_simulation_mode()
                
            # Crear cliente MQTT
            self.client = mqtt.Client(
                client_id=self.config.client_id,
                clean_session=self.config.clean_session
            )
            
            # Configurar callbacks
            self.client.on_connect = self._on_connect
            self.client.on_disconnect = self._on_disconnect
            self.client.on_message = self._on_message
            self.client.on_subscribe = self._on_subscribe
            self.client.on_unsubscribe = self._on_unsubscribe
            self.client.on_publish = self._on_publish
            
            # Configurar autenticación
            if self.config.username and self.config.password:
                self.client.username_pw_set(self.config.username, self.config.password)
                logger.debug("MQTT authentication configured")
            
            # Configurar SSL si está habilitado
            if self.config.use_ssl:
                await self._configure_ssl()
            
            logger.info("MQTT client initialized successfully")
            return True
            
        except Exception as e:
            logger.error(f"Failed to initialize MQTT client: {e}")
            self.last_error = str(e)
            self.connection_state = ConnectionState.ERROR
            return False

    async def connect(self) -> bool:
        """
        Conecta al broker MQTT.
        
        Returns:
            bool: True si la conexión fue exitosa
        """
        if not self.client:
            logger.error("MQTT client not initialized")
            return False
            
        try:
            self.connection_state = ConnectionState.CONNECTING
            logger.info(f"Connecting to MQTT broker: {self.config.broker_host}:{self.config.broker_port}")
            
            # Conectar al broker
            result = self.client.connect(
                self.config.broker_host,
                self.config.broker_port,
                self.config.keepalive
            )
            
            if result == mqtt.MQTT_ERR_SUCCESS:
                # Iniciar loop en thread separado
                self.client.loop_start()
                
                # Esperar confirmación de conexión
                timeout_count = 0
                while self.connection_state == ConnectionState.CONNECTING and timeout_count < 50:
                    await asyncio.sleep(0.1)
                    timeout_count += 1
                
                if self.connection_state == ConnectionState.CONNECTED:
                    logger.info("Successfully connected to MQTT broker")
                    await self._subscribe_default_topics()
                    return True
                else:
                    logger.error("Connection timeout")
                    return False
            else:
                logger.error(f"Failed to connect to MQTT broker: {mqtt.error_string(result)}")
                self.connection_state = ConnectionState.ERROR
                return False
                
        except Exception as e:
            logger.error(f"MQTT connection error: {e}")
            self.last_error = str(e)
            self.connection_state = ConnectionState.ERROR
            return False

    async def disconnect(self) -> bool:
        """
        Desconecta del broker MQTT.
        
        Returns:
            bool: True si la desconexión fue exitosa
        """
        try:
            if self.client and self.connection_state == ConnectionState.CONNECTED:
                logger.info("Disconnecting from MQTT broker")
                
                # Publicar mensaje de desconexión
                await self.publish_robot_status({
                    "state": "disconnecting",
                    "timestamp": datetime.now().isoformat(),
                    "reason": "Client shutdown"
                })
                
                # Desconectar
                self.client.disconnect()
                self.client.loop_stop()
                
                self.connection_state = ConnectionState.DISCONNECTED
                logger.info("Successfully disconnected from MQTT broker")
                
            return True
            
        except Exception as e:
            logger.error(f"MQTT disconnection error: {e}")
            return False

    async def publish(self, topic: str, payload: Any, qos: MQTTQoS = MQTTQoS.AT_LEAST_ONCE, 
                     retain: bool = False) -> bool:
        """
        Publica un mensaje en un tópico MQTT.
        
        Args:
            topic: Tópico de destino
            payload: Datos a enviar
            qos: Calidad de servicio
            retain: Si el mensaje debe retenerse
            
        Returns:
            bool: True si la publicación fue exitosa
        """
        try:
            if not self.client or self.connection_state != ConnectionState.CONNECTED:
                logger.warning(f"Cannot publish, MQTT not connected. Queueing message for topic: {topic}")
                
                # Añadir a cola para envío posterior
                message = MQTTMessage(topic=topic, payload=payload, qos=qos, retain=retain)
                self.message_queue.append(message)
                return False
            
            # Preparar payload
            if isinstance(payload, (dict, list)):
                json_payload = json.dumps(payload, default=str)
            else:
                json_payload = str(payload)
            
            # Publicar mensaje
            result = self.client.publish(topic, json_payload, qos.value, retain)
            
            if result.rc == mqtt.MQTT_ERR_SUCCESS:
                logger.debug(f"Message published to topic: {topic}")
                return True
            else:
                logger.error(f"Failed to publish message: {mqtt.error_string(result.rc)}")
                return False
                
        except Exception as e:
            logger.error(f"MQTT publish error for topic {topic}: {e}")
            return False

    async def subscribe(self, topic: str, callback: Callable = None, 
                       qos: MQTTQoS = MQTTQoS.AT_LEAST_ONCE) -> bool:
        """
        Se suscribe a un tópico MQTT.
        
        Args:
            topic: Tópico a suscribir
            callback: Función callback para manejar mensajes
            qos: Calidad de servicio
            
        Returns:
            bool: True si la suscripción fue exitosa
        """
        try:
            if not self.client or self.connection_state != ConnectionState.CONNECTED:
                logger.warning(f"Cannot subscribe, MQTT not connected. Topic: {topic}")
                return False
            
            # Suscribirse al tópico
            result, mid = self.client.subscribe(topic, qos.value)
            
            if result == mqtt.MQTT_ERR_SUCCESS:
                # Registrar callback si se proporciona
                if callback:
                    if topic not in self.message_callbacks:
                        self.message_callbacks[topic] = []
                    self.message_callbacks[topic].append(callback)
                
                logger.info(f"Subscribed to topic: {topic}")
                return True
            else:
                logger.error(f"Failed to subscribe to topic {topic}: {mqtt.error_string(result)}")
                return False
                
        except Exception as e:
            logger.error(f"MQTT subscribe error for topic {topic}: {e}")
            return False

    async def unsubscribe(self, topic: str) -> bool:
        """
        Se desuscribe de un tópico MQTT.
        
        Args:
            topic: Tópico a desuscribir
            
        Returns:
            bool: True si la desuscripción fue exitosa
        """
        try:
            if not self.client:
                return False
                
            result, mid = self.client.unsubscribe(topic)
            
            if result == mqtt.MQTT_ERR_SUCCESS:
                # Remover callbacks
                if topic in self.message_callbacks:
                    del self.message_callbacks[topic]
                
                logger.info(f"Unsubscribed from topic: {topic}")
                return True
            else:
                logger.error(f"Failed to unsubscribe from topic {topic}: {mqtt.error_string(result)}")
                return False
                
        except Exception as e:
            logger.error(f"MQTT unsubscribe error for topic {topic}: {e}")
            return False

    # Métodos específicos del robot Prudencio
    
    async def publish_robot_status(self, status_data: Dict[str, Any]) -> bool:
        """Publica el estado del robot."""
        return await self.publish(
            self.robot_topics["status"],
            {
                **status_data,
                "robot_id": self.config.client_id,
                "timestamp": datetime.now().isoformat()
            },
            qos=MQTTQoS.AT_LEAST_ONCE,
            retain=True
        )

    async def publish_sensor_data(self, sensor_data: Dict[str, Any]) -> bool:
        """Publica datos de sensores."""
        return await self.publish(
            self.robot_topics["sensors"],
            {
                **sensor_data,
                "robot_id": self.config.client_id,
                "timestamp": datetime.now().isoformat()
            },
            qos=MQTTQoS.AT_MOST_ONCE
        )

    async def publish_telemetry(self, telemetry_data: Dict[str, Any]) -> bool:
        """Publica datos de telemetría."""
        return await self.publish(
            self.robot_topics["telemetry"],
            {
                **telemetry_data,
                "robot_id": self.config.client_id,
                "timestamp": datetime.now().isoformat()
            },
            qos=MQTTQoS.AT_MOST_ONCE
        )

    async def publish_alert(self, alert_data: Dict[str, Any]) -> bool:
        """Publica una alerta."""
        return await self.publish(
            self.robot_topics["alerts"],
            {
                **alert_data,
                "robot_id": self.config.client_id,
                "timestamp": datetime.now().isoformat(),
                "severity": alert_data.get("severity", "warning")
            },
            qos=MQTTQoS.EXACTLY_ONCE,
            retain=True
        )

    async def subscribe_to_commands(self, command_callback: Callable) -> bool:
        """Se suscribe a comandos del robot."""
        return await self.subscribe(
            self.robot_topics["commands"],
            command_callback,
            qos=MQTTQoS.AT_LEAST_ONCE
        )

    # Métodos de callback MQTT
    
    def _on_connect(self, client, userdata, flags, rc):
        """Callback de conexión MQTT."""
        if rc == 0:
            self.connection_state = ConnectionState.CONNECTED
            self.reconnect_count = 0
            logger.info("MQTT connected successfully")
            
            # Ejecutar callbacks de conexión
            asyncio.create_task(self._execute_connection_callbacks())
        else:
            self.connection_state = ConnectionState.ERROR
            logger.error(f"MQTT connection failed with code: {rc}")

    def _on_disconnect(self, client, userdata, rc):
        """Callback de desconexión MQTT."""
        if rc != 0:
            self.connection_state = ConnectionState.RECONNECTING
            logger.warning(f"MQTT unexpected disconnection: {rc}")
            
            # Intentar reconexión automática
            asyncio.create_task(self._auto_reconnect())
        else:
            self.connection_state = ConnectionState.DISCONNECTED
            logger.info("MQTT disconnected")
        
        # Ejecutar callbacks de desconexión
        asyncio.create_task(self._execute_disconnection_callbacks())

    def _on_message(self, client, userdata, msg):
        """Callback de mensaje MQTT."""
        try:
            topic = msg.topic
            payload = msg.payload.decode('utf-8')
            
            logger.debug(f"MQTT message received on topic: {topic}")
            
            # Ejecutar callbacks específicos del tópico
            asyncio.create_task(self._execute_message_callbacks(topic, payload))
            
        except Exception as e:
            logger.error(f"Error processing MQTT message: {e}")

    def _on_subscribe(self, client, userdata, mid, granted_qos):
        """Callback de suscripción MQTT."""
        logger.debug(f"MQTT subscribed with mid: {mid}, QoS: {granted_qos}")

    def _on_unsubscribe(self, client, userdata, mid):
        """Callback de desuscripción MQTT."""
        logger.debug(f"MQTT unsubscribed with mid: {mid}")

    def _on_publish(self, client, userdata, mid):
        """Callback de publicación MQTT."""
        logger.debug(f"MQTT message published with mid: {mid}")

    # Métodos auxiliares
    
    async def _configure_ssl(self):
        """Configura SSL para conexión segura."""
        try:
            context = ssl.create_default_context(ssl.Purpose.SERVER_AUTH)
            
            if self.config.ssl_ca_cert:
                context.check_hostname = False
                context.load_verify_locations(self.config.ssl_ca_cert)
            
            if self.config.ssl_cert_file and self.config.ssl_key_file:
                context.load_cert_chain(self.config.ssl_cert_file, self.config.ssl_key_file)
            
            self.client.tls_set_context(context)
            logger.debug("SSL configuration applied")
            
        except Exception as e:
            logger.error(f"SSL configuration error: {e}")
            raise

    async def _subscribe_default_topics(self):
        """Suscribe a tópicos por defecto del robot."""
        default_topics = [
            self.robot_topics["commands"],
            f"prudencio/broadcast",
            f"prudencio/system/updates"
        ]
        
        for topic in default_topics:
            await self.subscribe(topic, self._default_message_handler)

    async def _default_message_handler(self, topic: str, payload: str):
        """Manejador por defecto de mensajes."""
        try:
            data = json.loads(payload)
            logger.info(f"Default handler - Topic: {topic}, Data: {data}")
            
            # Procesar comandos específicos
            if topic == self.robot_topics["commands"]:
                await self._process_robot_command(data)
                
        except Exception as e:
            logger.error(f"Default message handler error: {e}")

    async def _process_robot_command(self, command_data: Dict[str, Any]):
        """Procesa comandos recibidos via MQTT."""
        try:
            command_type = command_data.get("type")
            command_id = command_data.get("id", "unknown")
            
            logger.info(f"Processing robot command: {command_type} (ID: {command_id})")
            
            # Aquí se integraría con el controlador del robot
            # Por ahora solo loggear el comando
            
            # Confirmar recepción del comando
            await self.publish(
                f"{self.robot_topics['commands']}/ack",
                {
                    "command_id": command_id,
                    "status": "received",
                    "timestamp": datetime.now().isoformat()
                }
            )
            
        except Exception as e:
            logger.error(f"Robot command processing error: {e}")

    async def _execute_connection_callbacks(self):
        """Ejecuta callbacks de conexión."""
        for callback in self.connection_callbacks:
            try:
                if asyncio.iscoroutinefunction(callback):
                    await callback()
                else:
                    callback()
            except Exception as e:
                logger.error(f"Connection callback error: {e}")

    async def _execute_disconnection_callbacks(self):
        """Ejecuta callbacks de desconexión."""
        for callback in self.disconnection_callbacks:
            try:
                if asyncio.iscoroutinefunction(callback):
                    await callback()
                else:
                    callback()
            except Exception as e:
                logger.error(f"Disconnection callback error: {e}")

    async def _execute_message_callbacks(self, topic: str, payload: str):
        """Ejecuta callbacks de mensajes."""
        # Ejecutar callbacks específicos del tópico
        if topic in self.message_callbacks:
            for callback in self.message_callbacks[topic]:
                try:
                    if asyncio.iscoroutinefunction(callback):
                        await callback(topic, payload)
                    else:
                        callback(topic, payload)
                except Exception as e:
                    logger.error(f"Message callback error for topic {topic}: {e}")
        
        # Ejecutar callbacks con wildcards
        for pattern, callbacks in self.message_callbacks.items():
            if self._topic_matches_pattern(topic, pattern):
                for callback in callbacks:
                    try:
                        if asyncio.iscoroutinefunction(callback):
                            await callback(topic, payload)
                        else:
                            callback(topic, payload)
                    except Exception as e:
                        logger.error(f"Wildcard callback error for pattern {pattern}: {e}")

    def _topic_matches_pattern(self, topic: str, pattern: str) -> bool:
        """Verifica si un tópico coincide con un patrón wildcard."""
        # Implementación básica de wildcards MQTT
        if '+' in pattern or '#' in pattern:
            # Convertir patrón MQTT a regex básico
            import re
            regex_pattern = pattern.replace('+', '[^/]+').replace('#', '.*')
            return bool(re.match(f"^{regex_pattern}$", topic))
        return topic == pattern

    async def _auto_reconnect(self):
        """Maneja la reconexión automática."""
        if self.reconnect_count >= self.config.max_reconnect_attempts:
            logger.error("Max reconnection attempts reached")
            self.connection_state = ConnectionState.ERROR
            return
        
        self.reconnect_count += 1
        logger.info(f"Attempting MQTT reconnection {self.reconnect_count}/{self.config.max_reconnect_attempts}")
        
        await asyncio.sleep(self.config.reconnect_delay)
        
        try:
            if await self.connect():
                logger.info("MQTT reconnection successful")
            else:
                # Reintentar después de un delay
                await asyncio.sleep(self.config.reconnect_delay * 2)
                asyncio.create_task(self._auto_reconnect())
                
        except Exception as e:
            logger.error(f"Reconnection error: {e}")
            await asyncio.sleep(self.config.reconnect_delay * 2)
            asyncio.create_task(self._auto_reconnect())

    async def _initialize_simulation_mode(self) -> bool:
        """Inicializa modo simulación cuando MQTT no está disponible."""
        logger.info("Initializing MQTT simulation mode")
        self.connection_state = ConnectionState.CONNECTED
        
        # Simular conexión exitosa
        await asyncio.sleep(0.1)
        logger.info("MQTT simulation mode initialized")
        return True

    async def _process_queued_messages(self):
        """Procesa mensajes en cola cuando se restablece la conexión."""
        if not self.message_queue:
            return
            
        logger.info(f"Processing {len(self.message_queue)} queued messages")
        
        messages_to_send = self.message_queue.copy()
        self.message_queue.clear()
        
        for message in messages_to_send:
            success = await self.publish(
                message.topic,
                message.payload,
                message.qos,
                message.retain
            )
            
            if not success:
                # Volver a encolar si falla
                self.message_queue.append(message)

    # Métodos de gestión de callbacks
    
    def add_connection_callback(self, callback: Callable):
        """Añade callback para eventos de conexión."""
        self.connection_callbacks.append(callback)

    def add_disconnection_callback(self, callback: Callable):
        """Añade callback para eventos de desconexión."""
        self.disconnection_callbacks.append(callback)

    def remove_connection_callback(self, callback: Callable):
        """Remueve callback de conexión."""
        if callback in self.connection_callbacks:
            self.connection_callbacks.remove(callback)

    def remove_disconnection_callback(self, callback: Callable):
        """Remueve callback de desconexión."""
        if callback in self.disconnection_callbacks:
            self.disconnection_callbacks.remove(callback)

    # Métodos de información y diagnóstico
    
    def get_connection_info(self) -> Dict[str, Any]:
        """Obtiene información de la conexión MQTT."""
        return {
            "client_id": self.config.client_id,
            "broker_host": self.config.broker_host,
            "broker_port": self.config.broker_port,
            "connection_state": self.connection_state.value,
            "reconnect_count": self.reconnect_count,
            "subscriptions": list(self.subscriptions.keys()),
            "queued_messages": len(self.message_queue),
            "last_error": self.last_error,
            "mqtt_available": MQTT_AVAILABLE
        }

    def get_robot_topics(self) -> Dict[str, str]:
        """Obtiene los tópicos del robot."""
        return self.robot_topics.copy()

    def is_connected(self) -> bool:
        """Verifica si está conectado al broker MQTT."""
        return self.connection_state == ConnectionState.CONNECTED

    async def cleanup(self):
        """Limpia recursos del servicio MQTT."""
        try:
            logger.info("Cleaning up MQTT service")
            
            await self.disconnect()
            
            # Limpiar callbacks
            self.connection_callbacks.clear()
            self.disconnection_callbacks.clear()
            self.message_callbacks.clear()
            
            # Limpiar cola de mensajes
            self.message_queue.clear()
            
            self.client = None
            logger.info("MQTT service cleanup completed")
            
        except Exception as e:
            logger.error(f"MQTT cleanup error: {e}")

    def __str__(self) -> str:
        """Representación string del servicio."""
        return f"MQTTService(client_id={self.config.client_id}, state={self.connection_state.value})"

    def __repr__(self) -> str:
        """Representación detallada del servicio."""
        return (f"MQTTService(client_id='{self.config.client_id}', "
                f"broker='{self.config.broker_host}:{self.config.broker_port}', "
                f"state={self.connection_state.value}, "
                f"subscriptions={len(self.subscriptions)})")


# Instancia global del servicio MQTT
mqtt_service = None

async def get_mqtt_service(config: MQTTConfig = None) -> MQTTService:
    """
    Obtiene la instancia global del servicio MQTT.
    
    Args:
        config: Configuración MQTT opcional
        
    Returns:
        MQTTService: Instancia del servicio
    """
    global mqtt_service
    
    if mqtt_service is None:
        mqtt_service = MQTTService(config)
        await mqtt_service.initialize()
        
    return mqtt_service

async def cleanup_mqtt_service():
    """Limpia la instancia global del servicio MQTT."""
    global mqtt_service
    
    if mqtt_service:
        await mqtt_service.cleanup()
        mqtt_service = None