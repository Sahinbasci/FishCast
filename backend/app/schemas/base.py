"""Ortak şema tabanı: snake_case Python alanları ↔ camelCase JSON.

Pydantic'in hazır `to_camel` fonksiyonu sözleşmeyi bozar
(`score_0to100` → `score0To100`, `report_signals_24h` → `reportSignals24H`).
Bu yüzden API_CONTRACTS.md'ye birebir uyan kendi alias üreticimizi kullanıyoruz:

    score_0to100        → score0to100       (rakamla başlayan parça olduğu gibi)
    report_signals_24h  → reportSignals24h
    why_tr              → whyTR             (Türkçe metin alanlarında "TR" soneki)
"""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict


def to_api_alias(name: str) -> str:
    """snake_case alan adını sözleşmedeki camelCase karşılığına çevirir."""
    first, *rest = name.split("_")
    parts = [first]
    for part in rest:
        if part == "tr":
            parts.append("TR")
        elif part[:1].isdigit():
            parts.append(part)
        else:
            parts.append(part[:1].upper() + part[1:])
    return "".join(parts)


class ApiModel(BaseModel):
    """Tüm API şemalarının tabanı (camelCase JSON, snake_case Python)."""

    model_config = ConfigDict(
        alias_generator=to_api_alias,
        populate_by_name=True,
        from_attributes=True,
    )


class Message(ApiModel):
    """Basit bilgi mesajı."""

    message: str
