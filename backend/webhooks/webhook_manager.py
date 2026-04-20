"""
Sistema de webhooks para el proyecto Prudencio.
Permite integración con sistemas externos mediante HTTP callbacks.
"""

import asyncio
import json
import hashlib
import hmac
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Callable
from enum import Enum
from dataclasses import dataclass, asdict
import logging
import aiohttp
from urllib.parse import urlparse

logger = logging.getLogger(__name__)

class WebhookEvent(str, Enum):
    """Eventos que pueden disparar webhooks."""
    ROBOT_STATUS_CHANGED = "robot.status.changed"
    ROBOT_ERROR = "robot.error"
    TASK_CREATED = "task.created"
    TASK_COMPLETED = "task.completed"
    TASK_FAILED = "task.failed"
    USER_LOGIN = "user.login"
    USER_LOGOUT = "user.logout"
    SYSTEM_ALERT = "system.alert"
    BATTERY_LOW = "battery.low"
    SENSOR_DATA = "sensor.data"
    AI_DETECTION = "ai.detection"

class WebhookStatus(str, Enum):
    """Estados de un webhook."""
    ACTIVE = "active"
    INACTIVE = "inactive"
    FAILED = "failed"
    SUSPENDED = "suspended"

class DeliveryStatus(str, Enum):
    """Estados de entrega de webhook."""
    PENDING = "pending"
    SUCCESS = "success"
    FAILED = "failed"
    RETRYING = "retrying"

@dataclass
class Webhook:
    """Representa un webhook registrado."""
    id: str
    name: str
    url: str
    events: List[WebhookEvent]
    secret: Optional[str]
    status: WebhookStatus
    created_at: datetime
    last_triggered: Optional[datetime]
    failure_count: int
    metadata: Dict[str, Any]
    
    def __post_init__(self):
        if self.metadata is None:
            self.metadata = {}

@dataclass
class WebhookDelivery:
    """Representa una entrega de webhook."""
    id: str
    webhook_id: str
    event: WebhookEvent
    payload: Dict[str, Any]
    status: DeliveryStatus
    created_at: datetime
    sent_at: Optional[datetime]
    response_status: Optional[int]
    response_body: Optional[str]
    attempts: int
    next_retry: Optional[datetime]

class WebhookManager:
    """
    Gestor principal de webhooks del sistema.
    """
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.webhooks: Dict[str, Webhook] = {}
        self.deliveries: Dict[str, WebhookDelivery] = {}
        self.event_handlers: Dict[WebhookEvent, List[Callable]] = {}
        self._running = False
        self._delivery_task = None
        self._cleanup_task = None
    
    async def start(self):
        """Inicia el gestor de webhooks."""
        self._running = True
        self._delivery_task = asyncio.create_task(self._delivery_processor())
        self._cleanup_task = asyncio.create_task(self._cleanup_processor())
        logger.info("Gestor de webhooks iniciado")
    
    async def stop(self):
        """Detiene el gestor de webhooks."""
        self._running = False
        if self._delivery_task:
            self._delivery_task.cancel()
        if self._cleanup_task:
            self._cleanup_task.cancel()
        logger.info("Gestor de webhooks detenido")
    
    def register_webhook(self, webhook_data: Dict[str, Any]) -> str:
        """
        Registra un nuevo webhook.
        """
        import uuid
        
        webhook_id = webhook_data.get("id", str(uuid.uuid4()))
        
        # Validar URL
        try:
            parsed_url = urlparse(webhook_data["url"])
            if not parsed_url.scheme or not parsed_url.netloc:
                raise ValueError("URL inválida")
        except Exception as e:
            logger.error(f"Error validando URL del webhook: {e}")
            raise
        
        webhook = Webhook(
            id=webhook_id,
            name=webhook_data["name"],
            url=webhook_data["url"],
            events=[WebhookEvent(event) for event in webhook_data["events"]],
            secret=webhook_data.get("secret"),
            status=WebhookStatus.ACTIVE,
            created_at=datetime.now(),
            last_triggered=None,
            failure_count=0,
            metadata=webhook_data.get("metadata", {})
        )
        
        self.webhooks[webhook_id] = webhook
        logger.info(f"Webhook {webhook.name} registrado para eventos: {webhook.events}")
        
        return webhook_id
    
    def unregister_webhook(self, webhook_id: str) -> bool:
        """
        Elimina un webhook registrado.
        """
        if webhook_id in self.webhooks:
            webhook = self.webhooks[webhook_id]
            del self.webhooks[webhook_id]
            logger.info(f"Webhook {webhook.name} eliminado")
            return True
        return False
    
    def update_webhook(self, webhook_id: str, updates: Dict[str, Any]) -> bool:
        """
        Actualiza un webhook existente.
        """
        webhook = self.webhooks.get(webhook_id)
        if not webhook:
            return False
        
        # Campos actualizables
        updatable_fields = ["name", "url", "events", "secret", "status", "metadata"]
        
        for field, value in updates.items():
            if field in updatable_fields:
                if field == "events":
                    webhook.events = [WebhookEvent(event) for event in value]
                elif field == "status":
                    webhook.status = WebhookStatus(value)
                else:
                    setattr(webhook, field, value)
        
        logger.info(f"Webhook {webhook.name} actualizado")
        return True
    
    async def trigger_event(self, event: WebhookEvent, data: Dict[str, Any]):
        """
        Dispara un evento y crea entregas de webhook para webhooks suscritos.
        """
        logger.info(f"Disparando evento {event} con datos: {data}")
        
        # Encontrar webhooks suscritos a este evento
        subscribed_webhooks = [
            webhook for webhook in self.webhooks.values()
            if event in webhook.events and webhook.status == WebhookStatus.ACTIVE
        ]
        
        if not subscribed_webhooks:
            logger.debug(f"No hay webhooks suscritos al evento {event}")
            return
        
        # Crear entregas para cada webhook
        for webhook in subscribed_webhooks:
            delivery_id = await self._create_delivery(webhook, event, data)
            logger.info(f"Entrega {delivery_id} creada para webhook {webhook.name}")
    
    async def _create_delivery(self, webhook: Webhook, event: WebhookEvent, data: Dict[str, Any]) -> str:
        """
        Crea una entrega de webhook.
        """
        import uuid
        
        delivery_id = str(uuid.uuid4())
        
        # Preparar payload
        payload = {
            "event": event,
            "data": data,
            "webhook": {
                "id": webhook.id,
                "name": webhook.name
            },
            "timestamp": datetime.now().isoformat(),
            "delivery_id": delivery_id
        }
        
        delivery = WebhookDelivery(
            id=delivery_id,
            webhook_id=webhook.id,
            event=event,
            payload=payload,
            status=DeliveryStatus.PENDING,
            created_at=datetime.now(),
            sent_at=None,
            response_status=None,
            response_body=None,
            attempts=0,
            next_retry=None
        )
        
        self.deliveries[delivery_id] = delivery
        webhook.last_triggered = datetime.now()
        
        return delivery_id
    
    async def _delivery_processor(self):
        """
        Procesador principal de entregas de webhook.
        """
        while self._running:
            try:
                # Obtener entregas pendientes o para reintentar
                now = datetime.now()
                pending_deliveries = [
                    delivery for delivery in self.deliveries.values()
                    if (delivery.status == DeliveryStatus.PENDING or 
                        (delivery.status == DeliveryStatus.RETRYING and 
                         delivery.next_retry and delivery.next_retry <= now))
                ]
                
                # Procesar entregas
                for delivery in pending_deliveries:
                    await self._process_delivery(delivery)
                
                await asyncio.sleep(5)  # Verificar cada 5 segundos
                
            except Exception as e:
                logger.error(f"Error en procesador de entregas: {e}")
                await asyncio.sleep(1)
    
    async def _process_delivery(self, delivery: WebhookDelivery):
        """
        Procesa una entrega individual.
        """
        webhook = self.webhooks.get(delivery.webhook_id)
        if not webhook:
            delivery.status = DeliveryStatus.FAILED
            logger.error(f"Webhook {delivery.webhook_id} no encontrado para entrega {delivery.id}")
            return
        
        if webhook.status != WebhookStatus.ACTIVE:
            delivery.status = DeliveryStatus.FAILED
            logger.warning(f"Webhook {webhook.name} no está activo, cancelando entrega {delivery.id}")
            return
        
        try:
            delivery.attempts += 1
            delivery.sent_at = datetime.now()
            
            # Preparar headers
            headers = {
                "Content-Type": "application/json",
                "User-Agent": "Prudencio-Webhook/1.0",
                "X-Prudencio-Event": delivery.event,
                "X-Prudencio-Delivery": delivery.id,
                "X-Prudencio-Timestamp": str(int(delivery.created_at.timestamp()))
            }
            
            # Añadir firma si hay secret
            if webhook.secret:
                signature = self._generate_signature(webhook.secret, delivery.payload)
                headers["X-Prudencio-Signature"] = signature
            
            # Enviar webhook
            timeout = aiohttp.ClientTimeout(total=30)
            async with aiohttp.ClientSession(timeout=timeout) as session:
                async with session.post(
                    webhook.url,
                    json=delivery.payload,
                    headers=headers
                ) as response:
                    delivery.response_status = response.status
                    delivery.response_body = await response.text()
                    
                    if 200 <= response.status < 300:
                        delivery.status = DeliveryStatus.SUCCESS
                        webhook.failure_count = 0
                        logger.info(f"Entrega {delivery.id} exitosa para webhook {webhook.name}")
                    else:
                        raise Exception(f"HTTP {response.status}: {delivery.response_body}")
        
        except Exception as e:
            delivery.status = DeliveryStatus.FAILED
            webhook.failure_count += 1
            logger.error(f"Error en entrega {delivery.id} para webhook {webhook.name}: {e}")
            
            # Programar reintento si no se han agotado los intentos
            max_attempts = self.config.get("max_retry_attempts", 5)
            if delivery.attempts < max_attempts:
                # Backoff exponencial: 2^attempts minutos
                retry_delay = min(2 ** delivery.attempts, 60)  # Máximo 60 minutos
                delivery.next_retry = datetime.now() + timedelta(minutes=retry_delay)
                delivery.status = DeliveryStatus.RETRYING
                logger.info(f"Programando reintento para entrega {delivery.id} en {retry_delay} minutos")
            
            # Suspender webhook si hay muchas fallas consecutivas
            max_failures = self.config.get("max_consecutive_failures", 10)
            if webhook.failure_count >= max_failures:
                webhook.status = WebhookStatus.SUSPENDED
                logger.warning(f"Webhook {webhook.name} suspendido por {webhook.failure_count} fallas consecutivas")
    
    def _generate_signature(self, secret: str, payload: Dict[str, Any]) -> str:
        """
        Genera una firma HMAC para el payload.
        """
        payload_bytes = json.dumps(payload, sort_keys=True).encode('utf-8')
        signature = hmac.new(
            secret.encode('utf-8'),
            payload_bytes,
            hashlib.sha256
        ).hexdigest()
        return f"sha256={signature}"
    
    async def _cleanup_processor(self):
        """
        Limpia entregas antiguas.
        """
        while self._running:
            try:
                # Limpiar entregas más antiguas que X días
                cutoff_days = self.config.get("delivery_retention_days", 30)
                cutoff_date = datetime.now() - timedelta(days=cutoff_days)
                
                old_deliveries = [
                    delivery_id for delivery_id, delivery in self.deliveries.items()
                    if delivery.created_at < cutoff_date
                ]
                
                for delivery_id in old_deliveries:
                    del self.deliveries[delivery_id]
                
                if old_deliveries:
                    logger.info(f"Limpiadas {len(old_deliveries)} entregas antiguas")
                
                # Dormir por 1 hora antes de la próxima limpieza
                await asyncio.sleep(3600)
                
            except Exception as e:
                logger.error(f"Error en limpieza de entregas: {e}")
                await asyncio.sleep(60)
    
    def get_webhooks(self) -> List[Dict[str, Any]]:
        """
        Obtiene la lista de webhooks registrados.
        """
        return [asdict(webhook) for webhook in self.webhooks.values()]
    
    def get_webhook(self, webhook_id: str) -> Optional[Dict[str, Any]]:
        """
        Obtiene un webhook específico.
        """
        webhook = self.webhooks.get(webhook_id)
        return asdict(webhook) if webhook else None
    
    def get_deliveries(self, webhook_id: str = None, limit: int = 100) -> List[Dict[str, Any]]:
        """
        Obtiene entregas de webhook.
        """
        deliveries = list(self.deliveries.values())
        
        if webhook_id:
            deliveries = [d for d in deliveries if d.webhook_id == webhook_id]
        
        # Ordenar por fecha de creación (más recientes primero)
        deliveries.sort(key=lambda d: d.created_at, reverse=True)
        
        return [asdict(d) for d in deliveries[:limit]]
    
    def get_webhook_stats(self) -> Dict[str, Any]:
        """
        Obtiene estadísticas de webhooks.
        """
        total_webhooks = len(self.webhooks)
        active_webhooks = sum(1 for w in self.webhooks.values() if w.status == WebhookStatus.ACTIVE)
        total_deliveries = len(self.deliveries)
        
        successful_deliveries = sum(1 for d in self.deliveries.values() if d.status == DeliveryStatus.SUCCESS)
        failed_deliveries = sum(1 for d in self.deliveries.values() if d.status == DeliveryStatus.FAILED)
        
        # Estadísticas por evento
        events_stats = {}
        for event in WebhookEvent:
            event_deliveries = [d for d in self.deliveries.values() if d.event == event]
            events_stats[event] = {
                "total": len(event_deliveries),
                "success": sum(1 for d in event_deliveries if d.status == DeliveryStatus.SUCCESS),
                "failed": sum(1 for d in event_deliveries if d.status == DeliveryStatus.FAILED)
            }
        
        return {
            "webhooks": {
                "total": total_webhooks,
                "active": active_webhooks,
                "suspended": sum(1 for w in self.webhooks.values() if w.status == WebhookStatus.SUSPENDED)
            },
            "deliveries": {
                "total": total_deliveries,
                "successful": successful_deliveries,
                "failed": failed_deliveries,
                "success_rate": (successful_deliveries / total_deliveries * 100) if total_deliveries > 0 else 0
            },
            "events": events_stats,
            "timestamp": datetime.now().isoformat()
        }
    
    async def test_webhook(self, webhook_id: str) -> Dict[str, Any]:
        """
        Envía un webhook de prueba.
        """
        webhook = self.webhooks.get(webhook_id)
        if not webhook:
            return {"success": False, "error": "Webhook no encontrado"}
        
        test_data = {
            "test": True,
            "message": "Este es un webhook de prueba desde Prudencio",
            "timestamp": datetime.now().isoformat()
        }
        
        delivery_id = await self._create_delivery(webhook, WebhookEvent.SYSTEM_ALERT, test_data)
        
        # Esperar un momento para que se procese
        await asyncio.sleep(2)
        
        delivery = self.deliveries.get(delivery_id)
        if delivery:
            return {
                "success": delivery.status == DeliveryStatus.SUCCESS,
                "status": delivery.status,
                "response_status": delivery.response_status,
                "attempts": delivery.attempts
            }
        
        return {"success": False, "error": "No se pudo crear la entrega de prueba"}
