"""
IsoCDR Authentication Routes
Handles user registration and login.
"""

from datetime import datetime
from fastapi import APIRouter, HTTPException, status

from app.auth.jwt_handler import authenticate_user, create_token, create_user
from app.config import settings
from app.models.schemas import (
    APIResponse,
    TokenResponse,
    UserLogin,
    UserRegister,
    UserResponse,
)

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/register", response_model=APIResponse)
async def register(user_data: UserRegister):
    """Register a new user account."""
    try:
        user = create_user(
            username=user_data.username,
            password=user_data.password,
            email=user_data.email,
        )
        return APIResponse(
            success=True,
            message="User registered successfully",
            data=user,
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Registration failed: {str(e)}",
        )


@router.post("/login", response_model=APIResponse)
async def login(credentials: UserLogin):
    """Authenticate and receive a JWT token."""
    user = authenticate_user(credentials.username, credentials.password)

    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password",
        )

    token = create_token(user)

    return APIResponse(
        success=True,
        message="Login successful",
        data=TokenResponse(
            access_token=token,
            token_type="bearer",
            expires_in=settings.JWT_EXPIRATION_MINUTES * 60,
        ).model_dump(),
    )
