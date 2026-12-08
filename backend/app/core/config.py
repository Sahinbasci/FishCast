"""Uygulama ayarları (pydantic-settings).

Tüm ortam değişkenleri tek bir tipli `Settings` sınıfında toplanır. Önceden
`os.getenv(...)` çağrıları main.py, router'lar ve servislere dağılmıştı.

Değerler sırasıyla: ortam değişkeni → `.env` dosyası → varsayılan.
"""

from __future__ import annotations

import logging
from functools import lru_cache
from pathlib import Path
from typing import Annotated, Literal

from pydantic import AliasChoices, Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict

logger = logging.getLogger(__name__)

API_PREFIX = "/api/v1"
"""Tüm uçların öneki (sabit; OAuth2 tokenUrl da buna bağlı)."""

BACKEND_DIR = Path(__file__).resolve().parent.parent.parent
DEFAULT_SQLITE_URL = f"sqlite:///{BACKEND_DIR / '.runtime' / 'fishcast.db'}"

# Yalnızca geliştirme/test içindir; production'da kullanılması engellenir.
_DEV_SECRET_KEY = "dev-only-insecure-secret-key-change-me-in-production"

DEFAULT_CORS_ORIGINS = [
    "http://localhost:3000",
    "http://localhost:3001",
    "http://127.0.0.1:3000",
    "http://127.0.0.1:3001",
    "https://fish-cast.vercel.app",
]


class Settings(BaseSettings):
    """FishCast API yapılandırması."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "FishCast API"
    environment: Literal["development", "test", "production"] = "development"

    # --- Veritabanı ---
    database_url: str = Field(
        default=DEFAULT_SQLITE_URL,
        description="SQLAlchemy bağlantı adresi. Yerelde SQLite, production'da Postgres (Neon, havuzlu).",
    )
    database_url_unpooled: str | None = Field(
        default=None,
        validation_alias=AliasChoices("DATABASE_URL_UNPOOLED", "database_url_unpooled"),
        description="Şema kurulumu (DDL) için doğrudan bağlantı. Neon bunu PgBouncer'sız önerir.",
    )

    # --- Kimlik doğrulama (JWT) ---
    secret_key: SecretStr = SecretStr(_DEV_SECRET_KEY)
    jwt_algorithm: Literal["HS256", "HS384", "HS512"] = "HS256"
    access_token_expire_minutes: int = Field(default=60 * 24 * 7, ge=5, le=60 * 24 * 30)

    # --- CORS ---
    cors_allowed_origins: Annotated[list[str], NoDecode] = Field(
        default_factory=lambda: list(DEFAULT_CORS_ORIGINS)
    )
    cors_allow_origin_regex: str | None = Field(
        default=r"https://fish-cast(-[a-z0-9-]+)?\.vercel\.app",
        description="Vercel önizleme (preview) adresleri için regex.",
    )

    # --- Harici veri ve motor bayrakları ---
    stormglass_api_key: SecretStr | None = None
    allow_trace_full: bool = False
    offline_mode: bool = False

    # --- Operasyon ---
    internal_secret: SecretStr | None = Field(
        default=None,
        # Vercel Cron, CRON_SECRET'i `Authorization: Bearer` olarak gönderir.
        validation_alias=AliasChoices("INTERNAL_SECRET", "CRON_SECRET", "internal_secret"),
    )
    git_sha: str = Field(
        default="unknown",
        validation_alias=AliasChoices("GIT_SHA", "VERCEL_GIT_COMMIT_SHA", "git_sha"),
    )
    rate_limit_enabled: bool = True
    trust_proxy_headers: bool = False

    # --- Canlı akış (SSE) ---
    live_poll_seconds: float = Field(default=3.0, gt=0, description="Yeni rapor kontrol aralığı")
    live_max_seconds: float = Field(
        default=240.0, gt=0, description="Tek bağlantının ömrü; tarayıcı sonra otomatik yeniden bağlanır"
    )

    @field_validator("cors_allowed_origins", mode="before")
    @classmethod
    def _split_origins(cls, value: object) -> object:
        """`a.com, b.com` biçimindeki virgüllü listeyi ayrıştırır; boşları atar."""
        if isinstance(value, str):
            return [origin.strip() for origin in value.split(",") if origin.strip()]
        return value

    @field_validator("database_url", "database_url_unpooled")
    @classmethod
    def _normalize_database_url(cls, value: str | None) -> str | None:
        """Neon/Heroku tarzı `postgres://` adreslerini psycopg sürücüsüne çevirir."""
        if value is None:
            return None
        if value.startswith("postgres://"):
            value = "postgresql://" + value.removeprefix("postgres://")
        if value.startswith("postgresql://"):
            value = "postgresql+psycopg://" + value.removeprefix("postgresql://")
        return value

    @model_validator(mode="after")
    def _guard_production(self) -> Settings:
        """Production'da güvensiz varsayılanlarla açılmayı engeller."""
        insecure_secret = self.secret_key.get_secret_value() == _DEV_SECRET_KEY
        if self.environment == "production":
            if insecure_secret or len(self.secret_key.get_secret_value()) < 32:
                raise ValueError("Production için en az 32 karakterlik bir SECRET_KEY tanımlanmalı.")
            if self.offline_mode:
                raise ValueError("Production'da OFFLINE_MODE açık olamaz.")
        elif insecure_secret and self.environment == "development":
            logger.warning("SECRET_KEY tanımlı değil — yalnızca geliştirme için güvensiz anahtar kullanılıyor.")
        return self

    @property
    def is_sqlite(self) -> bool:
        """Veritabanı SQLite mı?"""
        return self.database_url.startswith("sqlite")


@lru_cache
def get_settings() -> Settings:
    """Süreç genelindeki varsayılan ayarları döner (ortamdan bir kez okunur)."""
    return Settings()
