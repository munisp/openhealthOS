"""test_dosegate.py — the dose-calculation verification rail's
contract tests (ADR-0117)."""

import pytest

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..",
                                "dosegate"))

import dosegate  # noqa: E402


class TestFormulary:
    def test_version(self):
        assert dosegate.__version__ == "1.0.0"
        assert dosegate.VERSION == "dosegate@1.0.0"

    def test_formulary_closed_three_drugs(self):
        assert sorted(dosegate.FORMULARY) == ["amoxicillin",
                                              "ceftriaxone",
                                              "paracetamol"]

    def test_every_entry_ratified_four_eyes(self):
        for name, entry in dosegate.FORMULARY.items():
            assert len(entry["ratified_by"]) >= 2, name

    def test_unknown_drug_refuses_naming_candidates(self):
        with pytest.raises(dosegate.DoseError, match="absence is not a value"):
            dosegate.get_drug("morphine")

    def test_unratified_entry_refuses(self):
        ghost = {"ghostdrug": {"mg_per_kg": 1.0, "max_mg": 10.0,
                               "round_to": 1.0, "route": "oral",
                               "note": "ghost"}}
        with pytest.raises(dosegate.DoseError, match="unratified"):
            dosegate.get_drug("ghostdrug", ghost)


class TestRatification:
    def test_propose_returns_draft_never_applies(self):
        f = dict(dosegate.FORMULARY)
        draft = dosegate.propose_drug(
            "artemether", {"mg_per_kg": 3.0, "max_mg": 120.0,
                           "round_to": 10.0, "route": "im",
                           "note": "severe malaria"},
            proposer="dr-amina", formulary=f)
        assert draft["draft"] is True
        assert "artemether" not in f

    def test_duplicate_proposal_refuses(self):
        with pytest.raises(dosegate.DoseError, match="already ratified"):
            dosegate.propose_drug("paracetamol", {}, proposer="dr-amina")

    def test_missing_fields_refuse_absence(self):
        with pytest.raises(dosegate.DoseError, match="absence is not a value"):
            dosegate.propose_drug("artemether", {"mg_per_kg": 3.0},
                                  proposer="dr-amina")

    def test_self_ratify_refuses_four_eyes(self):
        f = dict(dosegate.FORMULARY)
        draft = dosegate.propose_drug(
            "artemether", {"mg_per_kg": 3.0, "max_mg": 120.0,
                           "round_to": 10.0, "route": "im",
                           "note": "severe malaria"},
            proposer="dr-amina", formulary=f)
        with pytest.raises(dosegate.DoseError, match="four eyes"):
            dosegate.ratify_drug(draft, ratifier="dr-amina", formulary=f)

    def test_second_ratifier_lands_entry(self):
        f = dict(dosegate.FORMULARY)
        draft = dosegate.propose_drug(
            "artemether", {"mg_per_kg": 3.0, "max_mg": 120.0,
                           "round_to": 10.0, "route": "im",
                           "note": "severe malaria"},
            proposer="dr-amina", formulary=f)
        entry = dosegate.ratify_drug(draft, ratifier="pharm-tobi",
                                     formulary=f)
        assert entry["ratified_by"] == ("dr-amina", "pharm-tobi")
        assert "artemether" in f


class TestPosture:
    def test_posture_all_false(self):
        for key in ("prescribes", "dispenses", "estimates_weight",
                    "rounds_silently", "exceeds_max_silently",
                    "adjusts_renally_without_factor", "guesses_formulary"):
            assert dosegate.POSTURE[key] is False, key

    def test_refusal_entry_points_raise(self):
        for fn in (dosegate.prescribe, dosegate.dispense,
                   dosegate.estimate_weight):
            with pytest.raises(dosegate.DoseError):
                fn()


class TestWeightContract:
    def test_bool_refuses(self):
        with pytest.raises(dosegate.DoseError, match="bool"):
            dosegate.calc_dose(True, "paracetamol")

    def test_prose_refuses(self):
        with pytest.raises(dosegate.DoseError, match="prose"):
            dosegate.calc_dose("heavy", "paracetamol")

    def test_non_positive_refuses_absence(self):
        with pytest.raises(dosegate.DoseError, match="absence is not a value"):
            dosegate.calc_dose(0, "paracetamol")

    def test_above_500_refuses_unit_check(self):
        with pytest.raises(dosegate.DoseError, match="check the unit"):
            dosegate.calc_dose(501, "paracetamol")


class TestCalc:
    def test_exact_weight_based_dose(self):
        d = dosegate.calc_dose(18, "paracetamol")
        assert d["unrounded_mg"] == 270.0
        assert d["dose_mg"] == 270.0
        assert d["capped"] is False

    def test_cap_is_flagged_never_silent(self):
        d = dosegate.calc_dose(25, "amoxicillin")
        assert d["unrounded_mg"] == 1250.0
        assert d["capped"] is True
        assert d["cap_mg"] == 1000.0
        assert d["dose_mg"] == 1000.0

    def test_rounding_down_declared(self):
        # 14 kg x 75 = 1050 -> down to nearest 50 = 1050 (exact); use
        # 13.5 kg: 1012.5 -> down to 1000
        d = dosegate.calc_dose(13.5, "ceftriaxone")
        assert d["unrounded_mg"] == 1012.5
        assert d["dose_mg"] == 1000.0
        assert d["rounding_rule"] == "down-never-up"

    def test_adjustment_factor_declared_as_data(self):
        d = dosegate.calc_dose(18, "paracetamol", adjustment_factor=0.5)
        assert d["unrounded_mg"] == 135.0
        assert d["adjustment_declared"] is True
        plain = dosegate.calc_dose(18, "paracetamol")
        assert plain["adjustment_declared"] is False

    def test_adjustment_factor_contract(self):
        with pytest.raises(dosegate.DoseError, match="prose"):
            dosegate.calc_dose(18, "paracetamol",
                               adjustment_factor="half")
        with pytest.raises(dosegate.DoseError, match="escalation"):
            dosegate.calc_dose(18, "paracetamol",
                               adjustment_factor=1.5)
        with pytest.raises(dosegate.DoseError, match="escalation"):
            dosegate.calc_dose(18, "paracetamol", adjustment_factor=0)

    def test_determinism_byte_identical(self):
        a = dosegate.calc_dose(18, "paracetamol")
        b = dosegate.calc_dose(18, "paracetamol")
        assert a == b


class TestVerify:
    def test_agreement_recorded(self):
        v = dosegate.verify_dose(18, "paracetamol", 270.0,
                                 prescriber_id="dr-amina",
                                 auditor_id="pharm-tobi")
        assert v["agrees"] is True
        assert v["escalated"] is False
        assert v["delta_mg"] == 0

    def test_disagreement_escalates_naming_delta_never_overrides(self):
        v = dosegate.verify_dose(18, "paracetamol", 300.0,
                                 prescriber_id="dr-amina",
                                 auditor_id="pharm-tobi")
        assert v["agrees"] is False
        assert v["escalated"] is True
        assert v["overridden"] is False
        assert v["delta_mg"] == 30.0
        assert v["recomputed_mg"] == 270.0

    def test_self_audit_refuses_four_eyes(self):
        with pytest.raises(dosegate.DoseError, match="four eyes"):
            dosegate.verify_dose(18, "paracetamol", 270.0,
                                 prescriber_id="dr-amina",
                                 auditor_id="dr-amina")

    def test_missing_ids_refuse(self):
        with pytest.raises(dosegate.DoseError, match="nobody owns"):
            dosegate.verify_dose(18, "paracetamol", 270.0,
                                 prescriber_id=None,
                                 auditor_id="pharm-tobi")
        with pytest.raises(dosegate.DoseError, match="nobody owns"):
            dosegate.verify_dose(18, "paracetamol", 270.0,
                                 prescriber_id="dr-amina",
                                 auditor_id=None)

    def test_expected_dose_contract(self):
        with pytest.raises(dosegate.DoseError, match="prose"):
            dosegate.verify_dose(18, "paracetamol", "a lot",
                                 prescriber_id="dr-amina",
                                 auditor_id="pharm-tobi")
        with pytest.raises(dosegate.DoseError, match="absence"):
            dosegate.verify_dose(18, "paracetamol", 0,
                                 prescriber_id="dr-amina",
                                 auditor_id="pharm-tobi")


class TestCensus:
    def test_census_is_data(self):
        c = dosegate.census()
        assert c["package"] == "dosegate"
        assert c["version"] == "1.0.0"
        assert c["drugs"] == ["amoxicillin", "ceftriaxone", "paracetamol"]
        assert c["drug_count"] == 3
        assert c["rounding_rule"] == "down-never-up"
        assert c["posture"] == dosegate.POSTURE
        assert c["adopters"] == ["packages/medgemma"]
        assert c["adopter_count"] == 1
        assert c["adopted_from_birth"] == "wave 53 (ADR-0117)"
        assert "out of scope" in c["scope"]
