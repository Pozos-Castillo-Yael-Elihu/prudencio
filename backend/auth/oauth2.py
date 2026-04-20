"""OAuth2 implementation for Prudencio robot system."""

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm, SecurityScopes
from fastapi.security.utils import get_authorization_scheme_param
from fastapi import Request
from typing import Optional
from .jwt_auth import jwt_auth, fake_users_db, TokenData

# OAuth2 scheme
oauth2_scheme = OAuth2PasswordBearer(
    tokenUrl="token",
    scopes={
        "robot:read": "Read robot status and sensors",
        "robot:control": "Control robot movement and actions",
        "camera:read": "Read camera feed",
        "camera:control": "Control camera settings",
        "system:admin": "Full system administration"
    }
)

class OAuth2Handler:
    """OAuth2 authentication handler."""
    
    def __init__(self):
        self.jwt_auth = jwt_auth
        self.users_db = fake_users_db
    
    async def get_current_user(
        self, 
        security_scopes: SecurityScopes, 
        token: str = Depends(oauth2_scheme)
    ) -> TokenData:
        """Get current user with security scopes validation."""
        if security_scopes.scopes:
            authenticate_value = f'Bearer scope="{security_scopes.scope_str}"'
        else:
            authenticate_value = "Bearer"
        
        credentials_exception = HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Could not validate credentials",
            headers={"WWW-Authenticate": authenticate_value},
        )
        
        try:
            token_data = self.jwt_auth.get_current_user(token)
        except HTTPException:
            raise credentials_exception
        
        user = self.users_db.get(token_data.username)
        if user is None:
            raise credentials_exception
        
        for scope in security_scopes.scopes:
            if scope not in token_data.scopes:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Not enough permissions",
                    headers={"WWW-Authenticate": authenticate_value},
                )
        
        return token_data
    
    async def get_current_active_user(
        self, 
        current_user: TokenData = Depends(get_current_user)
    ) -> TokenData:
        """Get current active user."""
        user = self.users_db.get(current_user.username)
        if not user or not user.is_active:
            raise HTTPException(status_code=400, detail="Inactive user")
        return current_user
    
    async def get_admin_user(
        self, 
        current_user: TokenData = Depends(get_current_user)
    ) -> TokenData:
        """Get current user with admin privileges."""
        user = self.users_db.get(current_user.username)
        if not user or not user.is_admin:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Not enough permissions. Admin access required."
            )
        return current_user

# Global OAuth2 handler instance
oauth2_handler = OAuth2Handler()

# Dependency functions for FastAPI
async def get_current_user(
    security_scopes: SecurityScopes, 
    token: str = Depends(oauth2_scheme)
) -> TokenData:
    """Dependency to get current user."""
    return await oauth2_handler.get_current_user(security_scopes, token)

async def get_current_active_user(
    current_user: TokenData = Depends(get_current_user)
) -> TokenData:
    """Dependency to get current active user."""
    return await oauth2_handler.get_current_active_user(current_user)

async def get_admin_user(
    current_user: TokenData = Depends(get_current_user)
) -> TokenData:
    """Dependency to get admin user."""
    return await oauth2_handler.get_admin_user(current_user)

# Scoped dependencies
def require_robot_read():
    """Require robot read permissions."""
    return Depends(lambda: get_current_user(SecurityScopes(["robot:read"])))

def require_robot_control():
    """Require robot control permissions."""
    return Depends(lambda: get_current_user(SecurityScopes(["robot:control"])))

def require_camera_read():
    """Require camera read permissions."""
    return Depends(lambda: get_current_user(SecurityScopes(["camera:read"])))

def require_camera_control():
    """Require camera control permissions."""
    return Depends(lambda: get_current_user(SecurityScopes(["camera:control"])))

def require_system_admin():
    """Require system admin permissions."""
    return Depends(lambda: get_current_user(SecurityScopes(["system:admin"])))
