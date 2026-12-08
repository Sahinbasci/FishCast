"""FishCast API — İstanbul Kıyı Balıkçılığı Karar Destek Sistemi.

Uygulama fabrikası (`create_app`) deseni kullanılır: testler kendi ayarlarıyla
(ör. bellek içi veritabanı) bağımsız uygulama örnekleri oluşturabilir.

Çalıştırma:
    fastapi dev          # geliştirme (otomatik yeniden yükleme)
    fastapi run          # production
"""

from __future__ import annotations

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware

from app.catalog import load_catalog
from app.core.config import API_PREFIX, Settings, get_settings
from app.core.errors import register_exception_handlers
from app.core.middleware import RequestContextMiddleware
from app.core.ratelimit import RateLimitStore
from app.core.versions import APP_VERSION
from app.db import create_db_engine, run_migrations
from app.routers import (
    auth,
    decision,
    health,
    internal,
    reports,
    scores,
    solunar,
    species,
    spots,
    stats,
    techniques,
    users,
)
from app.services.outlook import OutlookService

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
logger = logging.getLogger("fishcast")

DESCRIPTION = """
**FishCast**, İstanbul kıyı balıkçıları için veri temelli bir av karar destek API'sidir.

Her gün canlı hava (Open-Meteo), deniz (Stormglass) ve solunar verisini 31 kurallık
bir kural motoru ile birleştirir; 16 mera × 6 tür için skor üretir ve
**"Bugün nereye, hangi türe, hangi teknikle, saat kaçta?"** sorusunu yanıtlar.

### Hızlı başlangıç
1. `GET /api/v1/decision/today` — günün kararı
2. `POST /api/v1/auth/register` — hesap oluşturun
3. Sağ üstteki **Authorize** ile giriş yapın (username = e-posta)
4. `POST /api/v1/reports` — av raporu gönderin, `GET /api/v1/reports/live` ile canlı akışı izleyin

Giriş yapmadan da `X-Guest-Id` başlığıyla **misafir modunda** rapor gönderilebilir.
"""

TAGS_METADATA = [
    {"name": "Decision", "description": "Ana ürün: günlük karar çıktısı ve arşivi."},
    {"name": "Scores", "description": "Mera ve tür bazında ayrıntılı skorlar."},
    {"name": "Reports", "description": "Topluluk av raporları — CRUD, gizlilik korumalı özetler ve SSE canlı akış."},
    {"name": "Stats", "description": "Anonim topluluk istatistikleri."},
    {"name": "Auth", "description": "Kayıt ve OAuth2 parola akışıyla JWT token alma."},
    {"name": "Users", "description": "Profil ve favori meralar (giriş gerekir)."},
    {"name": "Spots", "description": "16 İstanbul kıyı merası (referans veri)."},
    {"name": "Species", "description": "Balık türleri (referans veri)."},
    {"name": "Techniques", "description": "Avlanma teknikleri (referans veri)."},
    {"name": "Solunar", "description": "Ay/güneş tabanlı av periyotları."},
    {"name": "Health", "description": "Sağlık kontrolü."},
    {"name": "Internal", "description": "Cron ve deploy doğrulama uçları."},
]


def create_app(settings: Settings | None = None) -> FastAPI:
    """Yapılandırılmış bir FastAPI uygulaması üretir."""
    settings = settings or get_settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        logger.info("FishCast API başlatılıyor (ortam: %s)...", settings.environment)
        app.state.catalog = load_catalog()
        app.state.engine = create_db_engine(settings.database_url)
        if settings.database_url_unpooled:
            # Migration'lar doğrudan (havuzsuz) bağlantıyla çalışır (Neon önerisi).
            schema_engine = create_db_engine(settings.database_url_unpooled)
            run_migrations(schema_engine)
            schema_engine.dispose()
        else:
            run_migrations(app.state.engine)
        app.state.rate_limit_store = RateLimitStore()
        app.state.outlook = OutlookService()
        if settings.offline_mode:
            logger.warning("OFFLINE_MODE açık — harici veri kaynakları çağrılmayacak.")
        logger.info("FishCast API hazır.")
        yield
        app.state.engine.dispose()
        logger.info("FishCast API kapatıldı.")

    app = FastAPI(
        title=settings.app_name,
        summary="İstanbul kıyı balıkçılığı karar destek API'si",
        description=DESCRIPTION,
        version=APP_VERSION,
        openapi_tags=TAGS_METADATA,
        lifespan=lifespan,
        contact={"name": "FishCast", "url": "https://github.com/Sahinbasci/FishCast"},
        license_info={"name": "MIT"},
        swagger_ui_parameters={"persistAuthorization": True, "displayRequestDuration": True},
    )
    app.state.settings = settings

    # Middleware (son eklenen en dışta çalışır)
    app.add_middleware(GZipMiddleware, minimum_size=512)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_allowed_origins,
        allow_origin_regex=settings.cors_allow_origin_regex,
        allow_credentials=False,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type", "X-Guest-Id", "X-Guest-Name", "Last-Event-ID"],
        expose_headers=["X-Request-ID", "Retry-After"],
    )
    app.add_middleware(RequestContextMiddleware, api_prefix=API_PREFIX)

    register_exception_handlers(app)

    for module in (health, spots, species, techniques, solunar, scores, decision, reports, stats, auth, users, internal):
        app.include_router(module.router, prefix=API_PREFIX)

    @app.get("/", include_in_schema=False)
    async def root() -> dict[str, str]:
        """Kök adres: servis adı ve dokümantasyon bağlantıları."""
        return {
            "message": f"{settings.app_name} v{APP_VERSION}",
            "docs": "/docs",
            "redoc": "/redoc",
            "health": f"{API_PREFIX}/health",
        }

    return app


app = create_app()
