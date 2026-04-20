"""
Base message handler implementation - Enhanced Version.

This module provides a comprehensive base class for all message handlers with
advanced functionality including connection management, message processing,
error handling, retry mechanisms, and metrics collection.

Author: YoyobubuXD
Version: 2.0.0
Date: 2025
"""

import abc
import asyncio
import functools
import json
import time
from typing import Any, Callable, Dict, List, Optional, Type, Union
import weakref
from datetime import datetime, timedelta
from collections import defaultdict

from backend.utils.logger import get_logger, log_context, log_duration, handle_exception

# Type aliases for clarity
MessageCallback = Callable[[str, bytes], None]
ErrorCallback = Callable[[Exception], None]
ConnectionCallback = Callable[[bool], None]
JsonDict = Dict[str, Any]

# Get a logger for this module
logger = get_logger(__name__)


class MessageValidationError(Exception):
    """Raised when a message fails validation."""
    pass


class ConnectionError(Exception):
    """Raised when a connection cannot be established or is lost."""
    pass


class HandlerTimeoutError(Exception):
    """Raised when an operation times out."""
    pass


class MessageHandlerRegistry:
    """Registry for managing message handler instances."""
    
    _handlers = weakref.WeakValueDictionary()
    _stats = defaultdict(lambda: {'created': 0, 'connected': 0, 'errors': 0})
    
    @classmethod
    def register(cls, handler_instance):
        """Register a handler instance."""
        cls._handlers[handler_instance.name] = handler_instance
        cls._stats[handler_instance.__class__.__name__]['created'] += 1
    
    @classmethod
    def unregister(cls, handler_name: str):
        """Unregister a handler instance."""
        if handler_name in cls._handlers:
            del cls._handlers[handler_name]
    
    @classmethod
    def get_handler(cls, name: str):
        """Get a handler by name."""
        return cls._handlers.get(name)
    
    @classmethod
    def get_all_handlers(cls):
        """Get all registered handlers."""
        return list(cls._handlers.values())
    
    @classmethod
    def get_stats(cls):
        """Get registry statistics."""
        return dict(cls._stats)


class MessageHandler(abc.ABC):
    """
    Abstract base class for all message handlers.
    
    This class defines the interface that all message handlers must implement,
    along with common utility methods for message handling, connection management,
    error handling, and metrics collection.
    """
    
    def __init__(
        self, 
        name: str = "handler",
        max_retries: int = 3,
        retry_delay: float = 1.0,
        timeout: float = 30.0,
        enable_metrics: bool = True
    ):
        """
        Initialize the message handler.
        
        Args:
            name: Name for this handler instance (for logging)
            max_retries: Maximum number of retry attempts for operations
            retry_delay: Initial delay between retries in seconds
            timeout: Default timeout for operations in seconds
            enable_metrics: Whether to collect metrics
        """
        self.name = name
        self.logger = get_logger(f"{__name__}.{name}")
        self.max_retries = max_retries
        self.retry_delay = retry_delay
        self.timeout = timeout
        self.enable_metrics = enable_metrics
        
        # Callbacks
        self._message_callback: Optional[MessageCallback] = None
        self._error_callback: Optional[ErrorCallback] = None
        self._connection_callback: Optional[ConnectionCallback] = None
        
        # Connection state
        self._connected = False
        self._connecting = False
        self._stopping = False
        self._last_error: Optional[Exception] = None
        self._last_connection_time: Optional[float] = None
        self._connection_attempts = 0
        
        # Métricas internas para observabilidad básica
        self._metrics = {
            'messages_sent': 0,
            'messages_received': 0,
            'errors': 0,
            'connection_attempts': 0,
            'total_uptime': 0.0,
            'last_activity': None
        }
        self._start_time = time.time()
        
        # Cola de mensajes para reenviar si estamos desconectados
        self._message_queue: List[Dict[str, Any]] = []
        self._max_queue_size = 1000
        
        # Tareas de background registradas para limpieza ordenada
        self._background_tasks: List[asyncio.Task] = []
        self._cleanup_callbacks: List[Callable] = []
        
        # Register this handler
        MessageHandlerRegistry.register(self)
        
        self.logger.info(f"Message handler '{name}' initialized with timeout={timeout}s, retries={max_retries}")
    
    @property
    def is_connected(self) -> bool:
        """Check if the handler is currently connected."""
        return self._connected
    
    @property
    def is_connecting(self) -> bool:
        """Check if the handler is currently attempting to connect."""
        return self._connecting
    
    @property
    def last_error(self) -> Optional[Exception]:
        """Get the last error that occurred."""
        return self._last_error
    
    @property
    def connection_attempts(self) -> int:
        """Get the number of connection attempts."""
        return self._connection_attempts
    
    @property
    def metrics(self) -> Dict[str, Any]:
        """Get handler metrics."""
        if self.enable_metrics:
            current_time = time.time()
            uptime = current_time - self._start_time
            return {
                **self._metrics,
                'current_uptime': uptime,
                'is_connected': self._connected,
                'queue_size': len(self._message_queue)
            }
        return {}
    
    # Abstract methods that must be implemented by subclasses
    
    @abc.abstractmethod
    async def _connect_impl(self) -> bool:
        """
        Implementation-specific connection logic.
        
        Returns:
            True if connection was successful, False otherwise
        """
        pass
    
    @abc.abstractmethod
    async def _disconnect_impl(self) -> bool:
        """
        Implementation-specific disconnection logic.
        
        Returns:
            True if disconnection was successful, False otherwise
        """
        pass
    
    @abc.abstractmethod
    async def _send_message_impl(self, topic: str, payload: bytes) -> bool:
        """
        Implementation-specific message sending logic.
        
        Args:
            topic: Topic or channel to publish to
            payload: Message payload as bytes
            
        Returns:
            True if message was sent successfully, False otherwise
        """
        pass
    
    # Public interface methods
    
    async def connect(self, timeout: Optional[float] = None) -> bool:
        """
        Connect to the message source.
        
        Args:
            timeout: Optional timeout override
            
        Returns:
            True if connection was successful, False otherwise
        """
        if self._connected:
            self.logger.debug("Already connected")
            return True
        
        if self._connecting:
            self.logger.debug("Connection attempt already in progress")
            return False
        
        timeout = timeout or self.timeout
        self._connecting = True
        
        try:
            self.logger.info(f"Attempting to connect (timeout={timeout}s)")
            
            # Use asyncio.wait_for for timeout handling
            result = await asyncio.wait_for(
                self._retry_with_backoff(self._connect_impl),
                timeout=timeout
            )
            
            if result:
                self._connected = True
                self._last_connection_time = time.time()
                self._record_connection_attempt(success=True)
                self.logger.info("Successfully connected")
                
                # Trigger connection callback
                if self._connection_callback:
                    try:
                        self._connection_callback(True)
                    except Exception as e:
                        self.logger.error(f"Error in connection callback: {e}")
                
                # Process queued messages
                await self._process_message_queue()
                
            return result
            
        except asyncio.TimeoutError:
            error = HandlerTimeoutError(f"Connection timeout after {timeout}s")
            self._handle_error(error)
            self.logger.error(f"Connection timeout after {timeout}s")
            return False
        except Exception as e:
            self._handle_error(e)
            self.logger.error(f"Connection failed: {e}")
            return False
        finally:
            self._connecting = False
    
    async def disconnect(self) -> bool:
        """
        Disconnect from the message source.
        
        Returns:
            True if disconnection was successful, False otherwise
        """
        if not self._connected:
            self.logger.debug("Already disconnected")
            return True
        
        self._stopping = True
        
        try:
            self.logger.info("Disconnecting...")
            
            # Cancel background tasks
            await self._cancel_background_tasks()
            
            # Disconnect implementation
            result = await self._disconnect_impl()
            
            if result:
                self._connected = False
                self.logger.info("Successfully disconnected")
                
                # Trigger connection callback
                if self._connection_callback:
                    try:
                        self._connection_callback(False)
                    except Exception as e:
                        self.logger.error(f"Error in connection callback: {e}")
            
            return result
            
        except Exception as e:
            self._handle_error(e)
            self.logger.error(f"Disconnect failed: {e}")
            return False
        finally:
            self._stopping = False
    
    async def send_message(
        self, 
        topic: str, 
        payload: Union[str, bytes, JsonDict],
        priority: int = 5,
        queue_if_disconnected: bool = True
    ) -> bool:
        """
        Send a message to the specified topic.
        
        Args:
            topic: Topic or channel to publish to
            payload: Message payload as string, bytes, or JSON-serializable dict
            priority: Message priority (1-10, lower is higher priority)
            queue_if_disconnected: Whether to queue the message if disconnected
            
        Returns:
            True if message was sent successfully, False otherwise
        """
        if not self._connected:
            if queue_if_disconnected:
                return self._queue_message(topic, payload, priority)
            else:
                raise ConnectionError("Not connected and queuing is disabled")
        
        try:
            formatted_payload = self._format_payload(payload)
            result = await self._send_message_impl(topic, formatted_payload)
            
            if result and self.enable_metrics:
                self._metrics['messages_sent'] += 1
                self._metrics['last_activity'] = time.time()
            
            return result
            
        except Exception as e:
            self._handle_error(e)
            self.logger.error(f"Failed to send message to {topic}: {e}")
            return False
    
    # Callback management
    
    def set_message_callback(self, callback: MessageCallback) -> None:
        """Set a callback function to be called when a message is received."""
        self._message_callback = callback
        self.logger.debug("Message callback set")
    
    def set_error_callback(self, callback: ErrorCallback) -> None:
        """Set a callback function to be called when an error occurs."""
        self._error_callback = callback
        self.logger.debug("Error callback set")
    
    def set_connection_callback(self, callback: ConnectionCallback) -> None:
        """Set a callback function to be called when connection status changes."""
        self._connection_callback = callback
        self.logger.debug("Connection callback set")
    
    # Health and monitoring
    
    def health_check(self) -> Dict[str, Any]:
        """Perform a health check and return status information."""
        current_time = time.time()
        last_activity = self._metrics.get('last_activity')
        time_since_activity = current_time - last_activity if last_activity else None
        
        return {
            'name': self.name,
            'connected': self._connected,
            'connecting': self._connecting,
            'last_error': str(self._last_error) if self._last_error else None,
            'connection_attempts': self._connection_attempts,
            'uptime': current_time - self._start_time,
            'time_since_last_activity': time_since_activity,
            'queue_size': len(self._message_queue),
            'metrics': self.metrics if self.enable_metrics else {}
        }
    
    async def ping(self, timeout: float = 5.0) -> bool:
        """
        Ping the connection to check if it's alive.
        
        Args:
            timeout: Timeout for the ping operation
            
        Returns:
            True if ping was successful, False otherwise
        """
        if not self._connected:
            return False
        
        try:
            # Default implementation - subclasses can override
            return True
        except Exception as e:
            self.logger.warning(f"Ping failed: {e}")
            return False
    
    # Utility and helper methods
    
    def _handle_message(self, topic: str, payload: bytes) -> None:
        """Handle received messages and dispatch to callback."""
        if self.enable_metrics:
            self._metrics['messages_received'] += 1
            self._metrics['last_activity'] = time.time()
        
        if self._message_callback:
            try:
                self._message_callback(topic, payload)
            except Exception as e:
                self.logger.error(f"Error in message callback: {e}", exc_info=True)
                self._handle_error(e)
    
    def _handle_error(self, error: Exception) -> None:
        """Handle errors and dispatch to callback."""
        self._last_error = error
        
        if self.enable_metrics:
            self._metrics['errors'] += 1
        
        if self._error_callback:
            try:
                self._error_callback(error)
            except Exception as e:
                self.logger.error(f"Error in error callback: {e}", exc_info=True)
    
    def _format_payload(self, payload: Union[str, bytes, JsonDict]) -> bytes:
        """Format the payload as bytes for sending."""
        if isinstance(payload, bytes):
            return payload
        elif isinstance(payload, str):
            return payload.encode('utf-8')
        elif isinstance(payload, dict):
            try:
                return json.dumps(payload).encode('utf-8')
            except (TypeError, ValueError) as e:
                raise ValueError(f"Cannot serialize payload to JSON: {e}") from e
        else:
            raise ValueError(f"Unsupported payload type: {type(payload)}")
    
    def _validate_json_message(self, payload: bytes) -> JsonDict:
        """Validate and parse a JSON message."""
        try:
            payload_str = payload.decode('utf-8')
            data = json.loads(payload_str)
            
            if not isinstance(data, dict):
                raise MessageValidationError(f"Expected a JSON object, got {type(data).__name__}")
                
            return data
        except json.JSONDecodeError as e:
            raise MessageValidationError(f"Invalid JSON: {e}") from e
        except UnicodeDecodeError as e:
            raise MessageValidationError(f"Cannot decode payload as UTF-8: {e}") from e
    
    def _record_connection_attempt(self, success: bool = True) -> None:
        """Record a connection attempt for metrics."""
        self._connection_attempts += 1
        if self.enable_metrics:
            self._metrics['connection_attempts'] += 1
        if success:
            self._last_connection_time = time.time()
    
    def _queue_message(self, topic: str, payload: Union[str, bytes, JsonDict], priority: int = 5) -> bool:
        """Queue a message for later sending when connected."""
        if len(self._message_queue) >= self._max_queue_size:
            self.logger.warning("Message queue is full, dropping oldest message")
            self._message_queue.pop(0)
        
        message = {
            'topic': topic,
            'payload': payload,
            'priority': priority,
            'timestamp': time.time()
        }
        
        # Insert based on priority
        inserted = False
        for i, queued_msg in enumerate(self._message_queue):
            if priority < queued_msg['priority']:
                self._message_queue.insert(i, message)
                inserted = True
                break
        
        if not inserted:
            self._message_queue.append(message)
        
        self.logger.debug(f"Message queued for topic {topic} (queue size: {len(self._message_queue)})")
        return True
    
    async def _process_message_queue(self) -> None:
        """Process queued messages after reconnection."""
        if not self._message_queue:
            return
        
        self.logger.info(f"Processing {len(self._message_queue)} queued messages")
        
        while self._message_queue and self._connected:
            message = self._message_queue.pop(0)
            try:
                await self.send_message(
                    message['topic'], 
                    message['payload'],
                    priority=message['priority'],
                    queue_if_disconnected=False
                )
            except Exception as e:
                self.logger.error(f"Failed to send queued message: {e}")
                # Re-queue with lower priority
                message['priority'] = min(message['priority'] + 1, 10)
                self._message_queue.append(message)
                break
    
    async def _retry_with_backoff(
        self,
        operation: Callable,
        max_retries: Optional[int] = None,
        initial_delay: Optional[float] = None
    ):
        """Retry an operation with exponential backoff."""
        max_retries = max_retries or self.max_retries
        delay = initial_delay or self.retry_delay
        
        last_exception = None
        
        for attempt in range(max_retries + 1):
            try:
                if attempt > 0:
                    self.logger.debug(f"Retry attempt {attempt}/{max_retries}")
                return await operation()
            except Exception as e:
                last_exception = e
                if attempt == max_retries:
                    self.logger.error(f"All retry attempts failed: {e}")
                    raise
                
                self.logger.warning(f"Operation failed (attempt {attempt+1}/{max_retries+1}): {e}")
                await asyncio.sleep(delay)
                delay = min(delay * 2, 30.0)  # Cap at 30 seconds
        
        raise last_exception
    
    async def _cancel_background_tasks(self) -> None:
        """Cancel all background tasks."""
        for task in self._background_tasks:
            if not task.done():
                task.cancel()
                try:
                    await task
                except asyncio.CancelledError:
                    pass
        self._background_tasks.clear()
    
    def add_cleanup_callback(self, callback: Callable) -> None:
        """Add a cleanup callback to be called during shutdown."""
        self._cleanup_callbacks.append(callback)
    
    async def cleanup(self) -> None:
        """Perform cleanup operations."""
        self.logger.info("Performing cleanup...")
        
        # Call cleanup callbacks
        for callback in self._cleanup_callbacks:
            try:
                if asyncio.iscoroutinefunction(callback):
                    await callback()
                else:
                    callback()
            except Exception as e:
                self.logger.error(f"Error in cleanup callback: {e}")
        
        # Cancel background tasks
        await self._cancel_background_tasks()
        
        # Disconnect if connected
        if self._connected:
            await self.disconnect()
        
        # Unregister from registry
        MessageHandlerRegistry.unregister(self.name)
        
        self.logger.info("Cleanup completed")
    
    async def __aenter__(self):
        """Async context manager entry."""
        await self.connect()
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit."""
        await self.cleanup()
    
    def __del__(self):
        """Cleanup on deletion."""
        if self._connected and not self._stopping:
            self.logger.warning("Handler is being deleted while still connected")


def message_handler_method(
    retry: bool = True, 
    timeout: Optional[float] = None,
    suppress_errors: bool = False
):
    """
    Decorator for message handler methods with error handling and retry logic.
    
    Args:
        retry: Whether to retry on failure
        timeout: Optional timeout for the operation
        suppress_errors: Whether to suppress and log errors instead of raising
        
    Returns:
        Decorated method
    """
    def decorator(method):
        @functools.wraps(method)
        async def wrapper(self, *args, **kwargs):
            operation_name = f"{self.name}.{method.__name__}"
            
            try:
                if timeout:
                    return await asyncio.wait_for(method(self, *args, **kwargs), timeout=timeout)
                else:
                    return await method(self, *args, **kwargs)
                    
            except Exception as e:
                self.logger.error(f"Error in {operation_name}: {e}")
                self._handle_error(e)
                
                if suppress_errors:
                    return None
                else:
                    raise
                    
        return wrapper
    return decorator

