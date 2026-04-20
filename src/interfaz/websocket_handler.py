import asyncio
import websockets
from backend.utils.logger import get_logger

logger = get_logger(__name__)

class WebSocketHandler:
    def __init__(self, host, port):
        """
        Inicializa el manejador de WebSocket.
        :param host: Dirección del servidor WebSocket.
        :param port: Puerto del servidor WebSocket.
        """
        self.host = host
        self.port = port
        self.clients = set()

    async def handler(self, websocket, path):
        """
        Maneja las conexiones WebSocket.
        """
        logger.info(f"Nuevo cliente conectado desde {websocket.remote_address}")
        self.clients.add(websocket)
        try:
            async for message in websocket:
                logger.info(f"Mensaje recibido de {websocket.remote_address}: {message}")
                await self.broadcast(message, sender=websocket)
        except websockets.ConnectionClosed:
            logger.info(f"Cliente desconectado: {websocket.remote_address}")
        except Exception as e:
            logger.error(f"Error en WebSocket ({websocket.remote_address}): {e}")
        finally:
            self.clients.discard(websocket)

    async def broadcast(self, message, sender=None):
        """
        Envía un mensaje a todos los clientes conectados, excepto al remitente si se especifica.
        """
        if self.clients:
            targets = [client for client in self.clients if client.open and client != sender]
            if targets:
                await asyncio.gather(*(self.safe_send(client, message) for client in targets))

    async def safe_send(self, client, message):
        """
        Envía un mensaje a un cliente, manejando posibles errores.
        """
        try:
            await client.send(message)
        except Exception as e:
            logger.error(f"Error enviando mensaje a cliente WebSocket: {e}")
            self.clients.discard(client)

    async def send_to_client(self, websocket, message):
        """
        Envía un mensaje a un cliente específico.
        """
        if websocket in self.clients and websocket.open:
            try:
                await websocket.send(message)
            except Exception as e:
                logger.error(f"Error enviando mensaje a cliente específico: {e}")
                self.clients.discard(websocket)

    async def close_all(self):
        """
        Cierra todas las conexiones WebSocket activas.
        """
        for client in list(self.clients):
            try:
                await client.close()
            except Exception as e:
                logger.error(f"Error al cerrar cliente WebSocket: {e}")
        self.clients.clear()

    async def start(self):
        """
        Inicia el servidor WebSocket.
        """
        logger.info(f"Iniciando servidor WebSocket en {self.host}:{self.port}")
        try:
            async with websockets.serve(self.handler, self.host, self.port):
                await asyncio.Future()  # Mantener el servidor corriendo
        except Exception as e:
            logger.error(f"Error al iniciar el servidor WebSocket: {e}")