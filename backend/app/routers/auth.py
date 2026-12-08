"""Kimlik doğrulama: kayıt ve OAuth2 parola akışıyla token alma.

Swagger (`/docs`) üzerinden denemek için:
1. `POST /auth/register` ile hesap oluşturun.
2. Sağ üstteki **Authorize** düğmesine e-posta (username) ve parolanızı girin.
3. Kilitli uçlar artık token ile çağrılır.
"""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.exc import IntegrityError
from sqlmodel import col, select

from app.core.errors import RESPONSES_429, ErrorResponse
from app.core.ratelimit import RateLimiter
from app.core.security import create_access_token, hash_password, verify_password, verify_password_dummy
from app.dependencies import SessionDep, SettingsDep
from app.models.tables import User
from app.schemas.auth import Token, UserCreate, UserPublic

router = APIRouter(prefix="/auth", tags=["Auth"])


@router.post(
    "/register",
    response_model=UserPublic,
    status_code=status.HTTP_201_CREATED,
    summary="Hesap oluştur",
    responses={409: {"model": ErrorResponse, "description": "E-posta zaten kayıtlı"}, **RESPONSES_429},
    dependencies=[Depends(RateLimiter(times=5, seconds=60, scope="register"))],
)
def register(data: UserCreate, session: SessionDep) -> User:
    """Yeni kullanıcı oluşturur. Parola Argon2id ile hash'lenerek saklanır."""
    exists = session.exec(select(User.id).where(col(User.email) == data.email)).first()
    if exists is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Bu e-posta adresi zaten kayıtlı.")

    user = User(
        email=data.email,
        display_name=data.display_name,
        hashed_password=hash_password(data.password),
    )
    session.add(user)
    try:
        session.commit()
    except IntegrityError as exc:  # aynı anda iki kayıt isteği
        session.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Bu e-posta adresi zaten kayıtlı.") from exc
    session.refresh(user)
    return user


@router.post(
    "/token",
    response_model=Token,
    summary="Giriş yap (token al)",
    responses={401: {"model": ErrorResponse, "description": "E-posta ya da parola hatalı"}, **RESPONSES_429},
    dependencies=[Depends(RateLimiter(times=10, seconds=60, scope="login"))],
)
def login(
    form: Annotated[OAuth2PasswordRequestForm, Depends()],
    session: SessionDep,
    settings: SettingsDep,
) -> Token:
    """OAuth2 "password" akışı: `username` alanına e-posta, `password` alanına parola.

    Başarılı girişte JWT erişim token'ı döner. Sonraki isteklerde
    `Authorization: Bearer <token>` başlığıyla gönderin.
    """
    user = session.exec(select(User).where(col(User.email) == form.username.strip().lower())).first()
    if user is None:
        verify_password_dummy()
        valid = False
    else:
        valid = verify_password(form.password, user.hashed_password)

    if user is None or not valid or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="E-posta ya da parola hatalı.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    token, expires_in = create_access_token(str(user.id), settings)
    return Token(access_token=token, expires_in=expires_in)
