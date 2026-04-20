"""Gestor mínimo de conexiones WebSocket (sin locking, ni validaciones).

Úsalo solo como ayuda en tests o demos; para producción considera una versión con
locks asíncronos, control de estados y límites de concurrencia.
"""


class ConnectionManager:
    def __init__(self):
        self.active_connections = []  # Lista simple de websockets aceptados

    def connect(self, websocket):
        """Registra una nueva conexión aceptada."""
        self.active_connections.append(websocket)

    def disconnect(self, websocket):
        """Elimina la conexión cerrada."""
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)

    async def broadcast(self, message):
        """Envía un mensaje JSON a todas las conexiones activas."""
        for connection in list(self.active_connections):
            try:
                await connection.send_json(message)
            except Exception:
                # Si falla, se ignora para no romper broadcast simple
                continue