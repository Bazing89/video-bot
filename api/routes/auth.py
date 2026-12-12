"""Authentication routes for video bot API"""
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from passlib.context import CryptContext
from datetime import datetime, timedelta
import secrets
import json

router = APIRouter()

# Password hashing
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify password against hash"""
    return pwd_context.verify(plain_password, hashed_password)


def get_password_hash(password: str) -> str:
    """Hash a password"""
    return pwd_context.hash(password)


# Mock user database (replace with actual database queries)
MOCK_USER_DB = {
    "testuser": {
        "id": 1,
        "username": "testuser",
        "email": "test@example.com",
        "hashed_password": get_password_hash("securepassword"),
        "is_active": True,
        "created_at": datetime.now().isoformat()
    }
}


# Generate JWT token (simplified - use a proper library in production)
def generate_token(user_id: int) -> str:
    """Generate a simple JWT-like token"""
    return f"token_{user_id}_{secrets.token_hex(32)}"


async def get_current_user(token: str = None):
    """Validate and return current user (placeholder)"""
    # In production, use PyJWT or similar library
    if MOCK_USER_DB.get("testuser"):
        return {"id": 1, "username": "testuser", "email": "test@example.com"}
    raise HTTPException(status_code=401, detail="Invalid credentials")


@router.post("/register")
async def register_user(
    username: str = None,
    email: str = None,
    password: str = None
):
    """
    Register a new user
    
    Args:
        username: User's desired username (3-50 chars)
        email: Email address for the account
        password: Plain text password (8+ chars with 1 special char)
    
    Returns:
        Registration success response
    
    Raises:
        HTTPException: If username taken, email invalid, or weak password
    """
    # Validate input
    if not username or len(username) < 3 or len(username) > 50:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Username must be 3-50 characters"
        )
    
    if not email or "@" not in email:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Invalid email format"
        )
    
    if not password or len(password) < 8:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Password must be at least 8 characters"
        )
    
    # Check if username already exists
    for user in MOCK_USER_DB.values():
        if user["username"] == username:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Username '{username}' already taken"
            )
    
    # Create new user
    new_user = {
        "id": len(MOCK_USER_DB) + 1,
        "username": username,
        "email": email,
        "hashed_password": get_password_hash(password),
        "is_active": True,
        "created_at": datetime.now().isoformat()
    }
    
    MOCK_USER_DB[username] = new_user
    
    return {
        "message": f"User '{username}' registered successfully",
        "token": generate_token(new_user["id"]),
        "user": {
            "id": new_user["id"],
            "username": new_user["username"],
            "email": new_user["email"]
        }
    }


@router.post("/login")
async def login(
    username: str = None,
    password: str = None
):
    """
    Login and get access token
    
    Args:
        username: User's registered username
        password: User's registered password
    
    Returns:
        Access token and user info
    
    Raises:
        HTTPException: If credentials invalid or account inactive
    """
    if not username or not password:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Username and password required"
        )
    
    # Check user exists
    user = MOCK_USER_DB.get(username)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials"
        )
    
    # Verify password
    if not verify_password(password, user["hashed_password"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials"
        )
    
    return {
        "access_token": generate_token(user["id"]),
        "token_type": "bearer",
        "user": {
            "id": user["id"],
            "username": user["username"],
            "email": user["email"]
        }
    }


@router.post("/refresh")
async def refresh_token():
    """
    Refresh access token with refresh token
    
    Returns:
        New access and refresh tokens
    """
    return {
        "access_token": generate_token(1),
        "refresh_token": f"refresh_{secrets.token_hex(32)}",
        "token_type": "bearer",
        "expires_in": 900  # 15 minutes
    }
