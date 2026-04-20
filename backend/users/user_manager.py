"""
Sistema de gestión de usuarios para el proyecto Prudencio.
Maneja autenticación, autorización, perfiles y permisos.
"""

import hashlib
import secrets
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
from enum import Enum
from dataclasses import dataclass, asdict
import json
import logging
from passlib.context import CryptContext
import jwt

logger = logging.getLogger(__name__)

class UserRole(str, Enum):
    """Roles de usuario en el sistema."""
    ADMIN = "admin"
    OPERATOR = "operator"
    VIEWER = "viewer"
    GUEST = "guest"

class UserStatus(str, Enum):
    """Estados de usuario."""
    ACTIVE = "active"
    INACTIVE = "inactive"
    SUSPENDED = "suspended"
    PENDING_ACTIVATION = "pending_activation"

@dataclass
class User:
    """Representa un usuario del sistema."""
    id: str
    username: str
    email: str
    hashed_password: str
    role: UserRole
    status: UserStatus
    created_at: datetime
    last_login: Optional[datetime]
    permissions: List[str]
    profile: Dict[str, Any]
    settings: Dict[str, Any]
    
    def __post_init__(self):
        if self.profile is None:
            self.profile = {}
        if self.settings is None:
            self.settings = {}

@dataclass
class Session:
    """Representa una sesión de usuario."""
    session_id: str
    user_id: str
    created_at: datetime
    expires_at: datetime
    ip_address: str
    user_agent: str
    is_active: bool = True

class UserManager:
    """
    Gestor principal de usuarios del sistema.
    """
    
    def __init__(self, secret_key: str):
        self.secret_key = secret_key
        self.pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
        self.users: Dict[str, User] = {}
        self.sessions: Dict[str, Session] = {}
        self._initialize_default_users()
    
    def _initialize_default_users(self):
        """Inicializa usuarios por defecto del sistema."""
        # Usuario administrador por defecto
        admin_id = "admin-001"
        admin_user = User(
            id=admin_id,
            username="admin",
            email="admin@prudencio.local",
            hashed_password=self.hash_password("admin123"),
            role=UserRole.ADMIN,
            status=UserStatus.ACTIVE,
            created_at=datetime.now(),
            last_login=None,
            permissions=[
                "robot.control", "robot.view", "users.manage", 
                "system.configure", "fleet.manage", "ai.configure"
            ],
            profile={
                "name": "Administrator",
                "department": "System",
                "language": "es"
            },
            settings={
                "theme": "dark",
                "notifications": True,
                "auto_logout": 3600
            }
        )
        self.users[admin_id] = admin_user
        
        # Usuario operador por defecto
        operator_id = "operator-001"
        operator_user = User(
            id=operator_id,
            username="operator",
            email="operator@prudencio.local",
            hashed_password=self.hash_password("operator123"),
            role=UserRole.OPERATOR,
            status=UserStatus.ACTIVE,
            created_at=datetime.now(),
            last_login=None,
            permissions=[
                "robot.control", "robot.view", "fleet.view"
            ],
            profile={
                "name": "Robot Operator",
                "department": "Operations",
                "language": "es"
            },
            settings={
                "theme": "light",
                "notifications": True,
                "auto_logout": 1800
            }
        )
        self.users[operator_id] = operator_user
        
        logger.info("Usuarios por defecto inicializados")
    
    def hash_password(self, password: str) -> str:
        """Hashea una contraseña."""
        return self.pwd_context.hash(password)
    
    def verify_password(self, plain_password: str, hashed_password: str) -> bool:
        """Verifica una contraseña."""
        return self.pwd_context.verify(plain_password, hashed_password)
    
    def create_user(self, user_data: Dict[str, Any]) -> Optional[str]:
        """
        Crea un nuevo usuario.
        """
        try:
            # Verificar que el username y email sean únicos
            if self.get_user_by_username(user_data["username"]):
                logger.error(f"Username {user_data['username']} ya existe")
                return None
            
            if self.get_user_by_email(user_data["email"]):
                logger.error(f"Email {user_data['email']} ya existe")
                return None
            
            user_id = f"user-{secrets.token_hex(8)}"
            
            user = User(
                id=user_id,
                username=user_data["username"],
                email=user_data["email"],
                hashed_password=self.hash_password(user_data["password"]),
                role=UserRole(user_data.get("role", UserRole.VIEWER)),
                status=UserStatus.ACTIVE,
                created_at=datetime.now(),
                last_login=None,
                permissions=user_data.get("permissions", []),
                profile=user_data.get("profile", {}),
                settings=user_data.get("settings", {})
            )
            
            self.users[user_id] = user
            logger.info(f"Usuario {user.username} creado exitosamente")
            
            return user_id
            
        except Exception as e:
            logger.error(f"Error creando usuario: {e}")
            return None
    
    def authenticate_user(self, username: str, password: str) -> Optional[User]:
        """
        Autentica un usuario.
        """
        user = self.get_user_by_username(username)
        if not user:
            return None
        
        if user.status != UserStatus.ACTIVE:
            logger.warning(f"Intento de login con usuario inactivo: {username}")
            return None
        
        if not self.verify_password(password, user.hashed_password):
            logger.warning(f"Contraseña incorrecta para usuario: {username}")
            return None
        
        # Actualizar último login
        user.last_login = datetime.now()
        logger.info(f"Usuario {username} autenticado exitosamente")
        
        return user
    
    def create_session(self, user_id: str, ip_address: str, user_agent: str) -> Optional[str]:
        """
        Crea una nueva sesión para un usuario.
        """
        user = self.users.get(user_id)
        if not user:
            return None
        
        session_id = secrets.token_urlsafe(32)
        expires_at = datetime.now() + timedelta(seconds=user.settings.get("auto_logout", 3600))
        
        session = Session(
            session_id=session_id,
            user_id=user_id,
            created_at=datetime.now(),
            expires_at=expires_at,
            ip_address=ip_address,
            user_agent=user_agent
        )
        
        self.sessions[session_id] = session
        logger.info(f"Sesión creada para usuario {user.username}")
        
        return session_id
    
    def validate_session(self, session_id: str) -> Optional[User]:
        """
        Valida una sesión y retorna el usuario asociado.
        """
        session = self.sessions.get(session_id)
        if not session:
            return None
        
        if not session.is_active:
            return None
        
        if datetime.now() > session.expires_at:
            session.is_active = False
            logger.info(f"Sesión {session_id} expirada")
            return None
        
        user = self.users.get(session.user_id)
        if not user or user.status != UserStatus.ACTIVE:
            session.is_active = False
            return None
        
        return user
    
    def logout_user(self, session_id: str) -> bool:
        """
        Cierra la sesión de un usuario.
        """
        session = self.sessions.get(session_id)
        if session:
            session.is_active = False
            logger.info(f"Usuario deslogueado - sesión {session_id}")
            return True
        return False
    
    def update_user(self, user_id: str, updates: Dict[str, Any]) -> bool:
        """
        Actualiza la información de un usuario.
        """
        user = self.users.get(user_id)
        if not user:
            return False
        
        # Campos que se pueden actualizar directamente
        updatable_fields = ["email", "role", "status", "permissions", "profile", "settings"]
        
        for field, value in updates.items():
            if field in updatable_fields:
                setattr(user, field, value)
            elif field == "password":
                user.hashed_password = self.hash_password(value)
        
        logger.info(f"Usuario {user.username} actualizado")
        return True
    
    def delete_user(self, user_id: str) -> bool:
        """
        Elimina un usuario del sistema.
        """
        if user_id in self.users:
            user = self.users[user_id]
            
            # Cerrar todas las sesiones activas del usuario
            for session in self.sessions.values():
                if session.user_id == user_id:
                    session.is_active = False
            
            del self.users[user_id]
            logger.info(f"Usuario {user.username} eliminado")
            return True
        
        return False
    
    def get_user_by_username(self, username: str) -> Optional[User]:
        """Obtiene un usuario por su username."""
        for user in self.users.values():
            if user.username == username:
                return user
        return None
    
    def get_user_by_email(self, email: str) -> Optional[User]:
        """Obtiene un usuario por su email."""
        for user in self.users.values():
            if user.email == email:
                return user
        return None
    
    def get_user_by_id(self, user_id: str) -> Optional[User]:
        """Obtiene un usuario por su ID."""
        return self.users.get(user_id)
    
    def check_permission(self, user_id: str, permission: str) -> bool:
        """
        Verifica si un usuario tiene un permiso específico.
        """
        user = self.users.get(user_id)
        if not user:
            return False
        
        # Los administradores tienen todos los permisos
        if user.role == UserRole.ADMIN:
            return True
        
        return permission in user.permissions
    
    def get_user_list(self, include_sensitive: bool = False) -> List[Dict[str, Any]]:
        """
        Obtiene la lista de todos los usuarios.
        """
        user_list = []
        
        for user in self.users.values():
            user_dict = asdict(user)
            
            if not include_sensitive:
                # Remover información sensible
                user_dict.pop("hashed_password", None)
            
            user_list.append(user_dict)
        
        return user_list
    
    def get_active_sessions(self) -> List[Dict[str, Any]]:
        """
        Obtiene la lista de sesiones activas.
        """
        active_sessions = []
        
        for session in self.sessions.values():
            if session.is_active and datetime.now() <= session.expires_at:
                session_dict = asdict(session)
                
                # Añadir información del usuario
                user = self.users.get(session.user_id)
                if user:
                    session_dict["username"] = user.username
                    session_dict["user_role"] = user.role
                
                active_sessions.append(session_dict)
        
        return active_sessions
    
    def cleanup_expired_sessions(self) -> int:
        """
        Limpia sesiones expiradas y retorna el número de sesiones eliminadas.
        """
        now = datetime.now()
        expired_sessions = []
        
        for session_id, session in self.sessions.items():
            if now > session.expires_at or not session.is_active:
                expired_sessions.append(session_id)
        
        for session_id in expired_sessions:
            del self.sessions[session_id]
        
        if expired_sessions:
            logger.info(f"Limpiadas {len(expired_sessions)} sesiones expiradas")
        
        return len(expired_sessions)
    
    def get_user_stats(self) -> Dict[str, Any]:
        """
        Obtiene estadísticas de usuarios.
        """
        total_users = len(self.users)
        active_users = sum(1 for u in self.users.values() if u.status == UserStatus.ACTIVE)
        role_counts = {}
        
        for role in UserRole:
            role_counts[role] = sum(1 for u in self.users.values() if u.role == role)
        
        active_sessions = len([s for s in self.sessions.values() if s.is_active])
        
        return {
            "total_users": total_users,
            "active_users": active_users,
            "users_by_role": role_counts,
            "active_sessions": active_sessions,
            "timestamp": datetime.now().isoformat()
        }
