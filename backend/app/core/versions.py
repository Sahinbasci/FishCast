"""Sürüm sabitleri — kodda TEK kaynak.

Önceden "1.4.2" ve kural seti sürümü dört ayrı dosyada elle yazılıydı;
artık her yer buradan okur.
"""

from typing import Final

APP_VERSION: Final = "2.2.1"
"""Servisin (FastAPI uygulamasının) sürümü."""

CONTRACT_VERSION: Final = "1.7.0"
"""Decision/score çıktılarındaki `meta.contractVersion` değeri (API_CONTRACTS.md)."""

ENGINE_VERSION: Final = "1.0.0"
"""Skor motoru sürümü."""

RULESET_VERSION: Final = "20260223.1"
"""rules.yaml kural seti sürümü."""

TIMEZONE: Final = "Europe/Istanbul"
