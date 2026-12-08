"""Parola hash'leme ve JWT erişim token'ları.

- Parolalar Argon2id ile hash'lenir (pwdlib, FastAPI dokümanlarının güncel önerisi).
- Erişim token'ları HS256 imzalı JWT'dir; `sub` alanında kullanıcı kimliği taşır.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from functools import lru_cache

import jwt
from pwdlib import PasswordHash
from pydantic import BaseModel, ValidationError

from app.core.config import Settings

_password_hash = PasswordHash.recommended()


class TokenPayload(BaseModel):
    """Doğrulanmış JWT içeriği."""

    sub: str
    exp: int
    iat: int
    type: str = "access"


def hash_password(password: str) -> str:
    """Parolayı Argon2id ile hash'ler."""
    return _password_hash.hash(password)


def verify_password(password: str, hashed: str) -> bool:
    """Düz parolayı kayıtlı hash ile karşılaştırır."""
    return _password_hash.verify(password, hashed)


@lru_cache
def _dummy_hash() -> str:
    return _password_hash.hash("fishcast-timing-equalizer")


def verify_password_dummy() -> None:
    """Kullanıcı bulunamadığında da hash doğrulaması yapar.

    Böylece "bu e-posta kayıtlı mı?" sorusu yanıt süresinden anlaşılamaz
    (timing tabanlı kullanıcı keşfi önlenir).
    """
    _password_hash.verify("not-the-password", _dummy_hash())


def create_access_token(subject: str, settings: Settings) -> tuple[str, int]:
    """Kullanıcı için imzalı erişim token'ı üretir.

    Returns:
        (token, saniye cinsinden geçerlilik süresi)
    """
    now = datetime.now(tz=UTC)
    expires_in = settings.access_token_expire_minutes * 60
    payload = {
        "sub": subject,
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(seconds=expires_in)).timestamp()),
        "type": "access",
    }
    token = jwt.encode(payload, settings.secret_key.get_secret_value(), algorithm=settings.jwt_algorithm)
    return token, expires_in


def decode_access_token(token: str, settings: Settings) -> TokenPayload | None:
    """Token'ı doğrular; süresi dolmuş/bozuk/yanlış imzalı ise None döner."""
    try:
        raw = jwt.decode(
            token,
            settings.secret_key.get_secret_value(),
            algorithms=[settings.jwt_algorithm],
            options={"require": ["sub", "exp", "iat"]},
        )
        payload = TokenPayload.model_validate(raw)
    except (jwt.PyJWTError, ValidationError):
        return None
    if payload.type != "access":
        return None
    return payload
