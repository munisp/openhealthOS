"""test_shipgate.py — the readiness-gate contract.

Doctrines under test:
- The register is well-formed: unique ids, closed vocabularies, every
  remainder owned and closable-in-principle.
- Verdicts are three words: proven / stated-remainder /
  unsubstantiated. No "production ready".
- A claim without evidence is red. A remainder without an owner is
  refused at the door. The whole assessment fails closed on one bad
  entry — via a malformed REGISTER entry, not a skipped row.
- Evidence cross-check (ADR-0070): payload-named evidence that the
  proof index cannot verify is VOID — named, never silently dropped;
  a capability whose evidence all voids falls to unsubstantiated.
- Every payload ref in the register is registered in proofindex —
  the wave-6 blind spot cannot re-open at the readiness layer.
- The demo surface is deterministic, self-stamped, and its drills are
  named.
"""
import json
import os
import sys
import unittest

import shipgate
from shipgate import (CAPABILITIES, EVIDENCE_KINDS, OWNERS,
                      SHIPGATE_VERSION, ShipgateError, assess,
                      validate_entry, verdict_of)
import demo_shipgate

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.normpath(os.path.join(_HERE, "..",
                                                 "proofindex")))
import proofindex


def _entry(**over):
    base = {"id": "t", "title": "T", "layer": "l",
            "evidence": [{"kind": "test-suite", "ref": "tests"}],
            "outstanding": []}
    base.update(over)
    return base


class TestRegister(unittest.TestCase):
    """The standing register: well-formed, owned, substantiated."""

    def test_every_entry_validates(self):
        for e in CAPABILITIES:
            validate_entry(e)   # must not raise

    def test_unique_ids(self):
        ids = [e["id"] for e in CAPABILITIES]
        self.assertEqual(len(ids), len(set(ids)))

    def test_no_unsubstantiated_capability(self):
        report = assess()
        self.assertEqual(report["summary"]["unsubstantiated"], 0)
        self.assertTrue(report["summary"]["all_substantiated"])

    def test_every_remainder_owned(self):
        report = assess()
        self.assertTrue(report["summary"]["all_remainders_owned"])
        for row in report["capabilities"]:
            for out in row["outstanding"]:
                self.assertIn(out["owner"], OWNERS)
                self.assertTrue(out["needs"])

    def test_evidence_kinds_closed(self):
        for e in CAPABILITIES:
            for ev in e["evidence"]:
                self.assertIn(ev["kind"], EVIDENCE_KINDS)

    def test_regulatory_row_exists_and_is_honest(self):
        reg = [e for e in CAPABILITIES if e["id"] == "regulatory"]
        self.assertEqual(len(reg), 1)
        # Regulatory clearance is NEVER green on this platform.
        self.assertEqual(verdict_of(reg[0]), "stated-remainder")
        self.assertTrue(reg[0]["outstanding"])

    def test_every_payload_ref_is_registered(self):
        """A payload ref the index does not know is the wave-6 blind
        spot re-opened at the readiness layer — refused here."""
        registered = {e["path"] for e in proofindex.PAYLOADS}
        named = [ev["payload"] for e in CAPABILITIES
                 for ev in e["evidence"] if "payload" in ev]
        self.assertTrue(named)   # the cross-check must have teeth
        for p in named:
            self.assertIn(p, registered)


class TestEvidenceCrossCheck(unittest.TestCase):
    """ADR-0070: evidence the index cannot verify is void — named."""

    @staticmethod
    def _idx(*pairs):
        return {"payloads": [{"path": p, "status": s}
                             for p, s in pairs]}

    def test_verified_payload_keeps_proven(self):
        e = _entry(evidence=[{"kind": "determinism", "ref": "demo",
                              "payload": "apps/pwa/x.json"}])
        rows = assess(index=self._idx(("apps/pwa/x.json", "verified")),
                      entries=[e])["capabilities"]
        self.assertEqual(rows[0]["verdict"], "proven")
        self.assertEqual(rows[0]["evidence_alerts"], [])
        self.assertEqual(rows[0]["evidence"][0]["payload_status"],
                         "verified")

    def test_drifted_payload_voids_only_evidence(self):
        e = _entry(evidence=[{"kind": "determinism", "ref": "demo",
                              "payload": "apps/pwa/x.json"}])
        rows = assess(index=self._idx(("apps/pwa/x.json", "drift")),
                      entries=[e])["capabilities"]
        self.assertEqual(rows[0]["verdict"], "unsubstantiated")
        self.assertEqual(rows[0]["evidence_alerts"],
                         [{"payload": "apps/pwa/x.json",
                           "status": "drift"}])
        self.assertEqual(rows[0]["evidence_effective"], 0)

    def test_unregistered_payload_ref_is_void(self):
        e = _entry(evidence=[{"kind": "determinism", "ref": "demo",
                              "payload": "apps/pwa/ghost.json"}])
        rows = assess(index=self._idx(), entries=[e])["capabilities"]
        self.assertEqual(rows[0]["verdict"], "unsubstantiated")
        self.assertEqual(rows[0]["evidence_alerts"][0]["status"],
                         "unregistered")

    def test_absent_payload_is_void(self):
        e = _entry(evidence=[{"kind": "determinism", "ref": "demo",
                              "payload": "apps/pwa/x.json"}])
        rows = assess(index=self._idx(("apps/pwa/x.json", "absent")),
                      entries=[e])["capabilities"]
        self.assertEqual(rows[0]["verdict"], "unsubstantiated")

    def test_surviving_evidence_still_substantiates(self):
        """One rotten payload voids THAT evidence, named — the other
        proof still stands, and the row says so."""
        e = _entry(evidence=[
            {"kind": "test-suite", "ref": "tests"},
            {"kind": "determinism", "ref": "demo",
             "payload": "apps/pwa/x.json"}])
        rows = assess(index=self._idx(("apps/pwa/x.json", "drift")),
                      entries=[e])["capabilities"]
        self.assertEqual(rows[0]["verdict"], "proven")
        self.assertEqual(rows[0]["evidence_effective"], 1)
        self.assertEqual(len(rows[0]["evidence_alerts"]), 1)

    def test_no_index_states_not_run(self):
        report = assess(entries=[_entry()])
        xc = report["summary"]["evidence_crosscheck"]
        self.assertFalse(xc["run"])
        self.assertIn("note", xc)

    def test_crosscheck_summary_counts(self):
        entries = [
            _entry(id="a", evidence=[
                {"kind": "determinism", "ref": "d",
                 "payload": "p1"}]),
            _entry(id="b", evidence=[
                {"kind": "determinism", "ref": "d",
                 "payload": "p2"}]),
        ]
        report = assess(index=self._idx(("p1", "verified"),
                                        ("p2", "drift")),
                        entries=entries)
        xc = report["summary"]["evidence_crosscheck"]
        self.assertTrue(xc["run"])
        self.assertEqual(xc["payload_refs"], 2)
        self.assertEqual(xc["voided"], 1)
        self.assertFalse(xc["all_verified"])

    def test_malformed_payload_ref_refused(self):
        e = _entry(evidence=[{"kind": "determinism", "ref": "d",
                              "payload": ""}])
        with self.assertRaises(ShipgateError):
            validate_entry(e)

    def test_live_register_crosscheck_all_verified(self):
        """The real register against the real tree: every payload-named
        evidence must verify right now."""
        report = assess(index=proofindex.verify_all(
            root=os.path.normpath(os.path.join(_HERE, "..", "..")),
            generated_at="test"))
        xc = report["summary"]["evidence_crosscheck"]
        self.assertTrue(xc["run"])
        self.assertTrue(xc["all_verified"],
                        msg="voided evidence: %r" % [
                            (r["id"], r["evidence_alerts"])
                            for r in report["capabilities"]
                            if r["evidence_alerts"]])


class TestVerdicts(unittest.TestCase):
    """Three words, no more."""

    def test_proven(self):
        self.assertEqual(verdict_of(_entry()), "proven")

    def test_stated_remainder(self):
        e = _entry(outstanding=[{"item": "live cert",
                                 "needs": "a real endpoint",
                                 "owner": "operations"}])
        self.assertEqual(verdict_of(e), "stated-remainder")

    def test_no_evidence_is_unsubstantiated(self):
        self.assertEqual(verdict_of(_entry(evidence=[])),
                         "unsubstantiated")

    def test_adjectives_do_not_help(self):
        e = _entry(title="World-class, best-in-breed, revolutionary",
                   evidence=[])
        self.assertEqual(verdict_of(e), "unsubstantiated")


class TestFailClosed(unittest.TestCase):
    """Malformed claims are refused, never skipped."""

    def test_missing_field_refused(self):
        e = _entry()
        del e["evidence"]
        with self.assertRaises(ShipgateError):
            validate_entry(e)

    def test_unknown_evidence_kind_refused(self):
        e = _entry(evidence=[{"kind": "vibes", "ref": "trust me"}])
        with self.assertRaises(ShipgateError) as ctx:
            validate_entry(e)
        self.assertIn("closed", str(ctx.exception))

    def test_evidence_without_ref_refused(self):
        e = _entry(evidence=[{"kind": "test-suite", "ref": ""}])
        with self.assertRaises(ShipgateError):
            validate_entry(e)

    def test_ownerless_remainder_refused(self):
        e = _entry(outstanding=[{"item": "cert", "needs": "device",
                                 "owner": "nobody"}])
        with self.assertRaises(ShipgateError) as ctx:
            validate_entry(e)
        self.assertIn("owner", str(ctx.exception))

    def test_unclosable_remainder_refused(self):
        e = _entry(outstanding=[{"item": "cert", "needs": "",
                                 "owner": "operations"}])
        with self.assertRaises(ShipgateError):
            validate_entry(e)

    def test_unnamed_remainder_refused(self):
        e = _entry(outstanding=[{"item": "", "needs": "x",
                                 "owner": "operations"}])
        with self.assertRaises(ShipgateError):
            validate_entry(e)

    def test_one_bad_entry_refuses_the_report(self):
        saved = shipgate.CAPABILITIES
        try:
            shipgate.CAPABILITIES = saved + [_entry(
                id="rogue",
                evidence=[{"kind": "marketing", "ref": "ad"}])]
            with self.assertRaises(ShipgateError):
                assess()
        finally:
            shipgate.CAPABILITIES = saved

    def test_duplicate_id_refused(self):
        saved = shipgate.CAPABILITIES
        try:
            shipgate.CAPABILITIES = saved + [dict(saved[0])]
            with self.assertRaises(ShipgateError) as ctx:
                assess()
            self.assertIn("duplicate", str(ctx.exception))
        finally:
            shipgate.CAPABILITIES = saved


class TestDemoShipproof(unittest.TestCase):
    """The demo surface: deterministic, self-stamped, drills named."""

    def test_deterministic_byte_identical(self):
        a = demo_shipgate.run_demo()
        b = demo_shipgate.run_demo()
        self.assertEqual(json.dumps(a, sort_keys=True),
                         json.dumps(b, sort_keys=True))

    def test_stamp_contract(self):
        p = demo_shipgate.run_demo()
        body = {k: v for k, v in p.items() if k != "sha256"}
        import hashlib
        expect = hashlib.sha256(
            json.dumps(body, sort_keys=True,
                       separators=(",", ":")).encode()).hexdigest()
        self.assertEqual(p["sha256"], expect)
        self.assertRegex(p["sha256"], r"^[0-9a-f]{64}$")

    def test_payload_shape(self):
        p = demo_shipgate.run_demo()
        self.assertTrue(p["flags"]["all_substantiated"])
        self.assertTrue(p["flags"]["all_remainders_owned"])
        self.assertTrue(p["flags"]["drills_named"])
        self.assertTrue(p["flags"]["evidence_crosscheck_run"])
        self.assertTrue(p["flags"]["all_evidence_verified"])
        self.assertEqual(len(p["drills"]), 4)
        self.assertEqual({d["verdict"] for d in p["drills"]},
                         {"unsubstantiated", "refused"})
        s = p["assessment"]["summary"]
        self.assertEqual(s["total"],
                         s["proven"] + s["stated_remainder"]
                         + s["unsubstantiated"])
        self.assertIn("why_demo", p["honesty"])
        self.assertIn("evidence_crosscheck", p["honesty"])

    def test_file_emission(self):
        demo_shipgate.main()
        out = os.path.normpath(demo_shipgate.OUT)
        with open(out) as fh:
            back = json.load(fh)
        self.assertEqual(back["version"], demo_shipgate.DEMO_VERSION)
        self.assertEqual(back["assessment"]["version"],
                         SHIPGATE_VERSION)


if __name__ == "__main__":
    unittest.main()


class TestOpsEvidenceReport(unittest.TestCase):
    def test_report_through_opsgate(self):
        import shipgate
        rep = shipgate.ops_evidence_report()
        self.assertTrue(rep["engine"].startswith("opsgate:"))
        self.assertEqual(rep["coverage"]["status"], "COVERED")
        self.assertTrue(rep["drill"]["replay_identical"])
        self.assertFalse(rep["mismatch"]["replay_identical"])
        self.assertIn("nightly-2026-12-31",
                      rep["mismatch"]["mismatch"])

    def test_report_is_draft(self):
        import shipgate
        rep = shipgate.ops_evidence_report()
        self.assertTrue(rep["draft"])


class TestA11yReport(unittest.TestCase):
    def test_report_through_a11ygate(self):
        import shipgate
        rep = shipgate.a11y_report()
        self.assertTrue(rep["engine"].startswith("a11ygate:"))
        self.assertEqual(rep["coverage"]["status"], "COVERED")
        self.assertTrue(rep["passing_pair"]["aa_normal"])
        self.assertIn("4.48", rep["named_failure"])

    def test_report_is_draft(self):
        import shipgate
        self.assertTrue(shipgate.a11y_report()["draft"])


class TestDesignReport(unittest.TestCase):
    def test_report_through_designgate(self):
        import shipgate
        rep = shipgate.design_report()
        self.assertTrue(rep["engine"].startswith("designgate:"))
        self.assertEqual(rep["verified"]["status"], "VERIFIED")
        self.assertIn("color-accent", rep["drift_refusal"])
        self.assertTrue(rep["contrast"]["all_pass"])

    def test_report_is_draft(self):
        import shipgate
        self.assertTrue(shipgate.design_report()["draft"])
