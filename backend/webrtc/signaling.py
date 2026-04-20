import asyncio
import logging
from typing import Dict, Any, Optional
from fastapi import APIRouter, WebSocket, WebSocketDisconnect, HTTPException

logger = logging.getLogger("prudencio.webrtc.signaling")
router = APIRouter(prefix="/webrtc", tags=["webrtc"])

class ConnectionManager:
    """
    Maneja las conexiones WebSocket para señalización WebRTC.
    Permite múltiples clientes y reenvía mensajes entre ellos.
    """
    def __init__(self):
        self.active_connections: Dict[str, WebSocket] = {}

    async def connect(self, client_id: str, websocket: WebSocket):
        try:
            await websocket.accept()
            self.active_connections[client_id] = websocket
            logger.info(f"Cliente conectado: {client_id}")
        except Exception as e:
            logger.exception(f"Error aceptando conexión WebSocket para {client_id}: {e}")
            raise

    def disconnect(self, client_id: str):
        if client_id in self.active_connections:
            try:
                del self.active_connections[client_id]
                logger.info(f"Cliente desconectado: {client_id}")
            except Exception as e:
                logger.exception(f"Error al desconectar cliente {client_id}: {e}")

    async def send_personal_message(self, message: Dict[str, Any], client_id: str):
        ws = self.active_connections.get(client_id)
        if ws:
            try:
                await ws.send_json(message)
            except Exception as e:
                logger.warning(f"No se pudo enviar mensaje a {client_id}: {e}")

    async def broadcast(self, message: Dict[str, Any], sender_id: Optional[str] = None):
        for cid, ws in list(self.active_connections.items()):
            if cid != sender_id:
                try:
                    await ws.send_json(message)
                except Exception as e:
                    logger.warning(f"No se pudo enviar mensaje broadcast a {cid}: {e}")

manager = ConnectionManager()

@router.websocket("/signaling/{client_id}")
async def websocket_signaling(websocket: WebSocket, client_id: str):
    """
    WebSocket para señalización WebRTC.
    Los clientes deben enviar mensajes JSON con al menos {"type": "...", "to": "...", "data": ...}
    """
    try:
        await manager.connect(client_id, websocket)
        while True:
            try:
                msg = await websocket.receive_json()
            except Exception as e:
                logger.error(f"Error recibiendo mensaje JSON de {client_id}: {e}")
                await websocket.send_json({"type": "error", "message": "Mensaje JSON inválido"})
                continue

            msg_type = msg.get("type")
            to_id = msg.get("to")
            data = msg.get("data")
            if not msg_type or not to_id:
                await websocket.send_json({"type": "error", "message": "Faltan campos obligatorios"})
                continue

            logger.debug(f"Mensaje recibido de {client_id} para {to_id}: {msg_type}")
            try:
                await manager.send_personal_message({
                    "type": msg_type,
                    "from": client_id,
                    "data": data
                }, to_id)
            except Exception as e:
                logger.error(f"Error reenviando mensaje de {client_id} a {to_id}: {e}")
                await websocket.send_json({"type": "error", "message": f"No se pudo enviar mensaje a {to_id}"})

    except WebSocketDisconnect:
        manager.disconnect(client_id)
        logger.info(f"WebSocket desconectado: {client_id}")
    except Exception as e:
        logger.exception(f"Error crítico en WebRTC signaling ({client_id}): {e}")
        try:
            await websocket.send_json({"type": "error", "message": "Error interno del servidor WebRTC"})
            await websocket.close(code=1011)
        except Exception as close_err:
            logger.error(f"Error cerrando WebSocket de {client_id}: {close_err}")
        finally:
            manager.disconnect(client_id)