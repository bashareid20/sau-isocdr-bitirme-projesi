"""
IsoCDR JWT Authentication Handler
Handles token creation, validation, and user management.
"""

import hashlib
import json
import os
import uuid
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.config import settings

security = HTTPBearer(auto_error=False)

# Simple file-based user store (replace with PostgreSQL in production)
USERS_FILE = settings.BASE_DIR / "users.json"


def _load_users() -> dict:
    """Load users from JSON file."""
    if USERS_FILE.exists():
        with open(USERS_FILE, "r") as f:
            return json.load(f)
    return {}


def _save_users(users: dict):
    """Save users to JSON file."""
    with open(USERS_FILE, "w") as f:
        json.dump(users, f, indent=2, default=str)


def hash_password(password: str) -> str:
    """Hash password with SHA-256 and salt."""
    salt = os.getenv("PASSWORD_SALT", "isocdr-salt")
    return hashlib.sha256(f"{salt}{password}".encode()).hexdigest()


def create_user(username: str, password: str, email: Optional[str] = None) -> dict:
    """Create a new user."""
    users = _load_users()

    if username in users:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Username already exists"
        )

    user_id = str(uuid.uuid4())
    users[username] = {
        "id": user_id,
        "username": username,
        "password_hash": hash_password(password),
        "email": email,
        "created_at": datetime.utcnow().isoformat(),
    }
    _save_users(users)

    return {
        "id": user_id,
        "username": username,
        "email": email,
        "created_at": users[username]["created_at"],
    }


def authenticate_user(username: str, password: str) -> Optional[dict]:
    """Authenticate user credentials."""
    users = _load_users()
    user = users.get(username)

    if not user:
        return None

    if user["password_hash"] != hash_password(password):
        return None

    return {
        "id": user["id"],
        "username": user["username"],
        "email": user.get("email"),
    }


def create_token(user_data: dict) -> str:
    """Create a JWT token for authenticated user."""
    payload = {
        "sub": user_data["id"],
        "username": user_data["username"],
        "exp": datetime.utcnow() + timedelta(minutes=settings.JWT_EXPIRATION_MINUTES),
        "iat": datetime.utcnow(),
    }
    return jwt.encode(payload, settings.SECRET_KEY, algorithm=settings.JWT_ALGORITHM)


def verify_token(token: str) -> dict:
    """Verify and decode a JWT token."""
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.JWT_ALGORITHM])
        return payload
    except jwt.ExpiredSignatureError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token has expired"
        )
    except jwt.InvalidTokenError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token"
        )


async def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
) -> Optional[dict]:
    """
    Get current user from JWT token.
    Returns None if no token provided (for optional auth endpoints).
    """
    if credentials is None:
        return None

    payload = verify_token(credentials.credentials)
    return {
        "id": payload["sub"],
        "username": payload["username"],
    }


async def require_auth(
    credentials: HTTPAuthorizationCredentials = Depends(HTTPBearer()),
) -> dict:
    """Require authentication - raises 401 if no valid token."""
    payload = verify_token(credentials.credentials)
    return {
        "id": payload["sub"],
        "username": payload["username"],
    }
