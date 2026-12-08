"""Saf ASGI middleware: istek kimliği, süre ölçümü ve Cache-Control.

`BaseHTTPMiddleware` yerine saf ASGI kullanılır; böylece SSE gibi akış
yanıtları tamponlanmadan iletilir.
"""

from __future__ import annotations

import logging
import re
import time
import uuid

from starlette.datastructures import MutableHeaders
from starlette.types import ASGIApp, Message, Receive, Scope, Send

logger = logging.getLogger("fishcast.access")

CACHE_NO_STORE = "no-store"
CACHE_SHORT = "public, max-age=60, stale-while-revalidate=180"
CACHE_MEDIUM = "public, max-age=600, stale-while-revalidate=1800"
CACHE_LONG = "public, max-age=3600, stale-while-revalidate=86400"

# Tarayıcı tarafı sıkılaştırma: MIME koklama, iframe içine gömme ve referrer sızıntısı kapalı.
SECURITY_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "strict-origin-when-cross-origin",
}

_REQUEST_ID_PATTERN = re.compile(r"^[A-Za-z0-9._-]{8,64}$")


def cache_control_for(path: str, api_prefix: str) -> str:
    """Uç tipine göre muhafazakâr bir Cache-Control değeri seçer.

    - Referans veri (mera/tür/teknik): 1 saat
    - Karar, skorlar ve topluluk istatistikleri: 60 sn (hava verisi zaten 10 dk önbellekli)
    - Önümüzdeki günler görünümü: 10 dk (tahmin yavaş değişir)
    - Kişisel/iç uçlar ve sağlık kontrolü: hiç önbellekleme
    """
    if not path.startswith(api_prefix):
        return CACHE_NO_STORE
    sub = path.removeprefix(api_prefix)
    if sub.startswith("/decision/outlook"):
        return CACHE_MEDIUM
    if sub.startswith(("/decision/", "/scores/", "/stats/")) and not sub.startswith("/decision/history"):
        return CACHE_SHORT
    if sub.startswith(("/spots", "/species", "/techniques")):
        return CACHE_LONG
    return CACHE_NO_STORE


class RequestContextMiddleware:
    """Her yanıta `X-Request-ID`, `X-Process-Time-Ms`, `Cache-Control` ve güvenlik başlıklarını ekler."""

    def __init__(self, app: ASGIApp, api_prefix: str) -> None:
        self.app = app
        self.api_prefix = api_prefix

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        incoming = dict(scope.get("headers") or []).get(b"x-request-id", b"").decode("latin-1")
        request_id = incoming if _REQUEST_ID_PATTERN.match(incoming) else uuid.uuid4().hex
        scope.setdefault("state", {})["request_id"] = request_id
        started = time.perf_counter()
        method = scope["method"]
        path = scope["path"]

        async def send_wrapper(message: Message) -> None:
            if message["type"] == "http.response.start":
                headers = MutableHeaders(scope=message)
                elapsed_ms = (time.perf_counter() - started) * 1000
                headers["X-Request-ID"] = request_id
                for name, value in SECURITY_HEADERS.items():
                    if name not in headers:
                        headers[name] = value
                headers["X-Process-Time-Ms"] = f"{elapsed_ms:.1f}"
                if "cache-control" not in headers:
                    ok_get = method == "GET" and message["status"] < 400
                    headers["Cache-Control"] = (
                        cache_control_for(path, self.api_prefix) if ok_get else CACHE_NO_STORE
                    )
                logger.info(
                    "%s %s -> %s (%.1f ms) rid=%s", method, path, message["status"], elapsed_ms, request_id
                )
            await send(message)

        await self.app(scope, receive, send_wrapper)
