"""Communication service for robot messaging and data exchange."""

import asyncio
import json
import websockets
from typing import Dict, Any, List, Optional, Callable
from enum import Enum
from dataclasses import dataclass
from datetime import datetime
from backend.utils.logger import log_error, debug_print

class MessageType(Enum):
    """Message types for communication."""
    COMMAND = "command"
    STATUS = "status"
    DATA = "data"
    ERROR = "error"
    HEARTBEAT = "heartbeat"
    NOTIFICATION = "notification"

class ConnectionType(Enum):
    """Connection types."""
    WEBSOCKET = "websocket"
    HTTP = "http"
    MQTT = "mqtt"
    SERIAL = "serial"

@dataclass
class Message:
    """Communication message structure."""
    id: str
    type: MessageType
    source: str
    destination: str
    payload: Dict[str, Any]
    timestamp: datetime
    priority: int = 1

class CommunicationService:
    """Handles all communication protocols and message routing."""
    
    def __init__(self):
        self.active_connections: Dict[str, Any] = {}
        self.message_handlers: Dict[MessageType, List[Callable]] = {}
        self.message_queue: List[Message] = []
        self.is_running = False
        self.websocket_server = None
        self.message_task = None
        
        # Initialize message handlers
        for msg_type in MessageType:
            self.message_handlers[msg_type] = []
    
    async def initialize(self, websocket_port: int = 8765) -> bool:
        """Initialize communication service."""
        try:
            debug_print("Initializing communication service")
            
            # Start WebSocket server
            await self.start_websocket_server(websocket_port)
            
            # Start message processing task
            self.is_running = True
            self.message_task = asyncio.create_task(self._process_message_queue())
            
            debug_print("Communication service initialized successfully")
            return True
        except Exception as e:
            log_error(f"Failed to initialize communication service: {e}")
            return False
    
    async def start_websocket_server(self, port: int = 8765):
        """Start WebSocket server for real-time communication."""
        try:
            self.websocket_server = await websockets.serve(
                self._handle_websocket_connection,
                "localhost",
                port
            )
            debug_print(f"WebSocket server started on port {port}")
        except Exception as e:
            log_error(f"Failed to start WebSocket server: {e}")
    
    async def _handle_websocket_connection(self, websocket, path):
        """Handle incoming WebSocket connections."""
        client_id = f"ws_{id(websocket)}"
        self.active_connections[client_id] = {
            "type": ConnectionType.WEBSOCKET,
            "connection": websocket,
            "connected_at": datetime.now()
        }
        
        debug_print(f"New WebSocket connection: {client_id}")
        
        try:
            await self._send_message_direct(websocket, {
                "type": "connection_established",
                "client_id": client_id,
                "timestamp": datetime.now().isoformat()
            })
            
            async for message in websocket:
                await self._handle_incoming_message(client_id, message)
                
        except websockets.exceptions.ConnectionClosed:
            debug_print(f"WebSocket connection closed: {client_id}")
        except Exception as e:
            log_error(f"WebSocket error for {client_id}: {e}")
        finally:
            if client_id in self.active_connections:
                del self.active_connections[client_id]
    
    async def _handle_incoming_message(self, client_id: str, raw_message: str):
        """Handle incoming message from client."""
        try:
            data = json.loads(raw_message)
            
            message = Message(
                id=data.get("id", f"msg_{datetime.now().timestamp()}"),
                type=MessageType(data.get("type", "data")),
                source=client_id,
                destination=data.get("destination", "robot"),
                payload=data.get("payload", {}),
                timestamp=datetime.now(),
                priority=data.get("priority", 1)
            )
            
            await self.queue_message(message)
            
        except json.JSONDecodeError:
            log_error(f"Invalid JSON message from {client_id}: {raw_message}")
        except Exception as e:
            log_error(f"Error handling message from {client_id}: {e}")
    
    async def _send_message_direct(self, websocket, message: Dict[str, Any]):
        """Send message directly to WebSocket."""
        try:
            await websocket.send(json.dumps(message))
        except Exception as e:
            log_error(f"Failed to send WebSocket message: {e}")
    
    async def queue_message(self, message: Message):
        """Add message to processing queue."""
        self.message_queue.append(message)
        # Sort by priority (higher priority first)
        self.message_queue.sort(key=lambda x: x.priority, reverse=True)
    
    async def _process_message_queue(self):
        """Process queued messages."""
        while self.is_running:
            try:
                if self.message_queue:
                    message = self.message_queue.pop(0)
                    await self._process_message(message)
                else:
                    await asyncio.sleep(0.1)  # Short sleep when no messages
            except Exception as e:
                log_error(f"Error processing message queue: {e}")
                await asyncio.sleep(1)
    
    async def _process_message(self, message: Message):
        """Process individual message."""
        try:
            debug_print(f"Processing message: {message.type.value} from {message.source}")
            
            # Call registered handlers for this message type
            handlers = self.message_handlers.get(message.type, [])
            for handler in handlers:
                try:
                    await handler(message)
                except Exception as e:
                    log_error(f"Handler error for {message.type.value}: {e}")
            
            # Send response if needed
            if message.destination != "robot":
                await self._route_message(message)
                
        except Exception as e:
            log_error(f"Error processing message {message.id}: {e}")
    
    async def _route_message(self, message: Message):
        """Route message to destination."""
        try:
            destination_conn = self.active_connections.get(message.destination)
            if destination_conn:
                if destination_conn["type"] == ConnectionType.WEBSOCKET:
                    await self._send_message_direct(
                        destination_conn["connection"],
                        {
                            "id": message.id,
                            "type": message.type.value,
                            "source": message.source,
                            "payload": message.payload,
                            "timestamp": message.timestamp.isoformat()
                        }
                    )
            else:
                debug_print(f"Destination not found: {message.destination}")
        except Exception as e:
            log_error(f"Error routing message to {message.destination}: {e}")
    
    def register_handler(self, message_type: MessageType, handler: Callable):
        """Register message handler for specific message type."""
        self.message_handlers[message_type].append(handler)
        debug_print(f"Registered handler for {message_type.value}")
    
    def unregister_handler(self, message_type: MessageType, handler: Callable):
        """Unregister message handler."""
        if handler in self.message_handlers[message_type]:
            self.message_handlers[message_type].remove(handler)
            debug_print(f"Unregistered handler for {message_type.value}")
    
    async def broadcast_message(self, message_type: MessageType, payload: Dict[str, Any]):
        """Broadcast message to all connected clients."""
        try:
            message_data = {
                "id": f"broadcast_{datetime.now().timestamp()}",
                "type": message_type.value,
                "source": "robot",
                "payload": payload,
                "timestamp": datetime.now().isoformat()
            }
            
            for client_id, conn_info in self.active_connections.items():
                if conn_info["type"] == ConnectionType.WEBSOCKET:
                    await self._send_message_direct(
                        conn_info["connection"],
                        message_data
                    )
            
            debug_print(f"Broadcasted {message_type.value} to {len(self.active_connections)} clients")
            
        except Exception as e:
            log_error(f"Error broadcasting message: {e}")
    
    async def send_to_client(self, client_id: str, message_type: MessageType, payload: Dict[str, Any]):
        """Send message to specific client."""
        try:
            conn_info = self.active_connections.get(client_id)
            if not conn_info:
                log_error(f"Client not found: {client_id}")
                return False
            
            message_data = {
                "id": f"direct_{datetime.now().timestamp()}",
                "type": message_type.value,
                "source": "robot",
                "destination": client_id,
                "payload": payload,
                "timestamp": datetime.now().isoformat()
            }
            
            if conn_info["type"] == ConnectionType.WEBSOCKET:
                await self._send_message_direct(conn_info["connection"], message_data)
            
            return True
            
        except Exception as e:
            log_error(f"Error sending message to {client_id}: {e}")
            return False
    
    def get_connection_status(self) -> Dict[str, Any]:
        """Get status of all connections."""
        return {
            "total_connections": len(self.active_connections),
            "connections": {
                client_id: {
                    "type": info["type"].value,
                    "connected_at": info["connected_at"].isoformat()
                }
                for client_id, info in self.active_connections.items()
            },
            "message_queue_size": len(self.message_queue),
            "is_running": self.is_running
        }
    
    async def shutdown(self):
        """Shutdown communication service."""
        debug_print("Shutting down communication service")
        
        self.is_running = False
        
        # Cancel message processing task
        if self.message_task:
            self.message_task.cancel()
            try:
                await self.message_task
            except asyncio.CancelledError:
                pass
        
        # Close WebSocket server
        if self.websocket_server:
            self.websocket_server.close()
            await self.websocket_server.wait_closed()
        
        # Close all connections
        for client_id, conn_info in self.active_connections.items():
            if conn_info["type"] == ConnectionType.WEBSOCKET:
                await conn_info["connection"].close()
        
        self.active_connections.clear()
        debug_print("Communication service shutdown complete")
