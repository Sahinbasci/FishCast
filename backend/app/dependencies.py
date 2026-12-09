"""FastAPI bağımlılıkları (Dependency Injection).

Router'lar `request.app.state` içine elle uzanmak yerine ihtiyaç duydukları
her şeyi tipli bağımlılıklar olarak alır:

    async def endpoint(catalog: CatalogDep, user: CurrentUserDep, session: SessionDep): ...

Faydaları: tip güvenliği, `/docs`'ta otomatik parametre/güvenlik dokümantasyonu
ve testlerde `app.dependency_overrides` ile kolayca değiştirilebilme.
"""

from __future__ import annotations

import secrets
from dataclasses import dataclass
from datetime import datetime
from typing import Annotated, Any

from fastapi import Depends, Header, HTTPException, Path, Request, status
from fastapi.security import OAuth2PasswordBearer
from sqlmodel import Session

from app.catalog import Catalog
from app.core.config import API_PREFIX, Settings
from app.core.security import decode_access_token
from app.db import get_session
from app.models.spot import SpotOut
from app.models.tables import User
from app.services.cache_store import DbSeaCache, DbWeatherCache
from app.services.reports import Identity
from app.services.solunar import compute_solunar
from app.services.weather import WeatherData, get_weather
from app.utils.clock import istanbul_now

# --- Temel kaynaklar -------------------------------------------------------


def get_settings(request: Request) -> Settings:
    """Bu uygulama örneğinin ayarları."""
    return request.app.state.settings


def get_catalog(request: Request) -> Catalog:
    """Açılışta yüklenen alan verisi."""
    return request.app.state.catalog


SettingsDep = Annotated[Settings, Depends(get_settings)]
CatalogDep = Annotated[Catalog, Depends(get_catalog)]
SessionDep = Annotated[Session, Depends(get_session)]


def valid_spot(
    spot_id: Annotated[str, Path(description="Mera kimliği", examples=["tarabya"], max_length=64)],
    catalog: CatalogDep,
) -> SpotOut:
    """Yol parametresindeki merayı doğrular; yoksa 404."""
    spot = catalog.get_spot(spot_id)
    if spot is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Mera bulunamadı: {spot_id}")
    return spot


ValidSpotDep = Annotated[SpotOut, Depends(valid_spot)]


# --- Kimlik doğrulama ------------------------------------------------------

oauth2_scheme = OAuth2PasswordBearer(
    tokenUrl=f"{API_PREFIX}/auth/token",
    auto_error=False,
    description="E-posta (username alanına) ve parola ile token alın.",
)

_CREDENTIALS_ERROR = HTTPException(
    status_code=status.HTTP_401_UNAUTHORIZED,
    detail="Oturum geçersiz ya da süresi dolmuş. Lütfen tekrar giriş yapın.",
    headers={"WWW-Authenticate": "Bearer"},
)


def get_optional_user(
    token: Annotated[str | None, Depends(oauth2_scheme)],
    settings: SettingsDep,
    session: SessionDep,
) -> User | None:
    """Token varsa doğrular ve kullanıcıyı döner; token yoksa None.

    Token gönderilmiş ama geçersizse sessizce misafire düşmez: 401 döner.
    """
    if token is None:
        return None
    payload = decode_access_token(token, settings)
    if payload is None or not payload.sub.isdigit():
        raise _CREDENTIALS_ERROR
    user = session.get(User, int(payload.sub))
    if user is None or not user.is_active:
        raise _CREDENTIALS_ERROR
    return user


OptionalUserDep = Annotated[User | None, Depends(get_optional_user)]


def get_current_user(user: OptionalUserDep) -> User:
    """Giriş zorunlu uçlar için."""
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Bu işlem için giriş yapmalısınız.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user


CurrentUserDep = Annotated[User, Depends(get_current_user)]


def get_identity(
    user: OptionalUserDep,
    x_guest_id: Annotated[
        str | None, Header(alias="X-Guest-Id", max_length=128, description="Misafir modu kimliği")
    ] = None,
    x_guest_name: Annotated[
        str | None, Header(alias="X-Guest-Name", max_length=256, description="URL-encoded görünen ad")
    ] = None,
) -> Identity | None:
    """Kayıtlı kullanıcı > misafir başlıkları > anonim (None)."""
    if user is not None:
        return Identity.from_user(user)
    return Identity.from_guest(x_guest_id, x_guest_name)


IdentityDep = Annotated[Identity | None, Depends(get_identity)]


def require_identity(identity: IdentityDep) -> Identity:
    """Rapor yazma/okuma için kullanıcı ya da misafir kimliği zorunlu."""
    if identity is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Bu işlem için giriş yapın ya da misafir modunu açın.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return identity


RequiredIdentityDep = Annotated[Identity, Depends(require_identity)]


def verify_internal_secret(
    settings: SettingsDep,
    x_internal_secret: Annotated[str | None, Header(alias="X-Internal-Secret")] = None,
    authorization: Annotated[str | None, Header(include_in_schema=False)] = None,
) -> None:
    """İç uçları korur: `X-Internal-Secret` ya da `Authorization: Bearer <secret>` (Vercel Cron).

    INTERNAL_SECRET tanımlı değilse yalnızca production dışında serbesttir.
    """
    expected = settings.internal_secret.get_secret_value() if settings.internal_secret else ""
    if not expected:
        if settings.environment == "production":
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="İç uç yapılandırılmamış.")
        return
    provided = x_internal_secret
    if provided is None and authorization and authorization.startswith("Bearer "):
        provided = authorization.removeprefix("Bearer ")
    if provided is None or not secrets.compare_digest(provided, expected):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Geçersiz ya da eksik iç erişim anahtarı (X-Internal-Secret).",
        )


# --- Hava + solunar koşulları ----------------------------------------------


@dataclass(frozen=True, slots=True)
class Conditions:
    """Bir istekte bir kez toplanan koşullar (FastAPI bağımlılığı istek içinde önbelleğe alır)."""

    weather: WeatherData
    solunar: dict[str, Any]
    now: datetime


async def get_conditions(request: Request, settings: SettingsDep) -> Conditions:
    """Hava (Open-Meteo + Stormglass) ve solunar verisini toplar."""
    stormglass_key = settings.stormglass_api_key.get_secret_value() if settings.stormglass_api_key else None
    weather = await get_weather(
        stormglass_api_key=stormglass_key,
        sea_cache=DbSeaCache(request.app.state.engine),
        offline_mode=settings.offline_mode,
        weather_cache=DbWeatherCache(request.app.state.engine),
    )
    return Conditions(weather=weather, solunar=compute_solunar(), now=istanbul_now())


ConditionsDep = Annotated[Conditions, Depends(get_conditions)]


def resolve_trace_level(requested: str, settings: Settings) -> str:
    """`traceLevel=full` yalnızca ALLOW_TRACE_FULL açıksa uygulanır; aksi halde minimal."""
    if requested == "full" and not settings.allow_trace_full:
        return "minimal"
    return requested
