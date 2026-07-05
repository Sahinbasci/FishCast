"""Tests for region-level tactic planning coherence."""

from __future__ import annotations

from app.services.decision import _collect_region_techniques


def _technique(technique_id: str) -> dict[str, str | None]:
    return {
        "techniqueId": technique_id,
        "techniqueNameTR": technique_id.upper(),
        "setupHintTR": None,
    }


def _avoid(technique_id: str) -> dict[str, str]:
    return {
        "techniqueId": technique_id,
        "techniqueNameTR": technique_id.upper(),
        "reasonTR": "avoid",
    }


class TestRegionTechniqueStrategy:
    def test_top_target_plan_wins_without_overlap(self):
        sorted_species = [
            (
                "karagoz",
                {
                    "recommendedTechniques": [_technique("lrf"), _technique("capari")],
                    "avoidTechniques": [_avoid("spin")],
                },
            ),
            (
                "istavrit",
                {
                    "recommendedTechniques": [_technique("capari")],
                    "avoidTechniques": [_avoid("capari"), _avoid("shore_jig")],
                },
            ),
        ]

        recommended, avoided = _collect_region_techniques(sorted_species, ["yemli_dip"])

        assert [t["techniqueId"] for t in recommended] == ["lrf", "capari"]
        assert [t["techniqueId"] for t in avoided] == ["spin", "shore_jig"]
        assert not {t["techniqueId"] for t in recommended}.intersection(
            {t["techniqueId"] for t in avoided}
        )

    def test_fallback_bias_is_used_when_rules_offer_no_recommendation(self):
        sorted_species = [
            (
                "mirmir",
                {
                    "recommendedTechniques": [],
                    "avoidTechniques": [_avoid("lrf")],
                },
            ),
        ]

        recommended, avoided = _collect_region_techniques(
            sorted_species,
            ["yemli_dip", "lrf", "capari"],
        )

        assert [t["techniqueId"] for t in recommended] == ["yemli_dip", "capari"]
        assert [t["techniqueId"] for t in avoided] == ["lrf"]
