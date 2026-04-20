"""CSRF protection for Prudencio robot system."""

import secrets
import time
from typing import Dict, Any, Optional
from datetime import datetime, timedelta
from backend.utils.logger import log_error, debug_print

class CSRFTokenManager:
    """Manages CSRF tokens for security."""
    
    def __init__(self, token_lifetime: int = 3600):  # 1 hour default
        self.tokens: Dict[str, Dict[str, Any]] = {}
        self.token_lifetime = token_lifetime
    
    def generate_token(self, user_id: str = None) -> str:
        """Generate a new CSRF token."""
        token = secrets.token_urlsafe(32)
        
        self.tokens[token] = {
            "user_id": user_id,
            "created_at": datetime.now(),
            "expires_at": datetime.now() + timedelta(seconds=self.token_lifetime),
            "used": False
        }
        
        debug_print(f"Generated CSRF token for user: {user_id}")
        return token
    
    def validate_token(self, token: str, user_id: str = None, consume: bool = True) -> bool:
        """Validate a CSRF token."""
        if not token or token not in self.tokens:
            log_error(f"Invalid CSRF token: {token}")
            return False
        
        token_data = self.tokens[token]
        
        # Check if token has expired
        if datetime.now() > token_data["expires_at"]:
            log_error("CSRF token has expired")
            del self.tokens[token]
            return False
        
        # Check if token has already been used (if one-time use)
        if consume and token_data["used"]:
            log_error("CSRF token already used")
            return False
        
        # Check if token belongs to the correct user
        if user_id and token_data["user_id"] != user_id:
            log_error(f"CSRF token user mismatch: expected {user_id}, got {token_data['user_id']}")
            return False
        
        # Mark token as used if consuming
        if consume:
            token_data["used"] = True
        
        debug_print(f"CSRF token validated successfully for user: {user_id}")
        return True
    
    def cleanup_expired_tokens(self):
        """Remove expired tokens."""
        now = datetime.now()
        expired_tokens = [
            token for token, data in self.tokens.items()
            if now > data["expires_at"]
        ]
        
        for token in expired_tokens:
            del self.tokens[token]
        
        if expired_tokens:
            debug_print(f"Cleaned up {len(expired_tokens)} expired CSRF tokens")
    
    def revoke_token(self, token: str) -> bool:
        """Revoke a specific token."""
        if token in self.tokens:
            del self.tokens[token]
            debug_print(f"CSRF token revoked: {token}")
            return True
        return False
    
    def revoke_user_tokens(self, user_id: str) -> int:
        """Revoke all tokens for a specific user."""
        tokens_to_revoke = [
            token for token, data in self.tokens.items()
            if data["user_id"] == user_id
        ]
        
        for token in tokens_to_revoke:
            del self.tokens[token]
        
        debug_print(f"Revoked {len(tokens_to_revoke)} CSRF tokens for user: {user_id}")
        return len(tokens_to_revoke)
    
    def get_token_info(self, token: str) -> Optional[Dict[str, Any]]:
        """Get information about a token."""
        if token in self.tokens:
            data = self.tokens[token].copy()
            data["created_at"] = data["created_at"].isoformat()
            data["expires_at"] = data["expires_at"].isoformat()
            return data
        return None
    
    def get_stats(self) -> Dict[str, Any]:
        """Get CSRF token statistics."""
        now = datetime.now()
        active_tokens = sum(1 for data in self.tokens.values() if now <= data["expires_at"])
        expired_tokens = len(self.tokens) - active_tokens
        used_tokens = sum(1 for data in self.tokens.values() if data["used"])
        
        return {
            "total_tokens": len(self.tokens),
            "active_tokens": active_tokens,
            "expired_tokens": expired_tokens,
            "used_tokens": used_tokens,
            "token_lifetime": self.token_lifetime
        }

# Global CSRF manager instance
csrf_manager = CSRFTokenManager()

def generate_csrf_token(user_id: str = None) -> str:
    """Generate a new CSRF token."""
    return csrf_manager.generate_token(user_id)

def validate_csrf_token(token: str, user_id: str = None, consume: bool = True) -> bool:
    """Validate a CSRF token."""
    return csrf_manager.validate_token(token, user_id, consume)

def cleanup_csrf_tokens():
    """Clean up expired CSRF tokens."""
    csrf_manager.cleanup_expired_tokens()

def revoke_csrf_token(token: str) -> bool:
    """Revoke a specific CSRF token."""
    return csrf_manager.revoke_token(token)

def revoke_user_csrf_tokens(user_id: str) -> int:
    """Revoke all CSRF tokens for a user."""
    return csrf_manager.revoke_user_tokens(user_id)
