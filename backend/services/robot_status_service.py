"""Robot status and monitoring service."""

import asyncio
import time
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional, Tuple
from enum import Enum
from dataclasses import dataclass, asdict
from backend.utils.logger import log_error, debug_print

class RobotState(Enum):
    """Robot operational states."""
    OFFLINE = "offline"
    INITIALIZING = "initializing"
    IDLE = "idle"
    MOVING = "moving"
    WORKING = "working"
    ERROR = "error"
    EMERGENCY_STOP = "emergency_stop"
    MAINTENANCE = "maintenance"

class SystemHealth(Enum):
    """System health status."""
    HEALTHY = "healthy"
    WARNING = "warning"
    CRITICAL = "critical"
    UNKNOWN = "unknown"

@dataclass
class SensorReading:
    """Individual sensor reading."""
    sensor_name: str
    value: float
    unit: str
    timestamp: datetime
    status: str = "normal"

@dataclass
class SystemMetrics:
    """System performance metrics."""
    cpu_usage: float
    memory_usage: float
    disk_usage: float
    temperature: float
    battery_level: float
    network_status: bool
    timestamp: datetime

class RobotStatusService:
    """Manages robot status, health monitoring, and metrics collection."""
    
    def __init__(self):
        self.current_state = RobotState.OFFLINE
        self.health_status = SystemHealth.UNKNOWN
        self.last_update = datetime.now()
        self.sensor_readings: Dict[str, SensorReading] = {}
        self.system_metrics: List[SystemMetrics] = []
        self.error_log: List[Dict[str, Any]] = []
        self.uptime_start = None
        self.is_monitoring = False
        self.monitoring_task = None
        
        # Thresholds for alerts
        self.thresholds = {
            "cpu_usage": 80.0,
            "memory_usage": 85.0,
            "disk_usage": 90.0,
            "temperature": 70.0,
            "battery_level": 20.0
        }
    
    async def initialize(self) -> bool:
        """Initialize the status service."""
        try:
            debug_print("Initializing robot status service")
            self.current_state = RobotState.INITIALIZING
            self.uptime_start = datetime.now()
            self.last_update = datetime.now()
            
            # Start monitoring
            await self.start_monitoring()
            
            self.current_state = RobotState.IDLE
            self.health_status = SystemHealth.HEALTHY
            debug_print("Robot status service initialized successfully")
            return True
        except Exception as e:
            log_error(f"Failed to initialize status service: {e}")
            self.current_state = RobotState.ERROR
            return False
    
    async def start_monitoring(self):
        """Start continuous system monitoring."""
        if self.is_monitoring:
            return
        
        self.is_monitoring = True
        self.monitoring_task = asyncio.create_task(self._monitoring_loop())
        debug_print("System monitoring started")
    
    async def stop_monitoring(self):
        """Stop system monitoring."""
        self.is_monitoring = False
        if self.monitoring_task:
            self.monitoring_task.cancel()
            try:
                await self.monitoring_task
            except asyncio.CancelledError:
                pass
        debug_print("System monitoring stopped")
    
    async def _monitoring_loop(self):
        """Main monitoring loop."""
        while self.is_monitoring:
            try:
                await self._collect_system_metrics()
                await self._check_system_health()
                await asyncio.sleep(5)  # Monitor every 5 seconds
            except asyncio.CancelledError:
                break
            except Exception as e:
                log_error(f"Error in monitoring loop: {e}")
                await asyncio.sleep(10)  # Wait longer on error
    
    async def _collect_system_metrics(self):
        """Collect system performance metrics."""
        try:
            import psutil
            
            metrics = SystemMetrics(
                cpu_usage=psutil.cpu_percent(interval=1),
                memory_usage=psutil.virtual_memory().percent,
                disk_usage=psutil.disk_usage('/').percent,
                temperature=self._get_cpu_temperature(),
                battery_level=self._get_battery_level(),
                network_status=self._check_network_status(),
                timestamp=datetime.now()
            )
            
            self.system_metrics.append(metrics)
            
            # Keep only last 100 readings
            if len(self.system_metrics) > 100:
                self.system_metrics = self.system_metrics[-100:]
                
        except ImportError:
            # psutil not available, use mock data
            metrics = SystemMetrics(
                cpu_usage=25.0,
                memory_usage=45.0,
                disk_usage=30.0,
                temperature=35.0,
                battery_level=85.0,
                network_status=True,
                timestamp=datetime.now()
            )
            self.system_metrics.append(metrics)
        except Exception as e:
            log_error(f"Failed to collect system metrics: {e}")
    
    def _get_cpu_temperature(self) -> float:
        """Get CPU temperature (mock implementation)."""
        try:
            # On Raspberry Pi, you could read from /sys/class/thermal/thermal_zone0/temp
            import random
            return 30 + random.uniform(0, 20)  # Mock temperature
        except:
            return 35.0
    
    def _get_battery_level(self) -> float:
        """Get battery level (mock implementation)."""
        try:
            import psutil
            battery = psutil.sensors_battery()
            return battery.percent if battery else 100.0
        except:
            return 85.0  # Mock battery level
    
    def _check_network_status(self) -> bool:
        """Check network connectivity."""
        try:
            import socket
            socket.create_connection(("8.8.8.8", 53), timeout=3)
            return True
        except:
            return False
    
    async def _check_system_health(self):
        """Check overall system health."""
        if not self.system_metrics:
            return
        
        latest_metrics = self.system_metrics[-1]
        warnings = []
        critical_issues = []
        
        # Check CPU usage
        if latest_metrics.cpu_usage > self.thresholds["cpu_usage"]:
            if latest_metrics.cpu_usage > 95:
                critical_issues.append(f"Critical CPU usage: {latest_metrics.cpu_usage}%")
            else:
                warnings.append(f"High CPU usage: {latest_metrics.cpu_usage}%")
        
        # Check memory usage
        if latest_metrics.memory_usage > self.thresholds["memory_usage"]:
            if latest_metrics.memory_usage > 95:
                critical_issues.append(f"Critical memory usage: {latest_metrics.memory_usage}%")
            else:
                warnings.append(f"High memory usage: {latest_metrics.memory_usage}%")
        
        # Check disk usage
        if latest_metrics.disk_usage > self.thresholds["disk_usage"]:
            warnings.append(f"High disk usage: {latest_metrics.disk_usage}%")
        
        # Check temperature
        if latest_metrics.temperature > self.thresholds["temperature"]:
            if latest_metrics.temperature > 80:
                critical_issues.append(f"Critical temperature: {latest_metrics.temperature}°C")
            else:
                warnings.append(f"High temperature: {latest_metrics.temperature}°C")
        
        # Check battery level
        if latest_metrics.battery_level < self.thresholds["battery_level"]:
            if latest_metrics.battery_level < 10:
                critical_issues.append(f"Critical battery level: {latest_metrics.battery_level}%")
            else:
                warnings.append(f"Low battery level: {latest_metrics.battery_level}%")
        
        # Update health status
        if critical_issues:
            self.health_status = SystemHealth.CRITICAL
            for issue in critical_issues:
                await self.log_error(issue, "CRITICAL")
        elif warnings:
            self.health_status = SystemHealth.WARNING
            for warning in warnings:
                await self.log_error(warning, "WARNING")
        else:
            self.health_status = SystemHealth.HEALTHY
    
    async def update_state(self, new_state: RobotState, reason: str = None):
        """Update robot state."""
        old_state = self.current_state
        self.current_state = new_state
        self.last_update = datetime.now()
        
        debug_print(f"Robot state changed: {old_state.value} -> {new_state.value}")
        if reason:
            debug_print(f"State change reason: {reason}")
    
    async def add_sensor_reading(self, sensor_name: str, value: float, unit: str, status: str = "normal"):
        """Add a new sensor reading."""
        reading = SensorReading(
            sensor_name=sensor_name,
            value=value,
            unit=unit,
            timestamp=datetime.now(),
            status=status
        )
        self.sensor_readings[sensor_name] = reading
    
    async def log_error(self, message: str, severity: str = "ERROR"):
        """Log an error or issue."""
        error_entry = {
            "timestamp": datetime.now(),
            "message": message,
            "severity": severity,
            "state": self.current_state.value
        }
        self.error_log.append(error_entry)
        
        # Keep only last 50 errors
        if len(self.error_log) > 50:
            self.error_log = self.error_log[-50:]
        
        log_error(f"[{severity}] {message}")
    
    def get_status(self) -> Dict[str, Any]:
        """Get complete robot status."""
        uptime = (datetime.now() - self.uptime_start).total_seconds() if self.uptime_start else 0
        
        return {
            "state": self.current_state.value,
            "health": self.health_status.value,
            "uptime_seconds": uptime,
            "last_update": self.last_update.isoformat(),
            "sensor_readings": {name: asdict(reading) for name, reading in self.sensor_readings.items()},
            "latest_metrics": asdict(self.system_metrics[-1]) if self.system_metrics else None,
            "error_count": len(self.error_log),
            "recent_errors": self.error_log[-5:] if self.error_log else []
        }
    
    def get_metrics_history(self, hours: int = 1) -> List[Dict[str, Any]]:
        """Get metrics history for specified hours."""
        cutoff_time = datetime.now() - timedelta(hours=hours)
        recent_metrics = [
            asdict(m) for m in self.system_metrics 
            if m.timestamp >= cutoff_time
        ]
        return recent_metrics
    
    async def emergency_stop(self, reason: str = "Emergency stop triggered"):
        """Trigger emergency stop."""
        await self.update_state(RobotState.EMERGENCY_STOP, reason)
        await self.log_error(f"EMERGENCY STOP: {reason}", "CRITICAL")
        debug_print(f"EMERGENCY STOP: {reason}")
    
    async def shutdown(self):
        """Shutdown the status service."""
        debug_print("Shutting down robot status service")
        await self.stop_monitoring()
        self.current_state = RobotState.OFFLINE
        debug_print("Robot status service shutdown complete")
