"""
WebSocket handler implementation.

This module provides a WebSocket server implementation that can handle multiple client
connections, broadcast messages, and integrate with FastAPI. It inherits from the base
MessageHandler class to maintain a consistent interface with other handlers.
"""

import asyncio
import json
import uuid
from collections import defaultdict
from datetime import datetime
from typing import Any, Dict, List, Optional, Set, Union, Callable
from abc import ABC, abstractmethod

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, status
from fastapi.websockets import WebSocketState
from pydantic import BaseModel, Field, ValidationError

from backend.config import get_config
from backend.handlers.base_handler import (
    ConnectionError, JsonDict, MessageHandler, 
    MessageValidationError, message_handler_method
)
from backend.utils.logger import get_logger, log_context, log_duration
from backend.handlers.ws.connection_manager import ConnectionManager

# Get a logger for this module
logger = get_logger(__name__)


class WebSocketConnectionError(ConnectionError):
    """Exception raised for WebSocket connection errors."""
    pass


class WebSocketMessage(BaseModel):
    """Base model for WebSocket messages."""
    type: str = Field(..., description="Message type")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()), description="Unique message ID")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="Message timestamp")


class WebSocketCommand(WebSocketMessage):
    """Model for command messages sent to clients."""
    type: str = "command"
    command: str = Field(..., description="Command to execute")
    params: Dict[str, Any] = Field(default_factory=dict, description="Command parameters")


class WebSocketEvent(WebSocketMessage):
    """Model for event messages sent from server to clients."""
    type: str = "event"
    event: str = Field(..., description="Event name")
    data: Dict[str, Any] = Field(default_factory=dict, description="Event data")


class WebSocketError(WebSocketMessage):
    """Model for error messages."""
    type: str = "error"
    code: int = Field(..., description="Error code")
    message: str = Field(..., description="Error message")
    details: Optional[Dict[str, Any]] = Field(default=None, description="Error details")


class WebSocketStateError(Exception):
    """Exception raised for clients in invalid states."""
    pass


class WSClient:
    """
    Represents a connected WebSocket client.
    
    This class encapsulates a client connection, providing methods to
    send messages, track state, and handle reconnections.
    """
    
    def __init__(self, websocket: WebSocket, client_id: Optional[str] = None):
        """
        Initialize a WebSocket client.
        
        Args:
            websocket: The WebSocket connection
            client_id: Unique client identifier. If None, generates a UUID.
        """
        self.websocket = websocket
        self.client_id = client_id or str(uuid.uuid4())
        self.connected = False
        self.last_activity = datetime.utcnow()
        self.subscribed_topics: Set[str] = set()
        self._message_queue: List[Dict[str, Any]] = []  # Cola de mensajes si cliente está desconectado
        self._queue_lock = asyncio.Lock()
    
    async def connect(self) -> bool:
        """
        Accept the WebSocket connection.
        
        Returns:
            True if connection was successful, False otherwise
        """
        if self.connected:
            return True
            
        try:
            await self.websocket.accept()
            self.connected = True
            self.last_activity = datetime.utcnow()
            logger.info(f"Client {self.client_id} connected")
            return True
        except Exception as e:
            logger.error(f"Failed to accept WebSocket connection: {e}")
            return False
    
    async def disconnect(self, code: int = status.WS_1000_NORMAL_CLOSURE) -> None:
        """
        Close the WebSocket connection.
        
        Args:
            code: WebSocket close code
            
        Returns:
            None
        """
        if not self.connected:
            return
            
        try:
            await self.websocket.close(code=code)
        except Exception as e:
            logger.error(f"Error closing WebSocket connection: {e}")
        finally:
            self.connected = False
            logger.info(f"Client {self.client_id} disconnected")
    
    async def send_message(self, message: Union[str, bytes, Dict[str, Any]]) -> bool:
        """
        Send a message to the client.
        
        Args:
            message: Message to send
            
        Returns:
            True if message was sent successfully, False otherwise
            
        Raises:
            WebSocketStateError: If client is not connected
        """
        if not self.connected:
            logger.warning(f"Cannot send message to disconnected client {self.client_id}")
            async with self._queue_lock:
                if isinstance(message, (str, bytes)):
                    # Intentar parsear a JSON para conservar estructura en cola
                    try:
                        if isinstance(message, bytes):
                            message = message.decode('utf-8')
                        message_dict = json.loads(message)
                        self._message_queue.append(message_dict)
                    except (json.JSONDecodeError, UnicodeDecodeError):
                        # Si no es JSON, se encola como string crudo
                        self._message_queue.append({"data": message})
                else:
                    self._message_queue.append(message)
            logger.debug(f"Message queued for client {self.client_id}")
            return False
            
        try:
            if isinstance(message, bytes):
                await self.websocket.send_bytes(message)
            elif isinstance(message, str):
                await self.websocket.send_text(message)
            elif isinstance(message, dict):
                await self.websocket.send_json(message)
            else:
                raise ValueError(f"Unsupported message type: {type(message)}")
                
            self.last_activity = datetime.utcnow()
            return True
        except Exception as e:
            logger.error(f"Error sending message to client {self.client_id}: {e}")
            self.connected = False
            return False
    
    async def send_queued_messages(self) -> int:
        """
        Send any queued messages to the client.
        
        Returns:
            Number of messages sent
        """
        if not self.connected:
            return 0
            
        send_count = 0
        async with self._queue_lock:
            queue = self._message_queue.copy()
            self._message_queue.clear()
            
        for message in queue:
            success = await self.send_message(message)
            if success:
                send_count += 1
            else:
                # If we fail to send, stop and requeue the rest
                async with self._queue_lock:
                    self._message_queue = queue[queue.index(message):]
                break
                
        return send_count
    
    async def subscribe(self, topic: str) -> None:
        """
        Subscribe the client to a topic.
        
        Args:
            topic: Topic to subscribe to
            
        Returns:
            None
        """
        self.subscribed_topics.add(topic)
    
    async def unsubscribe(self, topic: str) -> None:
        """
        Unsubscribe the client from a topic.
        
        Args:
            topic: Topic to unsubscribe from
            
        Returns:
            None
        """
        if topic in self.subscribed_topics:
            self.subscribed_topics.remove(topic)
    
    def is_subscribed(self, topic: str) -> bool:
        """
        Check if the client is subscribed to a topic.
        
        Args:
            topic: Topic to check
            
        Returns:
            True if subscribed, False otherwise
        """
        return topic in self.subscribed_topics
    
    def is_connected(self) -> bool:
        """
        Check if the client is still connected.
        
        Returns:
            True if connected, False otherwise
        """
        if not self.connected:
            return False
            
        # Check the WebSocket state
        if self.websocket.client_state == WebSocketState.DISCONNECTED:
            self.connected = False
            return False
            
        return True
    
    def __str__(self) -> str:
        """String representation of the client."""
        state = "connected" if self.connected else "disconnected"
        topics = len(self.subscribed_topics)
        return f"WSClient({self.client_id}, {state}, topics={topics})"


class WebSocketHandlerBase(ABC):
    @abstractmethod
    async def connect(self): pass
    @abstractmethod
    async def disconnect(self): pass
    @abstractmethod
    async def send_message(self, message): pass


class WebSocketHandler(WebSocketHandlerBase):
    def __init__(self, app=None):
        self.app = app
        self.active_connections: Dict[str, WebSocket] = {}
        self.client_data: Dict[str, WSClient] = {}
        self.message_queue: List[Dict[str, Any]] = []
        self.max_connections = 100
        self.max_message_queue = 1000
        self._lock = asyncio.Lock()
        
        logger.info("WebSocket handler initialized")

    async def connect(self, websocket: WebSocket, client_id: str = None) -> str:
        """
        Establece una nueva conexión WebSocket.
        
        Args:
            websocket: Conexión WebSocket
            client_id: ID opcional del cliente
            
        Returns:
            str: ID del cliente conectado
        """
        try:
            await websocket.accept()
            
            # Generar ID si no se proporciona
            if not client_id:
                client_id = f"client_{len(self.active_connections)}_{int(datetime.now().timestamp())}"
            
            # Verificar límite de conexiones
            if len(self.active_connections) >= self.max_connections:
                await websocket.close(code=1008, reason="Server full")
                raise ConnectionError("Maximum connections reached")
            
            async with self._lock:
                # Guardar conexión
                self.active_connections[client_id] = websocket
                
                # Crear datos del cliente
                self.client_data[client_id] = WSClient(
                    client_id=client_id,
                    websocket=websocket,
                    connection_time=datetime.now()
                )
                
            logger.info(f"WebSocket client {client_id} connected. Active connections: {len(self.active_connections)}")
            
            # Enviar mensaje de bienvenida
            await self.send_message(client_id, {
                "type": "connection_established",
                "client_id": client_id,
                "server_time": datetime.now().isoformat(),
                "message": "Successfully connected to Prudencio WebSocket server"
            })
            
            return client_id
            
        except Exception as e:
            logger.error(f"Failed to connect WebSocket client {client_id}: {e}")
            raise

    async def disconnect(self, client_id: str = None, websocket: WebSocket = None):
        """
        Desconecta un cliente WebSocket.
        
        Args:
            client_id: ID del cliente a desconectar
            websocket: WebSocket a desconectar (alternativo al client_id)
        """
        try:
            # Encontrar cliente por websocket si no hay client_id
            if not client_id and websocket:
                for cid, ws in self.active_connections.items():
                    if ws == websocket:
                        client_id = cid
                        break
            
            if not client_id:
                logger.warning("No client_id provided for disconnection")
                return
                
            async with self._lock:
                # Remover de conexiones activas
                if client_id in self.active_connections:
                    websocket = self.active_connections.pop(client_id)
                    
                    # Cerrar websocket si aún está abierto
                    try:
                        if websocket.client_state != WebSocketState.DISCONNECTED:
                            await websocket.close()
                    except Exception as close_error:
                        logger.warning(f"Error closing websocket for {client_id}: {close_error}")
                
                # Remover datos del cliente
                if client_id in self.client_data:
                    client = self.client_data.pop(client_id)
                    client.is_connected = False
                    client.disconnection_time = datetime.now()
                    
            logger.info(f"WebSocket client {client_id} disconnected. Active connections: {len(self.active_connections)}")
            
        except Exception as e:
            logger.error(f"Failed to disconnect WebSocket client {client_id}: {e}")

    async def send_message(self, client_id: str, message: Dict[str, Any]):
        """
        Envía un mensaje a un cliente específico.
        
        Args:
            client_id: ID del cliente destinatario
            message: Mensaje a enviar
        """
        try:
            if client_id not in self.active_connections:
                logger.warning(f"Client {client_id} not found for message sending")
                return False
                
            websocket = self.active_connections[client_id]
            
            # Verificar estado de la conexión
            if websocket.client_state == WebSocketState.DISCONNECTED:
                logger.warning(f"Client {client_id} is disconnected")
                await self.disconnect(client_id)
                return False
            
            # Añadir metadatos al mensaje
            full_message = {
                **message,
                "timestamp": datetime.now().isoformat(),
                "server_id": "prudencio_server",
                "client_id": client_id
            }
            
            # Enviar mensaje
            await websocket.send_json(full_message)
            
            # Actualizar estadísticas del cliente
            if client_id in self.client_data:
                self.client_data[client_id].messages_sent += 1
                self.client_data[client_id].last_activity = datetime.now()
            
            logger.debug(f"Message sent to client {client_id}: {message.get('type', 'unknown')}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to send message to client {client_id}: {e}")
            await self.disconnect(client_id)
            return False

    async def broadcast(self, message: Dict[str, Any], exclude_clients: List[str] = None) -> int:
        """
        Envía un mensaje a todos los clientes conectados.
        
        Args:
            message: Mensaje a broadcast
            exclude_clients: Lista de clientes a excluir
            
        Returns:
            int: Número de clientes que recibieron el mensaje
        """
        exclude_clients = exclude_clients or []
        sent_count = 0
        
        # Crear lista de clientes a enviar
        target_clients = [
            client_id for client_id in self.active_connections.keys()
            if client_id not in exclude_clients
        ]
        
        # Añadir metadatos de broadcast
        broadcast_message = {
            **message,
            "type": message.get("type", "broadcast"),
            "broadcast": True,
            "timestamp": datetime.now().isoformat(),
            "target_count": len(target_clients)
        }
        
        # Enviar a todos los clientes objetivo
        for client_id in target_clients:
            try:
                success = await self.send_message(client_id, broadcast_message)
                if success:
                    sent_count += 1
            except Exception as e:
                logger.error(f"Broadcast failed for client {client_id}: {e}")
        
        logger.info(f"Broadcast sent to {sent_count}/{len(target_clients)} clients")
        return sent_count

    # Métodos adicionales para manejo avanzado
    
    async def send_to_topic(self, topic: str, message: Dict[str, Any]) -> int:
        """
        Envía mensaje a todos los clientes suscritos a un tópico.
        
        Args:
            topic: Tópico al que enviar
            message: Mensaje a enviar
            
        Returns:
            int: Número de clientes que recibieron el mensaje
        """
        sent_count = 0
        
        for client_id, client_data in self.client_data.items():
            if topic in client_data.subscribed_topics:
                try:
                    topic_message = {
                        **message,
                        "topic": topic,
                        "type": message.get("type", "topic_message")
                    }
                    
                    success = await self.send_message(client_id, topic_message)
                    if success:
                        sent_count += 1
                        
                except Exception as e:
                    logger.error(f"Topic message failed for client {client_id}: {e}")
        
        logger.debug(f"Topic '{topic}' message sent to {sent_count} clients")
        return sent_count

    async def subscribe_client(self, client_id: str, topic: str) -> bool:
        """
        Suscribe un cliente a un tópico.
        
        Args:
            client_id: ID del cliente
            topic: Tópico a suscribir
            
        Returns:
            bool: True si la suscripción fue exitosa
        """
        try:
            if client_id in self.client_data:
                self.client_data[client_id].subscribed_topics.add(topic)
                logger.debug(f"Client {client_id} subscribed to topic '{topic}'")
                
                # Confirmar suscripción
                await self.send_message(client_id, {
                    "type": "subscription_confirmed",
                    "topic": topic,
                    "message": f"Successfully subscribed to {topic}"
                })
                
                return True
            else:
                logger.warning(f"Client {client_id} not found for topic subscription")
                return False
                
        except Exception as e:
            logger.error(f"Failed to subscribe client {client_id} to topic {topic}: {e}")
            return False

    async def unsubscribe_client(self, client_id: str, topic: str) -> bool:
        """
        Desuscribe un cliente de un tópico.
        
        Args:
            client_id: ID del cliente
            topic: Tópico a desuscribir
            
        Returns:
            bool: True si la desuscripción fue exitosa
        """
        try:
            if client_id in self.client_data:
                self.client_data[client_id].subscribed_topics.discard(topic)
                logger.debug(f"Client {client_id} unsubscribed from topic '{topic}'")
                
                # Confirmar desuscripción
                await self.send_message(client_id, {
                    "type": "unsubscription_confirmed", 
                    "topic": topic,
                    "message": f"Successfully unsubscribed from {topic}"
                })
                
                return True
            else:
                logger.warning(f"Client {client_id} not found for topic unsubscription")
                return False
                
        except Exception as e:
            logger.error(f"Failed to unsubscribe client {client_id} from topic {topic}: {e}")
            return False

    def get_connected_clients(self) -> List[Dict[str, Any]]:
        """
        Obtiene lista de clientes conectados.
        
        Returns:
            List[Dict]: Lista de información de clientes
        """
        clients = []
        for client_id, client_data in self.client_data.items():
            if client_data.is_connected:
                clients.append({
                    "client_id": client_id,
                    "connection_time": client_data.connection_time.isoformat(),
                    "last_activity": client_data.last_activity.isoformat(),
                    "messages_sent": client_data.messages_sent,
                    "messages_received": client_data.messages_received,
                    "subscribed_topics": list(client_data.subscribed_topics)
                })
        return clients

    def get_connection_stats(self) -> Dict[str, Any]:
        """
        Obtiene estadísticas de conexiones.
        
        Returns:
            Dict: Estadísticas del servidor WebSocket
        """
        return {
            "active_connections": len(self.active_connections),
            "total_clients": len(self.client_data),
            "max_connections": self.max_connections,
            "message_queue_size": len(self.message_queue),
            "max_message_queue": self.max_message_queue,
            "server_uptime": datetime.now().isoformat()
        }

    async def cleanup_inactive_connections(self, timeout_minutes: int = 30):
        """
        Limpia conexiones inactivas.
        
        Args:
            timeout_minutes: Tiempo límite de inactividad en minutos
        """
        try:
            current_time = datetime.now()
            timeout_delta = timedelta(minutes=timeout_minutes)
            inactive_clients = []
            
            for client_id, client_data in self.client_data.items():
                if current_time - client_data.last_activity > timeout_delta:
                    inactive_clients.append(client_id)
            
            for client_id in inactive_clients:
                logger.info(f"Cleaning up inactive client: {client_id}")
                await self.disconnect(client_id)
                
            if inactive_clients:
                logger.info(f"Cleaned up {len(inactive_clients)} inactive connections")
                
        except Exception as e:
            logger.error(f"Failed to cleanup inactive connections: {e}")

    async def broadcast_to_topic(self, topic, message):
        # Implementa la lógica real aquí
        return 0

    async def shutdown(self):
        """
        Cierra todas las conexiones WebSocket y libera recursos.
        """
        # Si tienes lógica para cerrar conexiones, agrégala aquí
        pass  # O simplemente deja el método vacío si no es necesario
