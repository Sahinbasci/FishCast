"""FishCast canonical enum definitions.

All enums sourced from ARCHITECTURE.md § Enum Tanımları.
These are the SINGLE SOURCE OF TRUTH for enum values across the backend.
"""

from enum import StrEnum


class SpeciesId(StrEnum):
    """Balık türü kimliği. Tier 1 (5) + Tier 2 (4)."""
    istavrit = "istavrit"
    cinekop = "cinekop"
    sarikanat = "sarikanat"
    palamut = "palamut"
    karagoz = "karagoz"
    lufer = "lufer"
    levrek = "levrek"
    kolyoz = "kolyoz"
    mirmir = "mirmir"


class TechniqueId(StrEnum):
    """Avlanma tekniği kimliği (7 teknik)."""
    capari = "capari"
    kursun_arkasi = "kursun_arkasi"
    spin = "spin"
    lrf = "lrf"
    surf = "surf"
    yemli_dip = "yemli_dip"
    shore_jig = "shore_jig"


class BaitId(StrEnum):
    """Yem türü kimliği."""
    istavrit_fileto = "istavrit_fileto"
    krace_fileto = "krace_fileto"
    hamsi_fileto = "hamsi_fileto"
    karides = "karides"
    midye = "midye"
    deniz_kurdu = "deniz_kurdu"
    boru_kurdu = "boru_kurdu"
    mamun = "mamun"


class Shore(StrEnum):
    """Kıyı yakası."""
    european = "european"
    anatolian = "anatolian"


class RegionId(StrEnum):
    """Bölge kimliği (3 bölge)."""
    anadolu = "anadolu"
    avrupa = "avrupa"
    city_belt = "city_belt"


class RegionGroup(StrEnum):
    """Bölge grubu."""
    bosporus_core = "bosporus_core"
    city_belt = "city_belt"
    marmara_kiyi = "marmara_kiyi"


class SpeciesMode(StrEnum):
    """Tür davranış modu."""
    chasing = "chasing"
    selective = "selective"
    holding = "holding"


class DataQuality(StrEnum):
    """Veri kalitesi durumu (enum string, object degil)."""
    live = "live"
    cached = "cached"
    fallback = "fallback"


class PressureTrend(StrEnum):
    """Basınç trendi."""
    falling = "falling"
    rising = "rising"
    stable = "stable"


class DataSourceStatus(StrEnum):
    """Veri kaynağı durumu."""
    ok = "ok"
    cached = "cached"
    fallback = "fallback"
    error = "error"


class SeasonStatus(StrEnum):
    """Sezon durumu.

    off = off-season (catchable via parça), closed = legacy (retained for backward compat).
    """
    peak = "peak"
    shoulder = "shoulder"
    active = "active"
    off = "off"
    closed = "closed"


class CrowdRisk(StrEnum):
    """Kalabalık riski."""
    low = "low"
    medium = "medium"
    high = "high"


class CoordAccuracy(StrEnum):
    """Koordinat doğruluğu."""
    approx = "approx"
    verified = "verified"


class WindCardinal(StrEnum):
    """Rüzgar yönü (8 ana yön)."""
    N = "N"
    NE = "NE"
    E = "E"
    SE = "SE"
    S = "S"
    SW = "SW"
    W = "W"
    NW = "NW"
