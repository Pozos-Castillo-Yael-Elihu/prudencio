"""
Analytics module for Prudencio robot system.

This module provides analytics, metrics collection, and performance monitoring
capabilities for the robot system.
"""

from .dashboard import DashboardRouter
from .metrics import MetricsRouter

__all__ = ['DashboardRouter', 'MetricsRouter']
