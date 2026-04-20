"""Rate limiting for Prudencio robot system."""

import time
from typing import Dict, Any, Optional, Tuple
from datetime import datetime, timedelta
from collections import defaultdict, deque
from backend.utils.logger import log_error, debug_print

class RateLimiter:
    """Rate limiter using sliding window algorithm."""
    
    def __init__(self, max_requests: int, time_window: int):
        """
        Initialize rate limiter.
        
        Args:
            max_requests: Maximum number of requests allowed
            time_window: Time window in seconds
        """
        self.max_requests = max_requests
        self.time_window = time_window
        self.requests: Dict[str, deque] = defaultdict(deque)
    
    def is_allowed(self, identifier: str) -> Tuple[bool, Dict[str, Any]]:
        """
        Check if request is allowed for the identifier.
        
        Args:
            identifier: Unique identifier (IP, user_id, etc.)
            
        Returns:
            Tuple of (is_allowed, rate_limit_info)
        """
        now = time.time()
        
        # Clean old requests outside the time window
        while (self.requests[identifier] and 
               self.requests[identifier][0] <= now - self.time_window):
            self.requests[identifier].popleft()
        
        # Check if under limit
        current_requests = len(self.requests[identifier])
        is_allowed = current_requests < self.max_requests
        
        if is_allowed:
            self.requests[identifier].append(now)
        
        # Calculate time until next request allowed
        time_until_reset = 0
        if not is_allowed and self.requests[identifier]:
            oldest_request = self.requests[identifier][0]
            time_until_reset = max(0, oldest_request + self.time_window - now)
        
        rate_limit_info = {
            "limit": self.max_requests,
            "remaining": max(0, self.max_requests - current_requests - (1 if is_allowed else 0)),
            "reset_time": int(now + time_until_reset),
            "time_window": self.time_window
        }
        
        return is_allowed, rate_limit_info
    
    def reset(self, identifier: str = None):
        """Reset rate limit for identifier or all identifiers."""
        if identifier:
            if identifier in self.requests:
                del self.requests[identifier]
                debug_print(f"Rate limit reset for: {identifier}")
        else:
            self.requests.clear()
            debug_print("All rate limits reset")
    
    def get_stats(self) -> Dict[str, Any]:
        """Get rate limiter statistics."""
        now = time.time()
        active_identifiers = 0
        total_recent_requests = 0
        
        for identifier, requests in self.requests.items():
            # Count requests in current window
            recent_requests = sum(1 for req_time in requests 
                                if req_time > now - self.time_window)
            if recent_requests > 0:
                active_identifiers += 1
                total_recent_requests += recent_requests
        
        return {
            "max_requests": self.max_requests,
            "time_window": self.time_window,
            "active_identifiers": active_identifiers,
            "total_recent_requests": total_recent_requests
        }

class RateLimitManager:
    """Manages multiple rate limiters for different endpoints/operations."""
    
    def __init__(self):
        self.limiters: Dict[str, RateLimiter] = {}
        
        # Default rate limits for different operations
        self.setup_default_limits()
    
    def setup_default_limits(self):
        """Setup default rate limits for robot operations."""
        self.limiters.update({
            # Movement commands - more restrictive to prevent spam
            "movement": RateLimiter(max_requests=30, time_window=60),  # 30 per minute
            
            # Camera operations
            "camera": RateLimiter(max_requests=60, time_window=60),    # 60 per minute
            
            # Status requests - more lenient
            "status": RateLimiter(max_requests=120, time_window=60),   # 120 per minute
            
            # Authentication - very restrictive
            "auth": RateLimiter(max_requests=5, time_window=300),      # 5 per 5 minutes
            
            # Emergency stop - no limit (safety first)
            "emergency": RateLimiter(max_requests=1000, time_window=60),
            
            # General API calls
            "api": RateLimiter(max_requests=100, time_window=60),      # 100 per minute
            
            # File uploads
            "upload": RateLimiter(max_requests=10, time_window=300),   # 10 per 5 minutes
        })
        
        debug_print("Default rate limits configured")
    
    def add_limiter(self, name: str, max_requests: int, time_window: int):
        """Add a custom rate limiter."""
        self.limiters[name] = RateLimiter(max_requests, time_window)
        debug_print(f"Added rate limiter '{name}': {max_requests} requests per {time_window}s")
    
    def check_rate_limit(self, operation: str, identifier: str) -> Tuple[bool, Dict[str, Any]]:
        """
        Check rate limit for an operation and identifier.
        
        Args:
            operation: Type of operation (movement, camera, etc.)
            identifier: Unique identifier (IP, user_id, etc.)
            
        Returns:
            Tuple of (is_allowed, rate_limit_info)
        """
        if operation not in self.limiters:
            # If no specific limiter, use general API limiter
            operation = "api"
        
        limiter = self.limiters.get(operation)
        if not limiter:
            # No rate limiting for this operation
            return True, {"limit": -1, "remaining": -1}
        
        is_allowed, info = limiter.is_allowed(identifier)
        
        if not is_allowed:
            log_error(f"Rate limit exceeded for {operation} by {identifier}")
        
        return is_allowed, info
    
    def reset_limits(self, operation: str = None, identifier: str = None):
        """Reset rate limits."""
        if operation and operation in self.limiters:
            self.limiters[operation].reset(identifier)
        elif not operation:
            # Reset all limiters
            for limiter in self.limiters.values():
                limiter.reset(identifier)
    
    def get_all_stats(self) -> Dict[str, Any]:
        """Get statistics for all rate limiters."""
        stats = {}
        for name, limiter in self.limiters.items():
            stats[name] = limiter.get_stats()
        return stats
    
    def update_limit(self, operation: str, max_requests: int, time_window: int):
        """Update rate limit for an operation."""
        if operation in self.limiters:
            self.limiters[operation] = RateLimiter(max_requests, time_window)
            debug_print(f"Updated rate limit for '{operation}': {max_requests} per {time_window}s")
        else:
            self.add_limiter(operation, max_requests, time_window)

# Global rate limit manager
rate_limit_manager = RateLimitManager()

def check_rate_limit(operation: str, identifier: str) -> Tuple[bool, Dict[str, Any]]:
    """Check if request is within rate limits."""
    return rate_limit_manager.check_rate_limit(operation, identifier)

def reset_rate_limits(operation: str = None, identifier: str = None):
    """Reset rate limits."""
    rate_limit_manager.reset_limits(operation, identifier)

def get_rate_limit_stats() -> Dict[str, Any]:
    """Get rate limiting statistics."""
    return rate_limit_manager.get_all_stats()

def update_rate_limit(operation: str, max_requests: int, time_window: int):
    """Update rate limit for an operation."""
    rate_limit_manager.update_limit(operation, max_requests, time_window)

# Decorator for rate limiting
def rate_limited(operation: str, get_identifier_func=None):
    """
    Decorator to apply rate limiting to functions.
    
    Args:
        operation: Type of operation for rate limiting
        get_identifier_func: Function to extract identifier from function args
    """
    def decorator(func):
        async def wrapper(*args, **kwargs):
            # Default identifier extraction (can be customized)
            identifier = "default"
            if get_identifier_func:
                identifier = get_identifier_func(*args, **kwargs)
            elif len(args) > 0:
                # Try to get identifier from first argument
                identifier = str(args[0]) if args[0] else "default"
            
            is_allowed, rate_info = check_rate_limit(operation, identifier)
            
            if not is_allowed:
                raise Exception(f"Rate limit exceeded for {operation}. Try again in {rate_info.get('reset_time', 60)} seconds.")
            
            return await func(*args, **kwargs)
        return wrapper
    return decorator
