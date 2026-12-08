"""Saat yardımcıları — İstanbul yerel saati için TEK kaynak.

Önceden motor `datetime.now()` (sunucunun yerel saati, saat dilimi bilgisiz)
kullanıyordu. Sunucu UTC'deyken (Vercel, Cloud Run) saate bağlı kurallar
3 saat kayıyordu; İstanbul saatindeki bir makinede ise gün doğumu/batımı
hesabı kayıyordu. Artık her yer saat dilimi bilgili İstanbul saatini kullanır.
"""

from __future__ import annotations

from datetime import datetime
from zoneinfo import ZoneInfo

ISTANBUL_TZ = ZoneInfo("Europe/Istanbul")


def istanbul_now() -> datetime:
    """Saat dilimi bilgili İstanbul yerel saati."""
    return datetime.now(tz=ISTANBUL_TZ)


def istanbul_today_iso() -> str:
    """İstanbul'a göre bugünün tarihi (YYYY-MM-DD)."""
    return istanbul_now().date().isoformat()
