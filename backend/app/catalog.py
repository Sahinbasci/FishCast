"""Statik alan verisi kataloğu (meralar, türler, teknikler, kurallar, ayarlar).

Uygulama açılışında `app/data/` altındaki JSON/YAML dosyaları bir kez okunur,
Pydantic + JSON Schema ile doğrulanır ve değişmez bir `Catalog` nesnesinde
tutulur. Hatalı veri → uygulama açılmaz (INSTRUCTIONS.md § Invariant 10).
"""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

from app.models.enums import SpeciesId
from app.models.species_model import SpeciesOut
from app.models.spot import SpotOut
from app.models.technique import TechniqueOut
from app.services.rules import load_and_validate_rules

logger = logging.getLogger(__name__)

DATA_DIR = Path(__file__).parent / "data"


@dataclass(frozen=True)
class Catalog:
    """Açılışta yüklenen, istekler boyunca değişmeyen alan verisi."""

    spots: list[SpotOut]
    species: list[SpeciesOut]
    techniques: list[TechniqueOut]
    rules: list[dict[str, Any]]
    scoring_config: dict[str, Any]
    seasonality_config: dict[str, Any]
    _spot_index: dict[str, SpotOut] = field(init=False, repr=False)

    def __post_init__(self) -> None:
        object.__setattr__(self, "_spot_index", {spot.id: spot for spot in self.spots})

    def get_spot(self, spot_id: str) -> SpotOut | None:
        """Kimliğe göre mera (O(1))."""
        return self._spot_index.get(spot_id)

    @property
    def spot_names(self) -> dict[str, str]:
        """Mera kimliği → Türkçe ad."""
        return {spot.id: spot.name for spot in self.spots}

    @property
    def active_rules(self) -> list[dict[str, Any]]:
        return [rule for rule in self.rules if rule.get("enabled", True)]

    @property
    def disabled_rules(self) -> list[dict[str, Any]]:
        return [rule for rule in self.rules if not rule.get("enabled", True)]


def _load_json(path: Path) -> Any:
    with path.open(encoding="utf-8") as f:
        return json.load(f)


def _load_yaml(path: Path) -> Any:
    with path.open(encoding="utf-8") as f:
        return yaml.safe_load(f)


def load_catalog(data_dir: Path = DATA_DIR) -> Catalog:
    """Tüm veri dosyalarını yükler ve doğrular.

    Raises:
        pydantic.ValidationError / jsonschema.ValidationError / SystemExit:
            Veri dosyaları geçersizse (bilinçli olarak açılışı durdurur).
    """
    spots = [SpotOut.model_validate(s) for s in _load_json(data_dir / "spots.json")]
    species = [SpeciesOut.model_validate(s) for s in _load_json(data_dir / "species.json")]
    techniques = [TechniqueOut.model_validate(t) for t in _load_json(data_dir / "techniques.json")]
    rules = load_and_validate_rules()
    scoring_config = _load_yaml(data_dir / "scoring_config.yaml")
    seasonality_config = _load_yaml(data_dir / "seasonality.yaml")

    valid_species = {e.value for e in SpeciesId}
    unknown = set(seasonality_config.get("species", {})) - valid_species
    if unknown:
        raise SystemExit(f"FATAL: seasonality.yaml bilinmeyen tür içeriyor: {sorted(unknown)}")

    duplicate_ids = len(spots) - len({s.id for s in spots})
    if duplicate_ids:
        raise SystemExit("FATAL: spots.json içinde tekrar eden mera kimliği var")

    logger.info(
        "Katalog yüklendi: %d mera, %d tür, %d teknik, %d kural",
        len(spots), len(species), len(techniques), len(rules),
    )
    return Catalog(
        spots=spots,
        species=species,
        techniques=techniques,
        rules=rules,
        scoring_config=scoring_config,
        seasonality_config=seasonality_config,
    )
