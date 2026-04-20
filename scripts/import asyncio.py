import asyncio
import websockets
from config import WS_HOST, WS_PORT
from utils.logger import log

class WebSocketHandler:
    def __init__(self):
        self.clients = set()

    async def handler(self, websocket, path):
        log("Nuevo cliente conectado")
        self.clients.add(websocket)
        try:
            async for message in websocket:
                log(f"Mensaje recibido: {message}")
                await self.broadcast(message)
        except websockets.ConnectionClosed:
            log("Cliente desconectado")
        except Exception as e:
            log(f"Error en WebSocket: {e}", level="error")
        finally:
            self.clients.remove(websocket)

    async def broadcast(self, message):
        if self.clients:
            await asyncio.gather(*(client.send(message) for client in self.clients if client.open))

    async def start(self):
        log("Iniciando servidor WebSocket...")
        async with websockets.serve(self.handler, WS_HOST, WS_PORT):
            await asyncio.Future()  # Mantener el servidor corriendo