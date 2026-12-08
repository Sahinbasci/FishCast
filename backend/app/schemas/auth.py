"""Kimlik doğrulama ve kullanıcı şemaları."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, EmailStr, Field, field_validator

from app.schemas.base import ApiModel


class UserCreate(ApiModel):
    """`POST /auth/register` gövdesi."""

    email: EmailStr
    password: str = Field(min_length=8, max_length=128, description="En az 8 karakter")
    display_name: str = Field(min_length=2, max_length=80)

    @field_validator("email")
    @classmethod
    def _lower_email(cls, value: str) -> str:
        return value.lower()

    @field_validator("display_name")
    @classmethod
    def _strip_name(cls, value: str) -> str:
        value = " ".join(value.split())
        if len(value) < 2:
            raise ValueError("Görünen ad en az 2 karakter olmalı")
        return value

    model_config = {
        "json_schema_extra": {
            "examples": [{"email": "balikci@example.com", "password": "lufer-2026!", "displayName": "Kıyı Avcısı"}]
        }
    }


class UserUpdate(ApiModel):
    """`PATCH /users/me` gövdesi."""

    display_name: str | None = Field(default=None, min_length=2, max_length=80)
    current_password: str | None = Field(default=None, description="Parola değişikliği için zorunlu")
    new_password: str | None = Field(default=None, min_length=8, max_length=128)


class UserPublic(ApiModel):
    """Kullanıcının herkese gösterilebilir bilgileri (parola hash'i asla dönmez)."""

    id: int
    email: EmailStr
    display_name: str
    created_at: datetime


class Token(BaseModel):
    """OAuth2 token yanıtı.

    OAuth2 standardı gereği alanlar snake_case'tir (`access_token`);
    Swagger'daki **Authorize** düğmesi bu formatı bekler.
    """

    access_token: str
    token_type: str = "bearer"
    expires_in: int = Field(description="Saniye cinsinden geçerlilik süresi")


class FavoriteOut(ApiModel):
    """Favori mera."""

    spot_id: str
    spot_name: str
    region_id: str
    created_at: datetime
