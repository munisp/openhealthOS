"""Tests for uccatalog — the external Unity Catalog seam."""

import copy
import unittest

import uccatalog


class TestRegistry(unittest.TestCase):
    def test_version_stamp(self):
        self.assertEqual(uccatalog.__version__, "1.0.0")
        self.assertEqual(uccatalog.VERSION, "uccatalog@1.0.0")

    def test_registry_closed_four_assets(self):
        self.assertEqual(sorted(uccatalog.ASSETS),
                         ["lake.bronze.events", "lake.gold.aggregates",
                          "lake.gold.sketch_rollups",
                          "lake.silver.records"])
        self.assertEqual(len(uccatalog.ASSETS), 4)

    def test_every_entry_four_eyes(self):
        for entry in uccatalog.ASSETS.values():
            self.assertGreaterEqual(len(entry["ratified_by"]), 2)

    def test_unknown_asset_refuses_naming_candidates(self):
        with self.assertRaises(uccatalog.UCCatalogError) as ctx:
            uccatalog.get_asset("lake.silver.ghost")
        self.assertIn("absence is not a value", str(ctx.exception))
        self.assertIn("lake.silver.records", str(ctx.exception))

    def test_unratified_asset_refuses(self):
        ghost = copy.deepcopy(uccatalog.ASSETS)
        ghost["lake.gold.ghost"] = {"kind": "table", "layer": "gold",
                                    "owner": "x", "comment": "y",
                                    "ratified_by": ("one",)}
        with self.assertRaises(uccatalog.UCCatalogError) as ctx:
            uccatalog.get_asset("lake.gold.ghost", ghost)
        self.assertIn("four eyes", str(ctx.exception))


class TestQualifiedName(unittest.TestCase):
    def test_bool_and_prose_refuse(self):
        for bad in (True, 42, None, "", "   ", "lake.silver",
                    "lake.silver.records.extra"):
            with self.assertRaises(uccatalog.UCCatalogError):
                uccatalog.assert_qualified_name(bad)

    def test_unknown_catalog_refuses_naming_candidates(self):
        with self.assertRaises(uccatalog.UCCatalogError) as ctx:
            uccatalog.assert_qualified_name("vault.bronze.events")
        self.assertIn("absence is not a value", str(ctx.exception))
        self.assertIn("lake", str(ctx.exception))

    def test_good_name_approves(self):
        self.assertEqual(
            uccatalog.assert_qualified_name("lake.bronze.events"),
            "lake.bronze.events")


class TestProposalRatification(unittest.TestCase):
    def setUp(self):
        self.registry = copy.deepcopy(uccatalog.ASSETS)
        self.proposal = uccatalog.propose_asset(
            "lake.gold.dhis2_export",
            {"kind": "table", "layer": "gold",
             "owner": "packages/lakehouse", "comment": "DHIS2 bridge"},
            proposer="data-amina", registry=self.registry)

    def test_proposal_is_draft_never_applies(self):
        self.assertIs(self.proposal["draft"], True)
        self.assertIs(self.proposal["applies"], False)
        self.assertNotIn("lake.gold.dhis2_export", self.registry)

    def test_propose_duplicate_refuses(self):
        with self.assertRaises(uccatalog.UCCatalogError):
            uccatalog.propose_asset(
                "lake.bronze.events",
                {"kind": "table", "layer": "bronze",
                 "owner": "x", "comment": "y"},
                proposer="data-amina", registry=self.registry)

    def test_propose_missing_fields_refuses(self):
        with self.assertRaises(uccatalog.UCCatalogError) as ctx:
            uccatalog.propose_asset("lake.gold.x", {"kind": "table"},
                                    proposer="data-amina",
                                    registry=self.registry)
        self.assertIn("absence is not a value", str(ctx.exception))

    def test_propose_anonymous_refuses(self):
        with self.assertRaises(uccatalog.UCCatalogError):
            uccatalog.propose_asset(
                "lake.gold.x",
                {"kind": "table", "layer": "gold", "owner": "x",
                 "comment": "y"},
                proposer="", registry=self.registry)

    def test_self_ratify_refuses(self):
        with self.assertRaises(uccatalog.UCCatalogError) as ctx:
            uccatalog.ratify_asset(self.proposal,
                                   ratifier="data-amina",
                                   registry=self.registry)
        self.assertIn("four eyes", str(ctx.exception))

    def test_ratify_lands_entry(self):
        landed = uccatalog.ratify_asset(self.proposal,
                                        ratifier="eng-tobi",
                                        registry=self.registry)
        self.assertEqual(landed["ratified_by"],
                         ("data-amina", "eng-tobi"))
        self.assertIn("lake.gold.dhis2_export", self.registry)


class TestRegistration(unittest.TestCase):
    def test_commit_refuses(self):
        with self.assertRaises(uccatalog.UCCatalogError) as ctx:
            uccatalog.register_asset("lake.bronze.events", commit=True)
        self.assertIn("DRAFT", str(ctx.exception))

    def test_live_adapter_stated_refusal_never_fallback(self):
        with self.assertRaises(uccatalog.UCCatalogError) as ctx:
            uccatalog.register_asset(
                "lake.bronze.events",
                adapter=uccatalog.ADAPTER_LIVE)
        self.assertIn("live-catalog-unverified", str(ctx.exception))

    def test_unknown_adapter_refuses(self):
        with self.assertRaises(uccatalog.UCCatalogError):
            uccatalog.register_asset("lake.bronze.events",
                                     adapter="magic")

    def test_canned_plan_deterministic_draft(self):
        a = uccatalog.register_asset("lake.bronze.events")
        b = uccatalog.register_asset("lake.bronze.events")
        self.assertEqual(a, b)
        self.assertIs(a["draft"], True)
        self.assertEqual(a["operation"], "create-if-absent")
        self.assertEqual(len(a["plan_sha256"]), 64)

    def test_unratified_asset_never_plans(self):
        ghost = copy.deepcopy(uccatalog.ASSETS)
        ghost["lake.gold.ghost"] = {"kind": "table", "layer": "gold",
                                    "owner": "x", "comment": "y",
                                    "ratified_by": ("one",)}
        with self.assertRaises(uccatalog.UCCatalogError):
            uccatalog.get_asset("lake.gold.ghost", ghost)


class TestVerify(unittest.TestCase):
    def setUp(self):
        self.plan = uccatalog.register_asset("lake.gold.aggregates")

    def test_agreement_recorded_never_overridden(self):
        v = uccatalog.verify_registration(
            "lake.gold.aggregates", self.plan,
            registrar="data-amina", auditor="eng-tobi")
        self.assertIs(v["agrees"], True)
        self.assertIs(v["escalated"], False)
        self.assertIs(v["overridden"], False)
        self.assertIsNone(v["delta"])

    def test_drift_escalates_naming_delta(self):
        tampered = dict(self.plan)
        tampered["plan_sha256"] = "0" * 64
        v = uccatalog.verify_registration(
            "lake.gold.aggregates", tampered,
            registrar="data-amina", auditor="eng-tobi")
        self.assertIs(v["agrees"], False)
        self.assertIs(v["escalated"], True)
        self.assertIs(v["overridden"], False)
        self.assertEqual(v["delta"]["expected_sha256"], "0" * 64)

    def test_self_audit_refuses(self):
        with self.assertRaises(uccatalog.UCCatalogError) as ctx:
            uccatalog.verify_registration(
                "lake.gold.aggregates", self.plan,
                registrar="data-amina", auditor="data-amina")
        self.assertIn("four eyes", str(ctx.exception))

    def test_planless_refuses(self):
        with self.assertRaises(uccatalog.UCCatalogError):
            uccatalog.verify_registration(
                "lake.gold.aggregates", {"draft": True},
                registrar="data-amina", auditor="eng-tobi")


class TestPostureCensus(unittest.TestCase):
    def test_posture_all_false(self):
        self.assertEqual(len(uccatalog.POSTURE), 7)
        self.assertTrue(all(v is False
                            for v in uccatalog.POSTURE.values()))

    def test_census_pins(self):
        c = uccatalog.census()
        self.assertEqual(c["version"], "1.0.0")
        self.assertEqual(c["asset_count"], 4)
        self.assertEqual(c["adapters"], ["uccatalog-live",
                                         "stdlib-canned"])
        self.assertEqual(c["adapter_declared"], "stdlib-canned")
        self.assertEqual(c["live_status"], "live-catalog-unverified")
        self.assertEqual(c["adopters"], ["packages/lakehouse"])
        self.assertEqual(c["adopted_from_birth"], "wave 54 (ADR-0118)")
        self.assertEqual(len(c["posture"]), 7)


if __name__ == "__main__":
    unittest.main()
