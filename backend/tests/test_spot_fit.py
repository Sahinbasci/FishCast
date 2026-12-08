"""Mera uyumu (spot fit): skoru meraya özgü kılan bileşen.

Hava bütün şehir için aynıdır; bu testler sakin havada bile meraların ayrıştığını,
puanın sınırlı ve açıklanabilir olduğunu ve şehir ortalamasını kaydırmadığını denetler.
"""

from __future__ import annotations

from datetime import datetime
from types import SimpleNamespace
from zoneinfo import ZoneInfo

import pytest

from app.catalog import load_catalog
from app.models.enums import DataQuality, PressureTrend
from app.services.decision import _overall_score, _spot_fit_line, compute_spot_scores, generate_decision
from app.services.rules import TIER1_SPECIES
from app.services.scoring import calculate_species_score
from app.services.solunar import compute_solunar
from app.services.spot_fit import (
    NO_FIT,
    compute_baselines,
    compute_spot_fit,
    static_fit_parts,
    wind_exposure_points,
)

IST = ZoneInfo("Europe/Istanbul")
CALM_EVENING = datetime(2026, 12, 8, 20, 30, tzinfo=IST)


@pytest.fixture(scope="module")
def catalog():
    return load_catalog()


@pytest.fixture(scope="module")
def fit_config(catalog):
    return catalog.scoring_config["spotFit"]


def make_weather(wind_kmh: float = 8.0, wind_dir_deg: int = 225, **overrides) -> SimpleNamespace:
    """Sakin bir aralık akşamı; rüzgâr 10 km/sa altında olduğundan rüzgâr etkisi yoktur."""
    base = {
        "wind_speed_kmh": wind_kmh,
        "wind_dir_deg": wind_dir_deg,
        "wind_direction_cardinal": "SW",
        "wind_direction_tr": "lodos",
        "pressure_hpa": 1018.0,
        "pressure_change_3h_hpa": -0.4,
        "pressure_trend": PressureTrend.stable,
        "air_temp_c": 6.0,
        "cloud_cover_pct": 40.0,
        "sea_temp_c": 12.0,
        "wave_height_m": 0.2,
        "data_quality": DataQuality.live,
        "data_issues": [],
    }
    return SimpleNamespace(**{**base, **overrides})


def spot_by_id(catalog, spot_id: str):
    return next(spot for spot in catalog.spots if spot.id == spot_id)


def fit_of(catalog, species_id: str, spot_id: str, weather=None):
    return compute_spot_fit(species_id, spot_by_id(catalog, spot_id), weather or make_weather(), catalog.scoring_config)


class TestConfig:
    def test_every_scored_species_has_habitat_and_baseline(self, fit_config):
        for species_id in TIER1_SPECIES:
            assert species_id in fit_config["habitat"], species_id
            assert species_id in fit_config["baseline"], species_id

    def test_baselines_match_the_catalog(self, catalog, fit_config):
        """Katalog ya da tercihler değişirse `baseline` yeniden hesaplanmalı."""
        assert fit_config["baseline"] == compute_baselines(catalog.spots, catalog.scoring_config)

    def test_habitat_keys_exist_in_the_catalog(self, catalog, fit_config):
        """Yazım hatası olan bir tercih sessizce etkisiz kalmasın."""
        depths = {spot.depth for spot in catalog.spots}
        currents = {spot.current_exposure for spot in catalog.spots}
        features = {feature for spot in catalog.spots for feature in spot.features}
        for species_id, habitat in fit_config["habitat"].items():
            assert set(habitat.get("depth", {})) <= depths, species_id
            assert set(habitat.get("current", {})) <= currents, species_id
            assert set(habitat.get("features", {})) <= features, species_id

    def test_bounds_are_symmetric_and_modest(self, fit_config):
        assert 0 < fit_config["maxBonus"] <= 10
        assert -10 <= fit_config["maxPenalty"] < 0


class TestHabitatFit:
    def test_pelagic_species_prefers_deep_current_corridor(self, catalog):
        strong = fit_of(catalog, "cinekop", "arnavutkoy")
        weak = fit_of(catalog, "cinekop", "boyacikoy")
        assert strong.points > 0 > weak.points
        assert "Güçlü akıntı" in strong.reasons_tr
        assert "Sığ su" in weak.reasons_tr

    def test_sand_species_prefers_shallow_calm_cove(self, catalog):
        strong = fit_of(catalog, "mirmir", "boyacikoy")
        weak = fit_of(catalog, "mirmir", "rumeli_hisari")
        assert strong.points > 0 > weak.points
        assert "Kumlu zemin" in strong.reasons_tr

    def test_rock_species_prefers_rocky_spots(self, catalog):
        assert fit_of(catalog, "karagoz", "beykoz").points > fit_of(catalog, "karagoz", "tarabya").points

    def test_schooling_species_prefers_lit_sheltered_quays(self, catalog):
        assert fit_of(catalog, "istavrit", "karakoy").points > fit_of(catalog, "istavrit", "kandilli").points

    def test_primary_species_rank_counts(self, catalog, fit_config):
        spot = spot_by_id(catalog, "rumeli_hisari")  # ana türler: palamut, çinekop, lüfer, istavrit
        parts = {label: points for points, label in static_fit_parts("palamut", spot, fit_config)}
        assert parts["Bu meranın ana türlerinden"] == fit_config["primarySpeciesPoints"][0]
        other = {label: points for points, label in static_fit_parts("mirmir", spot, fit_config)}
        assert "Bu meranın ana türlerinden" not in other

    def test_points_stay_within_bounds_everywhere(self, catalog, fit_config):
        for wind, direction in ((0, 0), (12, 225), (30, 45), (30, 200)):
            weather = make_weather(wind, direction)
            for spot in catalog.spots:
                for species_id in fit_config["habitat"]:
                    points = compute_spot_fit(species_id, spot, weather, catalog.scoring_config).points
                    assert fit_config["maxPenalty"] <= points <= fit_config["maxBonus"]

    def test_fit_is_relative_city_average_barely_moves(self, catalog):
        """Ortalama çıkarıldığı için bir türün 16 meradaki uyum ortalaması sıfıra yakındır."""
        for species_id in TIER1_SPECIES:
            points = [fit_of(catalog, species_id, spot.id).points for spot in catalog.spots]
            assert abs(sum(points) / len(points)) <= 0.75, (species_id, points)

    def test_reasons_explain_the_direction_of_the_score(self, catalog, fit_config):
        for spot in catalog.spots:
            for species_id in TIER1_SPECIES:
                fit = compute_spot_fit(species_id, spot, make_weather(), catalog.scoring_config)
                if fit.points == 0:
                    assert fit.reasons_tr == []
                    continue
                assert 1 <= len(fit.reasons_tr) <= 4
                signs = {label: points for points, label in static_fit_parts(species_id, spot, fit_config)}
                for reason in fit.reasons_tr:
                    if reason in signs:  # genel açıklama cümleleri parçalarda yoktur
                        assert (signs[reason] > 0) == (fit.points > 0), (spot.id, species_id, reason)

    def test_deterministic(self, catalog):
        assert fit_of(catalog, "cinekop", "bebek") == fit_of(catalog, "cinekop", "bebek")

    def test_without_config_there_is_no_effect(self, catalog):
        spot = spot_by_id(catalog, "bebek")
        assert compute_spot_fit("cinekop", spot, make_weather(), None) is NO_FIT
        assert compute_spot_fit("cinekop", spot, make_weather(), {}) is NO_FIT

    def test_unknown_species_only_gets_the_wind_part(self, catalog):
        assert fit_of(catalog, "kefal", "bebek").points == 0


class TestWindExposure:
    """Aşiyan: kıyıya vuran yönler 180-225°, korunak 0.3. Galata: yön yok, korunak 0.9."""

    def test_calm_wind_has_no_effect(self, catalog, fit_config):
        spot = spot_by_id(catalog, "asiyan")
        assert wind_exposure_points(spot, make_weather(9.9, 200), fit_config["windExposure"]) == (0, None)

    def test_onshore_wind_penalises_an_open_spot(self, catalog, fit_config):
        spot = spot_by_id(catalog, "asiyan")
        points, reason = wind_exposure_points(spot, make_weather(25, 200), fit_config["windExposure"])
        assert points == round(fit_config["windExposure"]["onshorePenalty"] * 0.7)
        assert points < 0 and "kıyıya vuruyor" in reason

    def test_penalty_grows_with_wind_speed(self, catalog, fit_config):
        spot = spot_by_id(catalog, "asiyan")
        light, _ = wind_exposure_points(spot, make_weather(14, 200), fit_config["windExposure"])
        strong, _ = wind_exposure_points(spot, make_weather(30, 200), fit_config["windExposure"])
        assert strong < light <= 0

    def test_shelter_softens_the_penalty(self, catalog, fit_config):
        """Aynı lodosta korunaklı Üsküdar (0.5), açık Aşiyan'dan (0.3) daha az etkilenir."""
        weather = make_weather(25, 200)
        open_spot, _ = wind_exposure_points(spot_by_id(catalog, "asiyan"), weather, fit_config["windExposure"])
        sheltered, _ = wind_exposure_points(spot_by_id(catalog, "uskudar"), weather, fit_config["windExposure"])
        assert open_spot < sheltered <= 0

    def test_offshore_wind_gives_a_small_bonus(self, catalog, fit_config):
        spot = spot_by_id(catalog, "asiyan")  # kıyıdan esen yönler: 0-45°
        points, reason = wind_exposure_points(spot, make_weather(25, 20), fit_config["windExposure"])
        assert points == fit_config["windExposure"]["offshoreBonus"]
        assert "arkadan" in reason

    def test_spot_without_exposed_directions_is_unaffected(self, catalog, fit_config):
        spot = spot_by_id(catalog, "galata")
        assert wind_exposure_points(spot, make_weather(30, 200), fit_config["windExposure"]) == (0, None)

    def test_direction_wraps_around_north(self, catalog, fit_config):
        """350° ile 0° arası 10°'dir; 0-45° yönlü mera için rüzgâr hâlâ aynı taraftandır."""
        spot = spot_by_id(catalog, "tarabya")  # kıyıya vuran yönler: 0-45°
        points, _ = wind_exposure_points(spot, make_weather(25, 350), fit_config["windExposure"])
        assert points < 0

    def test_same_wind_separates_opposite_shores(self, catalog):
        """Güçlü poyraz: kuzeye bakan Kandilli cezalanır, güneye bakan Aşiyan avantajlıdır."""
        poyraz = make_weather(24, 30)
        calm = make_weather()
        assert fit_of(catalog, "cinekop", "kandilli", poyraz).points < fit_of(catalog, "cinekop", "kandilli", calm).points
        assert fit_of(catalog, "cinekop", "asiyan", poyraz).points >= fit_of(catalog, "cinekop", "asiyan", calm).points


class TestScoreIntegration:
    def _score(self, scoring_config, seasonality_config, weather, **kwargs):
        return calculate_species_score(
            species_id="cinekop",
            weather=weather,
            solunar_data={"majorPeriods": [], "minorPeriods": [], "moonIllumination": 50, "solunarRating": 0.5},
            shore="european",
            rule_bonus=0,
            month=12,
            hour=20,
            minute=30,
            data_quality=DataQuality.live,
            has_reports_24h=False,
            scoring_config=scoring_config,
            seasonality_config=seasonality_config,
            **kwargs,
        )

    def test_fit_is_added_to_the_score_and_reported(self, scoring_config, seasonality_config):
        weather = make_weather()
        base = self._score(scoring_config, seasonality_config, weather)
        boosted = self._score(scoring_config, seasonality_config, weather, spot_fit=5)
        lowered = self._score(scoring_config, seasonality_config, weather, spot_fit=-4)
        assert base["breakdown"]["spotFit"] == 0
        assert boosted["score"] == base["score"] + 5 and boosted["breakdown"]["spotFit"] == 5
        assert lowered["score"] == base["score"] - 4 and lowered["breakdown"]["spotFit"] == -4

    def test_score_is_still_clamped_to_0_100(self, scoring_config, seasonality_config):
        weather = make_weather()
        assert self._score(scoring_config, seasonality_config, weather, spot_fit=500)["score"] == 100
        assert self._score(scoring_config, seasonality_config, weather, spot_fit=-500)["score"] == 0

    def test_spot_scores_carry_points_and_reasons(self, catalog):
        result = compute_spot_scores(
            spot_by_id(catalog, "arnavutkoy"),
            make_weather(),
            compute_solunar(CALM_EVENING),
            catalog.rules,
            CALM_EVENING,
            None,
            scoring_config=catalog.scoring_config,
            seasonality_config=catalog.seasonality_config,
        )
        cinekop = result["speciesScores"]["cinekop"]
        assert cinekop["breakdown"]["spotFit"] > 0
        assert cinekop["spotFitReasonsTR"]

    def test_calm_weather_no_longer_flattens_the_spots(self, catalog):
        """Asıl hedef: kural tetiklenmeyen sakin havada 16 mera aynı skoru almamalı."""
        solunar = compute_solunar(CALM_EVENING)
        overall: dict[str, int] = {}
        leaders: set[str] = set()
        for spot in catalog.spots:
            result = compute_spot_scores(
                spot, make_weather(), solunar, catalog.rules, CALM_EVENING, None,
                scoring_config=catalog.scoring_config, seasonality_config=catalog.seasonality_config,
            )
            overall[spot.id] = result["overallScore"]
            leaders.add(max(result["speciesScores"].items(), key=lambda item: (item[1]["score"], item[0]))[0])
        assert len(set(overall.values())) >= 4, overall
        assert max(overall.values()) - min(overall.values()) >= 4, overall
        assert len(leaders) >= 2, leaders
        # Akıntı hattındaki derin mera, sakin sığ koydan önde olmalı (pelajikler sezonda)
        assert overall["arnavutkoy"] > overall["galata"]

    def test_no_go_still_zeroes_everything(self, catalog):
        storm = make_weather(40, 45, wind_direction_cardinal="NE", wind_direction_tr="poyraz")
        result = compute_spot_scores(
            spot_by_id(catalog, "arnavutkoy"), storm, compute_solunar(CALM_EVENING), catalog.rules, CALM_EVENING, None,
            scoring_config=catalog.scoring_config, seasonality_config=catalog.seasonality_config,
        )
        assert result["noGo"]["isNoGo"] is True
        assert result["overallScore"] == 0


class TestOverallScore:
    SCORES = {
        "a": {"score": 90, "seasonStatus": "peak"},
        "b": {"score": 80, "seasonStatus": "active"},
        "c": {"score": 70, "seasonStatus": "active"},
        "d": {"score": 40, "seasonStatus": "shoulder"},
        "e": {"score": 99, "seasonStatus": "off"},
    }

    def test_average_of_the_best_three_in_season_species(self):
        assert _overall_score(self.SCORES, {"overallScore": {"topSpeciesCount": 3}}) == 80

    def test_off_season_species_never_count(self):
        assert _overall_score(self.SCORES, {"overallScore": {"topSpeciesCount": 1}}) == 90

    def test_without_config_all_in_season_species_count(self):
        assert _overall_score(self.SCORES, None) == 70
        assert _overall_score(self.SCORES, {"overallScore": {"topSpeciesCount": 0}}) == 70

    def test_fewer_species_than_requested(self):
        only_two = {key: self.SCORES[key] for key in ("a", "b")}
        assert _overall_score(only_two, {"overallScore": {"topSpeciesCount": 3}}) == 85

    def test_nothing_in_season(self):
        assert _overall_score({"e": self.SCORES["e"]}, {"overallScore": {"topSpeciesCount": 3}}) == 0

    def test_configured_value(self, catalog):
        assert catalog.scoring_config["overallScore"]["topSpeciesCount"] == 3


class TestDecisionAndApi:
    def test_fit_line_names_species_and_concrete_reasons(self):
        species = [("cinekop", {"breakdown": {"spotFit": 4},
                                "spotFitReasonsTR": ["Bu meranın ana türlerinden", "Güçlü akıntı", "Derin su"]})]
        assert _spot_fit_line(species) == "Çinekop için uygun mera: güçlü akıntı, derin su"

    def test_fit_line_uses_the_first_target_that_fits(self):
        species = [
            ("karagoz", {"breakdown": {"spotFit": -1}, "spotFitReasonsTR": ["Türün aradığı özellikler bu merada az"]}),
            ("sarikanat", {"breakdown": {"spotFit": 5}, "spotFitReasonsTR": ["Güçlü akıntı", "Pelajik geçiş hattı"]}),
        ]
        assert _spot_fit_line(species) == "Sarıkanat için uygun mera: güçlü akıntı, pelajik geçiş hattı"

    def test_fit_line_is_silent_when_the_spot_is_not_above_average(self):
        assert _spot_fit_line([]) is None
        assert _spot_fit_line([("cinekop", {"breakdown": {"spotFit": 0}, "spotFitReasonsTR": []})]) is None
        assert _spot_fit_line([("cinekop", {"breakdown": {"spotFit": -3}, "spotFitReasonsTR": ["Sığ su"]})]) is None

    def test_decision_explains_why_the_spot_fits(self, catalog):
        decision = generate_decision(
            catalog.spots, make_weather(), compute_solunar(CALM_EVENING), catalog.rules, CALM_EVENING,
            scoring_config=catalog.scoring_config, seasonality_config=catalog.seasonality_config, telemetry=False,
        )
        assert len(decision["regions"]) == 3
        assert any("için uygun mera:" in line for region in decision["regions"]
                   for line in region["recommendedSpot"]["whyTR"])

    def test_scores_and_decision_agree_on_a_species_score(self, client):
        """Aynı mera ve türün skoru /decision/today ile /scores/spot/{id} arasında tutarlı olmalı."""
        decision = client.get("/api/v1/decision/today").json()
        recommended = decision["regions"][0]["recommendedSpot"]
        detail = client.get(f"/api/v1/scores/spot/{recommended['spotId']}").json()
        by_species = {s["speciesId"]: s["score0to100"] for s in detail["speciesScores"]}
        for target in recommended["targets"]:
            assert by_species[target["speciesId"]] == target["score0to100"], target["speciesId"]

    def test_scores_today_spots_differ(self, client):
        data = client.get("/api/v1/scores/today").json()
        assert len({spot["overallScore"] for spot in data}) > 1
        assert len({tuple(s["speciesId"] for s in spot["topSpecies"]) for spot in data}) > 1

    def test_spot_detail_exposes_fit(self, client):
        data = client.get("/api/v1/scores/spot/arnavutkoy").json()
        for species in data["speciesScores"]:
            assert isinstance(species["breakdown"]["spotFit"], int)
            assert isinstance(species["spotFitReasonsTR"], list)
            assert bool(species["spotFitReasonsTR"]) == (species["breakdown"]["spotFit"] != 0)

    def test_recommended_spot_is_the_regions_best(self, client):
        scores = {spot["spotId"]: spot for spot in client.get("/api/v1/scores/today").json()}
        decision = client.get("/api/v1/decision/today").json()
        for region in decision["regions"]:
            best = max(s["overallScore"] for s in scores.values() if s["regionId"] == region["regionId"])
            assert scores[region["recommendedSpot"]["spotId"]]["overallScore"] == best
