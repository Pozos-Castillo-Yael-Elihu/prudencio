"""
Sistema de notificaciones para el proyecto Prudencio.
Maneja alertas, eventos del sistema y comunicación con usuarios.
"""

import asyncio
import json
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Callable
from enum import Enum
from dataclasses import dataclass, asdict
import logging
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import aiohttp

logger = logging.getLogger(__name__)

class NotificationType(str, Enum):
    """Tipos de notificaciones."""
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"
    SUCCESS = "success"

class NotificationChannel(str, Enum):
    """Canales de notificación."""
    EMAIL = "email"
    WEBSOCKET = "websocket"
    WEBHOOK = "webhook"
    SMS = "sms"
    SLACK = "slack"
    DISCORD = "discord"

class NotificationStatus(str, Enum):
    """Estados de notificación."""
    PENDING = "pending"
    SENT = "sent"
    FAILED = "failed"
    DELIVERED = "delivered"

@dataclass
class Notification:
    """Representa una notificación del sistema."""
    id: str
    type: NotificationType
    title: str
    message: str
    channels: List[NotificationChannel]
    recipients: List[str]
    data: Dict[str, Any]
    created_at: datetime
    status: NotificationStatus = NotificationStatus.PENDING
    sent_at: Optional[datetime] = None
    delivery_attempts: int = 0
    max_attempts: int = 3
    
    def __post_init__(self):
        if self.data is None:
            self.data = {}

@dataclass
class NotificationTemplate:
    """Plantilla para notificaciones."""
    id: str
    name: str
    type: NotificationType
    title_template: str
    message_template: str
    default_channels: List[NotificationChannel]
    variables: List[str]

class NotificationManager:
    """
    Gestor principal de notificaciones del sistema.
    """
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.notifications: Dict[str, Notification] = {}
        self.templates: Dict[str, NotificationTemplate] = {}
        self.subscribers: Dict[str, List[Callable]] = {}  # Canal -> lista de callbacks
        self._running = False
        self._processor_task = None
        self._initialize_templates()
    
    def _initialize_templates(self):
        """Inicializa plantillas por defecto."""
        templates = [
            NotificationTemplate(
                id="robot_error",
                name="Error del Robot",
                type=NotificationType.ERROR,
                title_template="Error en robot {robot_name}",
                message_template="El robot {robot_name} ha reportado un error: {error_message}",
                default_channels=[NotificationChannel.EMAIL, NotificationChannel.WEBSOCKET],
                variables=["robot_name", "error_message"]
            ),
            NotificationTemplate(
                id="low_battery",
                name="Batería Baja",
                type=NotificationType.WARNING,
                title_template="Batería baja en {robot_name}",
                message_template="El robot {robot_name} tiene un nivel de batería de {battery_level}%",
                default_channels=[NotificationChannel.WEBSOCKET],
                variables=["robot_name", "battery_level"]
            ),
            NotificationTemplate(
                id="task_completed",
                name="Tarea Completada",
                type=NotificationType.SUCCESS,
                title_template="Tarea completada: {task_name}",
                message_template="La tarea '{task_name}' ha sido completada exitosamente por {robot_name}",
                default_channels=[NotificationChannel.WEBSOCKET],
                variables=["task_name", "robot_name"]
            ),
            NotificationTemplate(
                id="system_alert",
                name="Alerta del Sistema",
                type=NotificationType.CRITICAL,
                title_template="Alerta crítica del sistema",
                message_template="Se ha detectado una situación crítica: {alert_message}",
                default_channels=[NotificationChannel.EMAIL, NotificationChannel.WEBSOCKET, NotificationChannel.SLACK],
                variables=["alert_message"]
            )
        ]
        
        for template in templates:
            self.templates[template.id] = template
        
        logger.info(f"Inicializadas {len(templates)} plantillas de notificación")
    
    async def start(self):
        """Inicia el procesador de notificaciones."""
        self._running = True
        self._processor_task = asyncio.create_task(self._notification_processor())
        logger.info("Gestor de notificaciones iniciado")
    
    async def stop(self):
        """Detiene el procesador de notificaciones."""
        self._running = False
        if self._processor_task:
            self._processor_task.cancel()
        logger.info("Gestor de notificaciones detenido")
    
    def create_notification(self, notification_data: Dict[str, Any]) -> str:
        """
        Crea una nueva notificación.
        """
        import uuid
        
        notification_id = notification_data.get("id", str(uuid.uuid4()))
        
        notification = Notification(
            id=notification_id,
            type=NotificationType(notification_data["type"]),
            title=notification_data["title"],
            message=notification_data["message"],
            channels=notification_data.get("channels", [NotificationChannel.WEBSOCKET]),
            recipients=notification_data.get("recipients", []),
            data=notification_data.get("data", {}),
            created_at=datetime.now()
        )
        
        self.notifications[notification_id] = notification
        logger.info(f"Notificación {notification_id} creada: {notification.title}")
        
        return notification_id
    
    def create_from_template(self, template_id: str, variables: Dict[str, Any], 
                           recipients: List[str] = None, 
                           channels: List[NotificationChannel] = None) -> Optional[str]:
        """
        Crea una notificación desde una plantilla.
        """
        template = self.templates.get(template_id)
        if not template:
            logger.error(f"Plantilla {template_id} no encontrada")
            return None
        
        try:
            title = template.title_template.format(**variables)
            message = template.message_template.format(**variables)
            
            notification_data = {
                "type": template.type,
                "title": title,
                "message": message,
                "channels": channels or template.default_channels,
                "recipients": recipients or [],
                "data": {
                    "template_id": template_id,
                    "variables": variables
                }
            }
            
            return self.create_notification(notification_data)
            
        except KeyError as e:
            logger.error(f"Variable faltante para plantilla {template_id}: {e}")
            return None
    
    async def _notification_processor(self):
        """
        Procesador principal de notificaciones.
        """
        while self._running:
            try:
                pending_notifications = [
                    n for n in self.notifications.values() 
                    if n.status == NotificationStatus.PENDING and n.delivery_attempts < n.max_attempts
                ]
                
                for notification in pending_notifications:
                    await self._process_notification(notification)
                
                await asyncio.sleep(5)  # Procesar cada 5 segundos
                
            except Exception as e:
                logger.error(f"Error en procesador de notificaciones: {e}")
                await asyncio.sleep(1)
    
    async def _process_notification(self, notification: Notification):
        """
        Procesa una notificación individual.
        """
        try:
            notification.delivery_attempts += 1
            success = True
            
            for channel in notification.channels:
                try:
                    await self._send_to_channel(notification, channel)
                except Exception as e:
                    logger.error(f"Error enviando notificación {notification.id} por {channel}: {e}")
                    success = False
            
            if success:
                notification.status = NotificationStatus.SENT
                notification.sent_at = datetime.now()
                logger.info(f"Notificación {notification.id} enviada exitosamente")
            else:
                if notification.delivery_attempts >= notification.max_attempts:
                    notification.status = NotificationStatus.FAILED
                    logger.error(f"Notificación {notification.id} falló después de {notification.max_attempts} intentos")
                
        except Exception as e:
            logger.error(f"Error procesando notificación {notification.id}: {e}")
    
    async def _send_to_channel(self, notification: Notification, channel: NotificationChannel):
        """
        Envía una notificación a un canal específico.
        """
        if channel == NotificationChannel.EMAIL:
            await self._send_email(notification)
        elif channel == NotificationChannel.WEBSOCKET:
            await self._send_websocket(notification)
        elif channel == NotificationChannel.WEBHOOK:
            await self._send_webhook(notification)
        elif channel == NotificationChannel.SLACK:
            await self._send_slack(notification)
        elif channel == NotificationChannel.DISCORD:
            await self._send_discord(notification)
        else:
            logger.warning(f"Canal {channel} no implementado")
    
    async def _send_email(self, notification: Notification):
        """Envía notificación por email."""
        if not self.config.get("email", {}).get("enabled", False):
            return
        
        email_config = self.config["email"]
        
        try:
            msg = MIMEMultipart()
            msg['From'] = email_config["from_address"]
            msg['Subject'] = notification.title
            
            # Crear cuerpo del email
            body = f"""
{notification.message}

---
Tipo: {notification.type}
Fecha: {notification.created_at.strftime('%Y-%m-%d %H:%M:%S')}
Sistema: Prudencio Robot
"""
            msg.attach(MIMEText(body, 'plain'))
            
            # Enviar a cada destinatario
            with smtplib.SMTP(email_config["smtp_server"], email_config["smtp_port"]) as server:
                if email_config.get("use_tls", True):
                    server.starttls()
                
                if email_config.get("username"):
                    server.login(email_config["username"], email_config["password"])
                
                for recipient in notification.recipients:
                    msg['To'] = recipient
                    server.send_message(msg)
                    del msg['To']
            
            logger.info(f"Email enviado para notificación {notification.id}")
            
        except Exception as e:
            logger.error(f"Error enviando email: {e}")
            raise
    
    async def _send_websocket(self, notification: Notification):
        """Envía notificación por WebSocket."""
        # Llamar a callbacks suscritos
        websocket_callbacks = self.subscribers.get(NotificationChannel.WEBSOCKET, [])
        
        message_data = {
            "type": "notification",
            "notification": asdict(notification)
        }
        
        for callback in websocket_callbacks:
            try:
                if asyncio.iscoroutinefunction(callback):
                    await callback(message_data)
                else:
                    callback(message_data)
            except Exception as e:
                logger.error(f"Error en callback WebSocket: {e}")
    
    async def _send_webhook(self, notification: Notification):
        """Envía notificación por webhook."""
        webhook_config = self.config.get("webhook", {})
        if not webhook_config.get("enabled", False):
            return
        
        webhook_url = webhook_config.get("url")
        if not webhook_url:
            return
        
        payload = {
            "notification": asdict(notification),
            "timestamp": datetime.now().isoformat()
        }
        
        async with aiohttp.ClientSession() as session:
            async with session.post(webhook_url, json=payload) as response:
                if response.status == 200:
                    logger.info(f"Webhook enviado para notificación {notification.id}")
                else:
                    logger.error(f"Error en webhook: {response.status}")
                    raise Exception(f"Webhook failed with status {response.status}")
    
    async def _send_slack(self, notification: Notification):
        """Envía notificación a Slack."""
        slack_config = self.config.get("slack", {})
        if not slack_config.get("enabled", False):
            return
        
        webhook_url = slack_config.get("webhook_url")
        if not webhook_url:
            return
        
        # Mapear tipo de notificación a color de Slack
        color_map = {
            NotificationType.INFO: "#36a64f",
            NotificationType.WARNING: "#ff9900",
            NotificationType.ERROR: "#ff0000",
            NotificationType.CRITICAL: "#800000",
            NotificationType.SUCCESS: "#00ff00"
        }
        
        payload = {
            "attachments": [
                {
                    "color": color_map.get(notification.type, "#36a64f"),
                    "title": notification.title,
                    "text": notification.message,
                    "footer": "Prudencio Robot",
                    "ts": int(notification.created_at.timestamp())
                }
            ]
        }
        
        async with aiohttp.ClientSession() as session:
            async with session.post(webhook_url, json=payload) as response:
                if response.status == 200:
                    logger.info(f"Slack enviado para notificación {notification.id}")
                else:
                    logger.error(f"Error en Slack: {response.status}")
                    raise Exception(f"Slack webhook failed with status {response.status}")
    
    async def _send_discord(self, notification: Notification):
        """Envía notificación a Discord."""
        discord_config = self.config.get("discord", {})
        if not discord_config.get("enabled", False):
            return
        
        webhook_url = discord_config.get("webhook_url")
        if not webhook_url:
            return
        
        # Mapear tipo a emoji
        emoji_map = {
            NotificationType.INFO: "ℹ️",
            NotificationType.WARNING: "⚠️",
            NotificationType.ERROR: "❌",
            NotificationType.CRITICAL: "🚨",
            NotificationType.SUCCESS: "✅"
        }
        
        payload = {
            "embeds": [
                {
                    "title": f"{emoji_map.get(notification.type, 'ℹ️')} {notification.title}",
                    "description": notification.message,
                    "color": 0x00ff00 if notification.type == NotificationType.SUCCESS else 0xff0000,
                    "timestamp": notification.created_at.isoformat(),
                    "footer": {
                        "text": "Prudencio Robot"
                    }
                }
            ]
        }
        
        async with aiohttp.ClientSession() as session:
            async with session.post(webhook_url, json=payload) as response:
                if response.status == 204:
                    logger.info(f"Discord enviado para notificación {notification.id}")
                else:
                    logger.error(f"Error en Discord: {response.status}")
                    raise Exception(f"Discord webhook failed with status {response.status}")
    
    def subscribe(self, channel: NotificationChannel, callback: Callable):
        """
        Suscribe un callback a un canal de notificaciones.
        """
        if channel not in self.subscribers:
            self.subscribers[channel] = []
        
        self.subscribers[channel].append(callback)
        logger.info(f"Callback suscrito al canal {channel}")
    
    def unsubscribe(self, channel: NotificationChannel, callback: Callable):
        """
        Desuscribe un callback de un canal.
        """
        if channel in self.subscribers and callback in self.subscribers[channel]:
            self.subscribers[channel].remove(callback)
            logger.info(f"Callback desuscrito del canal {channel}")
    
    def get_notifications(self, limit: int = 100, status: NotificationStatus = None) -> List[Dict[str, Any]]:
        """
        Obtiene lista de notificaciones.
        """
        notifications = list(self.notifications.values())
        
        if status:
            notifications = [n for n in notifications if n.status == status]
        
        # Ordenar por fecha de creación (más recientes primero)
        notifications.sort(key=lambda n: n.created_at, reverse=True)
        
        return [asdict(n) for n in notifications[:limit]]
    
    def get_notification_stats(self) -> Dict[str, Any]:
        """
        Obtiene estadísticas de notificaciones.
        """
        total = len(self.notifications)
        by_status = {}
        by_type = {}
        
        for status in NotificationStatus:
            by_status[status] = sum(1 for n in self.notifications.values() if n.status == status)
        
        for ntype in NotificationType:
            by_type[ntype] = sum(1 for n in self.notifications.values() if n.type == ntype)
        
        return {
            "total_notifications": total,
            "by_status": by_status,
            "by_type": by_type,
            "timestamp": datetime.now().isoformat()
        }
