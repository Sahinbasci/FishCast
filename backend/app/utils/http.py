"""Dış API çağrıları için dayanıklı JSON GET.

Ücretsiz hava sağlayıcıları ara sıra anlık 503 / 429 döner ya da bağlantıyı
keser; tek bir başarısız istek yüzünden kullanıcıya "veri alınamadı"
gösterilmemelidir. Bu yardımcı geçici hatalarda kısa beklemelerle yeniden dener;
kalıcı hatalarda (4xx) hemen vazgeçer.
"""

from __future__ import annotations

import asyncio
import logging
from collections.abc import Mapping
from typing import Any

import httpx

logger = logging.getLogger(__name__)

# Yeniden denemeye değer yanıtlar: hız sınırı ve sunucu tarafı geçici hatalar
RETRYABLE_STATUS: frozenset[int] = frozenset({429, 500, 502, 503, 504})
# Denemeler arası bekleme (sn); uzunluğu + 1 = toplam deneme sayısı. Testler 0'a çeker.
RETRY_DELAYS_SECONDS: tuple[float, ...] = (0.4, 1.2)
DEFAULT_TIMEOUT = httpx.Timeout(8.0, connect=4.0)


async def get_json_with_retry(
    url: str,
    params: Mapping[str, Any],
    *,
    http_timeout: httpx.Timeout | float = DEFAULT_TIMEOUT,
) -> Any:
    """`url`'e GET atar ve JSON gövdeyi döner; geçici hatalarda yeniden dener.

    Yeniden denenir: bağlantı / zaman aşımı hataları ve `RETRYABLE_STATUS`.
    Hemen vazgeçilir: diğer 4xx yanıtlar (istek hatalıdır, tekrar etmek düzeltmez).
    Son deneme de başarısızsa son hata (`httpx.HTTPError`) yükseltilir.
    """
    attempts = len(RETRY_DELAYS_SECONDS) + 1
    async with httpx.AsyncClient(timeout=http_timeout) as client:
        for attempt in range(attempts):
            is_last = attempt == attempts - 1
            try:
                response = await client.get(url, params=dict(params))
            except httpx.TransportError as exc:
                if is_last:
                    raise
                reason = f"{type(exc).__name__}"
            else:
                if response.status_code not in RETRYABLE_STATUS or is_last:
                    response.raise_for_status()
                    return response.json()
                reason = f"HTTP {response.status_code}"

            delay = RETRY_DELAYS_SECONDS[attempt]
            logger.warning(
                "Geçici hata (%s) — %s yeniden denenecek (%d/%d, %.1f sn sonra)",
                reason, url, attempt + 2, attempts, delay,
            )
            await asyncio.sleep(delay)
    raise RuntimeError("unreachable")  # pragma: no cover — döngü her yolda döner ya da yükseltir
