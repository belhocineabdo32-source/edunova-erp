from __future__ import annotations

from app.api.v1.identity.auth import router as auth_router
from app.api.v1.identity.authorization import router as authorization_router
from app.api.v1.identity.exceptions import register_identity_exception_handlers
from app.api.v1.identity.roles import router as roles_router
from app.api.v1.identity.sessions import router as sessions_router
from app.api.v1.identity.tenants import router as tenants_router
from app.api.v1.identity.users import router as users_router

__all__ = [
    "auth_router",
    "authorization_router",
    "register_identity_exception_handlers",
    "roles_router",
    "sessions_router",
    "tenants_router",
    "users_router",
]