"""JWT Authentication module for Prudencio robot system."""

import jwt
import bcrypt
from datetime import datetime, timedelta
from typing import Optional, Dict, Any
from fastapi import HTTPException, status
from pydantic import BaseModel

class JWTConfig:
    """JWT configuration settings."""
    SECRET_KEY = "prudencio_robot_secret_key_2024"  # Should be in environment variable
    ALGORITHM = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES = 30
    REFRESH_TOKEN_EXPIRE_DAYS = 7

class TokenData(BaseModel):
    """Token data model."""
    username: Optional[str] = None
    scopes: list[str] = []

class UserInDB(BaseModel):
    """User model for database."""
    username: str
    email: str
    hashed_password: str
    is_active: bool = True
    is_admin: bool = False
    permissions: list[str] = []

class JWTAuth:
    """JWT Authentication handler."""
    
    def __init__(self, config: JWTConfig = None):
        self.config = config or JWTConfig()
    
    def verify_password(self, plain_password: str, hashed_password: str) -> bool:
        """Verify a password against its hash."""
        return bcrypt.checkpw(plain_password.encode('utf-8'), hashed_password.encode('utf-8'))
    
    def get_password_hash(self, password: str) -> str:
        """Hash a password."""
        salt = bcrypt.gensalt()
        return bcrypt.hashpw(password.encode('utf-8'), salt).decode('utf-8')
    
    def create_access_token(self, data: Dict[str, Any], expires_delta: Optional[timedelta] = None) -> str:
        """Create JWT access token."""
        to_encode = data.copy()
        if expires_delta:
            expire = datetime.utcnow() + expires_delta
        else:
            expire = datetime.utcnow() + timedelta(minutes=self.config.ACCESS_TOKEN_EXPIRE_MINUTES)
        
        to_encode.update({"exp": expire, "type": "access"})
        encoded_jwt = jwt.encode(to_encode, self.config.SECRET_KEY, algorithm=self.config.ALGORITHM)
        return encoded_jwt
    
    def create_refresh_token(self, data: Dict[str, Any]) -> str:
        """Create JWT refresh token."""
        to_encode = data.copy()
        expire = datetime.utcnow() + timedelta(days=self.config.REFRESH_TOKEN_EXPIRE_DAYS)
        to_encode.update({"exp": expire, "type": "refresh"})
        encoded_jwt = jwt.encode(to_encode, self.config.SECRET_KEY, algorithm=self.config.ALGORITHM)
        return encoded_jwt
    
    def verify_token(self, token: str) -> Dict[str, Any]:
        """Verify and decode JWT token."""
        try:
            payload = jwt.decode(token, self.config.SECRET_KEY, algorithms=[self.config.ALGORITHM])
            return payload
        except jwt.ExpiredSignatureError:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Token has expired",
                headers={"WWW-Authenticate": "Bearer"},
            )
        except jwt.JWTError:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Could not validate credentials",
                headers={"WWW-Authenticate": "Bearer"},
            )
    
    def get_current_user(self, token: str) -> TokenData:
        """Get current user from token."""
        payload = self.verify_token(token)
        username: str = payload.get("sub")
        if username is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Could not validate credentials",
                headers={"WWW-Authenticate": "Bearer"},
            )
        token_scopes = payload.get("scopes", [])
        return TokenData(username=username, scopes=token_scopes)
    
    def authenticate_user(self, username: str, password: str, user_db: Dict[str, UserInDB]) -> Optional[UserInDB]:
        """Authenticate user with username and password."""
        user = user_db.get(username)
        if not user:
            return None
        if not self.verify_password(password, user.hashed_password):
            return None
        return user

# Global JWT auth instance
jwt_auth = JWTAuth()

# Sample users database (should be replaced with real database)
fake_users_db = {
    "admin": UserInDB(
        username="admin",
        email="admin@prudencio.com",
        hashed_password=jwt_auth.get_password_hash("admin123"),
        is_admin=True,
        permissions=["robot:control", "robot:read", "system:admin"]
    ),
    "operator": UserInDB(
        username="operator",
        email="operator@prudencio.com",
        hashed_password=jwt_auth.get_password_hash("operator123"),
        permissions=["robot:control", "robot:read"]
    ),
    "viewer": UserInDB(
        username="viewer",
        email="viewer@prudencio.com",
        hashed_password=jwt_auth.get_password_hash("viewer123"),
        permissions=["robot:read"]
    )
}
