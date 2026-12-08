"""Basit, bağımlılık (Depends) olarak kullanılan hız sınırlayıcı.

Kayan pencere (sliding window) algoritması: her anahtar için son N saniyedeki
istek zamanları tutulur. Giriş denemeleri ve rapor gönderimi gibi kötüye
kullanılabilecek uçlarda kullanılır.

Not: Durum süreç belleğindedir. Tek sunucu/instance için yeterlidir; yatay
ölçeklenen kurulumda Redis gibi paylaşılan bir depoya taşınmalıdır.
"""

from __future__ import annotations

import math
import threading
import time
from collections import defaultdict, deque

from fastapi import HTTPException, Request, status


class RateLimitStore:
    """Anahtar başına istek zaman damgalarını tutan, thread-safe depo."""

    def __init__(self) -> None:
        self._hits: defaultdict[str, deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()

    def hit(self, key: str, limit: int, window_seconds: float) -> int:
        """Bir isteği kaydeder.

        Returns:
            0 ise istek kabul edildi; aksi halde tekrar denemeden önce
            beklenmesi gereken saniye.
        """
        now = time.monotonic()
        with self._lock:
            bucket = self._hits[key]
            while bucket and now - bucket[0] >= window_seconds:
                bucket.popleft()
            if len(bucket) >= limit:
                return max(1, math.ceil(window_seconds - (now - bucket[0])))
            bucket.append(now)
            return 0

    def reset(self) -> None:
        """Tüm sayaçları sıfırlar (testler için)."""
        with self._lock:
            self._hits.clear()


def client_ip(request: Request, trust_proxy_headers: bool) -> str:
    """İstemci IP'sini bulur; proxy arkasındaysa (Vercel) başlıklara güvenir."""
    if trust_proxy_headers:
        real_ip = request.headers.get("x-real-ip")
        if real_ip:
            return real_ip.strip()
        forwarded = request.headers.get("x-forwarded-for")
        if forwarded:
            return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


class RateLimiter:
    """`Depends(RateLimiter(...))` ile kullanılan hız sınırı bağımlılığı.

    Örnek:
        @router.post("/auth/token", dependencies=[Depends(RateLimiter(times=5, seconds=60, scope="login"))])
    """

    def __init__(self, *, times: int, seconds: int, scope: str) -> None:
        self.times = times
        self.seconds = seconds
        self.scope = scope

    async def __call__(self, request: Request) -> None:
        settings = request.app.state.settings
        if not settings.rate_limit_enabled:
            return
        store: RateLimitStore = request.app.state.rate_limit_store
        key = f"{self.scope}:{client_ip(request, settings.trust_proxy_headers)}"
        retry_after = store.hit(key, self.times, self.seconds)
        if retry_after:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail=f"Çok fazla istek gönderildi. Lütfen {retry_after} saniye sonra tekrar deneyin.",
                headers={"Retry-After": str(retry_after)},
            )
