import json
import os
import tempfile
import unittest

from lakehouse import build, HAVE_PARQUET, main


def fixture_events():
    return [
        {"id": "e1", "facility": "F-1", "type": "encounter", "ts": "2026-10-01T09:00:00Z",
         "payload": {"patient": "P-1", "diagnosis": "malaria"}},
        {"id": "e2", "facility": "F-1", "type": "claim_decided", "ts": "2026-10-01T10:00:00Z",
         "payload": {"claim_id": "C-1", "scheme": "BHCPF-VUL", "payable_ngn": 4500}},
        {"id": "e3", "facility": "F-2", "type": "claim_decided", "ts": "2026-10-02T11:00:00Z",
         "payload": {"claim_id": "C-2", "scheme": "BHCPF-VUL", "payable_ngn": 1500}},
        {"id": "e4", "facility": "F-2", "type": "encounter", "ts": "2026-10-02T12:00:00Z",
         "payload": {"patient": "P-9", "diagnosis": "anaemia"}},
    ]


class LakehouseTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()

    def tearDown(self):
        self.dir.cleanup()

    def _read_partition(self, base):
        if os.path.exists(base + ".parquet"):
            import pyarrow.parquet as pq
            return pq.read_table(base + ".parquet").to_pylist()
        with open(base + ".jsonl") as fh:
            return [json.loads(l) for l in fh if l.strip()]

    def test_bronze_partitions_by_day(self):
        out = os.path.join(self.dir.name, "lake")
        result = build(fixture_events(), out)
        self.assertEqual(result["bronze_rows"], 4)
        d1 = self._read_partition(os.path.join(out, "bronze", "day=2026-10-01", "events"))
        d2 = self._read_partition(os.path.join(out, "bronze", "day=2026-10-02", "events"))
        self.assertEqual(len(d1), 2)
        self.assertEqual(len(d2), 2)

    def test_silver_canonical_tables(self):
        out = os.path.join(self.dir.name, "lake")
        build(fixture_events(), out)
        claims = self._read_partition(os.path.join(out, "silver", "type=claim_decided", "records"))
        self.assertEqual(len(claims), 2)
        self.assertEqual(claims[0]["facility"], "F-1")
        self.assertIn("scheme", claims[0])

    def test_gold_aggregates(self):
        out = os.path.join(self.dir.name, "lake")
        result = build(fixture_events(), out)
        agg = result["gold"]
        self.assertEqual(agg["claim_value_by_scheme_ngn"]["BHCPF-VUL"], 6000)
        self.assertEqual(agg["events_by_facility"], {"F-1": 2, "F-2": 2})
        with open(os.path.join(out, "gold", "aggregates.json")) as fh:
            on_disk = json.load(fh)
        self.assertEqual(on_disk["events_by_type"]["encounter"], 2)

    def test_cli(self):
        out = os.path.join(self.dir.name, "lake")
        src = os.path.join(self.dir.name, "events.jsonl")
        with open(src, "w") as fh:
            for ev in fixture_events():
                fh.write(json.dumps(ev) + "\n")
        self.assertEqual(main(["build", "--events", src, "--out", out]), 0)

    def test_format_flag_reflects_pyarrow(self):
        out = os.path.join(self.dir.name, "lake")
        result = build(fixture_events(), out)
        self.assertEqual(result["format"], "parquet" if HAVE_PARQUET else "jsonl")


class TestCatalogManifest(unittest.TestCase):
    def test_manifest_computes_through_uccatalog(self):
        import lakehouse
        m = lakehouse.catalog_manifest()
        self.assertEqual(lakehouse.__version__, "1.1.0")
        self.assertEqual(m["engine"], "uccatalog:uccatalog@1.0.0")
        self.assertIs(m["draft"], True)
        self.assertEqual(m["commits"], 0)
        self.assertEqual(len(m["plans"]), 4)
        self.assertEqual(m["adopted_from_birth"], "wave 54 (ADR-0118)")

    def test_manifest_deterministic(self):
        import lakehouse
        self.assertEqual(lakehouse.catalog_manifest(),
                         lakehouse.catalog_manifest())

    def test_manifest_plans_are_drafts(self):
        import lakehouse
        for plan in lakehouse.catalog_manifest()["plans"]:
            self.assertIs(plan["draft"], True)
            self.assertEqual(plan["operation"], "create-if-absent")
            self.assertEqual(len(plan["ratified_by"]), 2)


if __name__ == "__main__":
    unittest.main()


class TestPseudonymReport(unittest.TestCase):
    def test_shape(self):
        from lakehouse import pseudonym_report
        r = pseudonym_report()
        self.assertEqual(r["engine"], "pseudgate:pseudgate@1.0.0")
        self.assertTrue(r["draft"])
        self.assertEqual(r["commits"], 0)
        self.assertEqual(len(r["tables"]), 3)
        self.assertEqual(r["adopted_from_birth"],
                         "wave 63 (ADR-0127)")

    def test_stable_through_gate(self):
        from lakehouse import pseudonym_report
        r = pseudonym_report()
        self.assertTrue(r["stable"])
        self.assertEqual(r["sample_plan"]["unmapped_columns"],
                         ["note"])


class TestArchetypeReport(unittest.TestCase):
    def test_engine_and_replay(self):
        import lakehouse  # noqa: E402
        rep = lakehouse.archetype_report()
        self.assertTrue(rep["engine"].startswith(
            "archegate:archegate@"))
        self.assertTrue(rep["replay_identical"])

    def test_refusals_named(self):
        import lakehouse  # noqa: E402
        rep = lakehouse.archetype_report()
        self.assertIn("vibes", rep["unknown_slot_refusal"])
        self.assertIn("diastolic", rep["missing_slot_refusal"])

    def test_adopted_from_birth(self):
        import lakehouse  # noqa: E402
        self.assertIn("wave 72",
                      lakehouse.archetype_report()[
                          "adopted_from_birth"])


class TestDhis2ExportReport(unittest.TestCase):
    def test_report_through_dhisgate(self):
        import lakehouse
        rep = lakehouse.dhis2_export_report()
        self.assertTrue(rep["engine"].startswith("dhisgate:"))
        self.assertTrue(rep["replay_identical"])
        self.assertIn("vibes", rep["unmapped_refusal"])
        self.assertEqual(len(rep["export"]["dataValueSet"]), 2)

    def test_report_is_draft(self):
        import lakehouse
        rep = lakehouse.dhis2_export_report()
        self.assertTrue(rep["draft"])
        self.assertEqual(rep["commits"], 0)
