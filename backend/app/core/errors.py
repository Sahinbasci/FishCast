"""Tutarlı hata yanıtları.

Tüm hatalar `{"detail": "<Türkçe mesaj>"}` biçimindedir (frontend bu alanı
okur). Doğrulama hatalarında ek olarak alan bazlı `errors` listesi döner.
"""

from __future__ import annotations

import logging
from typing import Any

from fastapi import FastAPI, Request, status
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)


class ErrorResponse(BaseModel):
    """Standart hata gövdesi."""

    detail: str = Field(description="İnsan tarafından okunabilir (Türkçe) hata mesajı.")

    model_config = {"json_schema_extra": {"examples": [{"detail": "Mera bulunamadı: tarabya2"}]}}


class ValidationErrorResponse(ErrorResponse):
    """422 doğrulama hatası gövdesi."""

    errors: list[dict[str, Any]] = Field(description="Alan bazlı doğrulama hataları (Pydantic formatı).")


def _location(loc: tuple[Any, ...] | list[Any]) -> str:
    parts = [str(p) for p in loc if p not in ("body", "query", "path", "header")]
    return ".".join(parts) or "istek"


async def validation_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """422 yanıtını Türkçe bir özetle zenginleştirir."""
    assert isinstance(exc, RequestValidationError)
    errors = exc.errors()
    first = errors[0] if errors else {}
    summary = f"{_location(first.get('loc', ()))}: {first.get('msg', 'geçersiz değer')}" if first else ""
    extra = f" (+{len(errors) - 1} hata daha)" if len(errors) > 1 else ""
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
        content={
            "detail": f"İstek doğrulanamadı — {summary}{extra}",
            "errors": jsonable_encoder(errors, exclude={"ctx", "url"}),
        },
    )


async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """Beklenmeyen hataları loglar; istemciye iç ayrıntı sızdırmaz."""
    request_id = getattr(request.state, "request_id", "-")
    logger.exception("Beklenmeyen hata (rid=%s): %s", request_id, exc)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": f"Beklenmeyen bir sunucu hatası oluştu. (istek kimliği: {request_id})"},
    )


def register_exception_handlers(app: FastAPI) -> None:
    """Hata yakalayıcılarını uygulamaya bağlar."""
    app.add_exception_handler(RequestValidationError, validation_exception_handler)
    app.add_exception_handler(Exception, unhandled_exception_handler)


# OpenAPI'de uçlara eklenecek ortak hata yanıtları
RESPONSES_404: dict[int | str, dict[str, Any]] = {404: {"model": ErrorResponse, "description": "Kayıt bulunamadı"}}
RESPONSES_401: dict[int | str, dict[str, Any]] = {401: {"model": ErrorResponse, "description": "Kimlik doğrulanamadı"}}
RESPONSES_429: dict[int | str, dict[str, Any]] = {
    429: {"model": ErrorResponse, "description": "Hız sınırı aşıldı (`Retry-After` başlığına bakın)"}
}
