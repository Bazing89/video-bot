"""Database-backed authentication routes."""

import os
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.security import OAuth2PasswordRequestForm
from jose import jwt
from passlib.context import CryptContext
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import select

from models.database_models import User

router = APIRouter()
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
SECRET_KEY = os.getenv("SECRET_KEY", "development-only-change-me")
ALGORITHM = os.getenv("ALGORITHM", "HS256")


class RegisterRequest(BaseModel):
    username: str = Field(min_length=3, max_length=50)
    email: EmailStr
    password: str = Field(min_length=8)


def create_access_token(user_id: int) -> str:
    expires = datetime.now(timezone.utc) + timedelta(minutes=15)
    return jwt.encode({"sub": str(user_id), "exp": expires}, SECRET_KEY, algorithm=ALGORITHM)


@router.post("/register")
async def register_user(payload: RegisterRequest, request: Request):
    async with request.app.state.session_factory() as session:
        existing = await session.scalar(select(User).where((User.username == payload.username) | (User.email == payload.email)))
        if existing:
            raise HTTPException(status_code=409, detail="Username or email already registered")
        user = User(username=payload.username, email=payload.email, hashed_password=pwd_context.hash(payload.password))
        session.add(user)
        await session.commit()
        await session.refresh(user)
        return {"access_token": create_access_token(user.id), "token_type": "bearer", "user": {"id": user.id, "username": user.username, "email": user.email}}


@router.post("/login")
async def login(request: Request, form_data: OAuth2PasswordRequestForm = Depends()):
    async with request.app.state.session_factory() as session:
        user = await session.scalar(select(User).where(User.username == form_data.username))
        if not user or not pwd_context.verify(form_data.password, user.hashed_password) or not user.is_active:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")
        return {"access_token": create_access_token(user.id), "token_type": "bearer", "user": {"id": user.id, "username": user.username, "email": user.email}}


@router.post("/refresh")
async def refresh_token():
    raise HTTPException(status_code=501, detail="Refresh tokens are not enabled yet; log in again.")
