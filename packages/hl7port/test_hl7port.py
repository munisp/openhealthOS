"""Tests for the hl7port clean-room messaging bridge (ADR-0099)."""

from __future__ import annotations

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "csvpath"))

import hl7port  # noqa: E402
import csvpath  # noqa: E402
import demo_hl7port  # noqa: E402  # fixture builder is the shared rail

RULESET = demo_hl7port.RULESET
FIXTURES = demo_hl7port.FIXTURES


class TestAdapterDeclaration(unittest.TestCase):
    def test_single_adapter_no_wheel(self):
        self.assertEqual(hl7port.ADAPTER, "stdlib-cleanroom")

    def test_refused_dependency_stated(self):
        self.assertIn("hl7", hl7port.REFUSED_DEPENDENCY)
        self.assertIn("refused", hl7port.REFUSED_DEPENDENCY)
        self.assertIn("purity", hl7port.REFUSED_DEPENDENCY)
        self.assertIn("ADR-0005", hl7port.REFUSED_DEPENDENCY)
        self.assertIn("not for licence", hl7port.REFUSED_DEPENDENCY)

    def test_subset_pinned_as_data(self):
        self.assertIn("pipe-delimited", hl7port.SUBSET)
        self.assertIn("MSH", hl7port.SUBSET)
        self.assertIn("carriage-return", hl7port.SUBSET)

    def test_posture_flags_pinned(self):
        self.assertFalse(hl7port.COMPONENTS_EXPLODED)
        self.assertFalse(hl7port.MLLP_UNWRAPPED)
        self.assertFalse(hl7port.BATCHES_SPLIT)

    def test_registries_closed_data(self):
        self.assertEqual(sorted(hl7port.MESSAGE_REGISTRY),
                         ["ADT^A01", "ADT^A03", "ADT^A08", "ORU^R01"])
        self.assertEqual(sorted(hl7port.SEGMENT_REGISTRY),
                         ["EVN", "MSH", "OBR", "OBX", "PID", "PV1"])
        self.assertEqual(len(hl7port.FIELD_REGISTRY), 10)
        required = [k for k, (_n, t) in hl7port.FIELD_REGISTRY.items()
                    if t == 1]
        self.assertEqual(sorted(required),
                         [("MSH", 9), ("MSH", 10), ("MSH", 12),
                          ("PID", 3), ("PID", 5)])


class TestRefusals(unittest.TestCase):
    def _refusal(self, payload):
        with self.assertRaises(hl7port.Hl7Refusal) as ctx:
            hl7port.read_message(payload)
        return str(ctx.exception)

    def test_mllp_refused_names_unwraps(self):
        message = self._refusal(FIXTURES["msg_mllp"])
        self.assertIn("MLLP", message)
        self.assertIn("operator unwraps upstream", message)

    def test_batch_refused_names_segment(self):
        message = self._refusal(FIXTURES["msg_batch"])
        self.assertIn("FHS", message)
        self.assertIn("operator splits upstream", message)

    def test_bare_lf_refused_names_normalises(self):
        message = self._refusal(FIXTURES["msg_lf"])
        self.assertIn("operator normalises upstream", message)

    def test_xml_refused_names_converts(self):
        message = self._refusal(FIXTURES["msg_xml"])
        self.assertIn("operator converts upstream", message)

    def test_noise_refused_never_sniffed(self):
        message = self._refusal(FIXTURES["msg_noise"])
        self.assertIn("never sniffed", message)

    def test_unknown_message_type_refused_names_candidates(self):
        message = self._refusal(FIXTURES["msg_unknown_type"])
        self.assertIn("ZZZ^Z99", message)
        self.assertIn("ADT^A01", message)
        self.assertIn("ORU^R01", message)

    def test_unknown_segment_refused_names_segment(self):
        message = self._refusal(FIXTURES["msg_zseg"])
        self.assertIn("ZZI", message)
        self.assertIn("closed data", message)

    def test_empty_msh9_refused(self):
        message = self._refusal(
            FIXTURES["msg_ok"].replace("|ADT^A01|", "||"))
        self.assertIn("MSH-9", message)
        self.assertIn("never sniffed", message)

    def test_missing_required_segment_refused(self):
        message = self._refusal(FIXTURES["msg_no_pv1"])
        self.assertIn("PV1", message)
        self.assertIn("structural absence", message)

    def test_bad_separator_refused(self):
        message = self._refusal(
            FIXTURES["msg_ok"].replace("MSH|", "MSH^", 1))
        self.assertIn("MSH-1", message)

    def test_bad_encoding_chars_refused(self):
        message = self._refusal(
            FIXTURES["msg_ok"].replace("^~\\&", "*!@#"))
        self.assertIn("MSH-2", message)

    def test_bad_bytes_refused_names_transcode(self):
        message = self._refusal(FIXTURES["msg_bad_bytes"])
        self.assertIn("decode failure", message)
        self.assertIn("transcodes upstream", message)

    def test_wrong_type_refused(self):
        message = self._refusal(12345)
        self.assertIn("fail-closed", message)

    def test_interior_empty_segment_refused(self):
        payload = FIXTURES["msg_ok"].replace(
            "EVN|A01|20261205090000\r", "EVN|A01|20261205090000\r\r")
        message = self._refusal(payload)
        self.assertIn("empty segment", message)


class TestParsing(unittest.TestCase):
    def test_ok_rows_and_counts(self):
        message = hl7port.read_message(FIXTURES["msg_ok"])
        self.assertEqual(len(message["rows"]), 7)
        self.assertEqual(message["registered_fields"], 7)
        self.assertEqual(message["undeclared_fields"], 15)
        self.assertEqual(message["repetitions"], 0)
        self.assertEqual(message["absent_fields"], [])
        self.assertEqual(message["empty_fields"], [])

    def test_declared_metadata_extracted(self):
        message = hl7port.read_message(FIXTURES["msg_ok"])
        self.assertEqual(message["message_type"], "ADT^A01")
        self.assertEqual(message["version"], "2.5.1")
        self.assertEqual(message["control_id"], "CTRL00001")
        self.assertEqual(message["segments"], 4)

    def test_components_pass_through_verbatim(self):
        rows = hl7port.read_message(FIXTURES["msg_oru"])["rows"]
        self.assertIn(("OBR-4", "883-9^HbA1c^LN"), rows)
        self.assertIn(("PID-3", "OH-0042917^^^OH^MR"), rows)

    def test_repetitions_wire_order_never_sorted(self):
        message = hl7port.read_message(FIXTURES["msg_oru"])
        self.assertEqual(len(message["rows"]), 12)
        self.assertEqual([v for k, v in message["rows"] if k == "OBX-5"],
                         ["5.9", "13.2", "5.9"])
        self.assertEqual(message["repetitions"], 4)

    def test_absent_field_named_and_rowed_empty(self):
        message = hl7port.read_message(FIXTURES["msg_absent"])
        self.assertEqual(message["absent_fields"], ["PID-5"])
        self.assertIn(("PID-5", ""), message["rows"])

    def test_empty_fields_named(self):
        message = hl7port.read_message(FIXTURES["msg_dirty"])
        self.assertEqual(message["empty_fields"], ["PID-5", "PV1-2"])

    def test_bytes_input_decoded_utf8(self):
        message = hl7port.read_message(FIXTURES["msg_bytes"])
        self.assertEqual(message["message_type"], "ADT^A01")

    def test_deterministic(self):
        a = hl7port.read_message(FIXTURES["msg_ok"])
        b = hl7port.read_message(FIXTURES["msg_ok"])
        self.assertEqual(a, b)


class TestValidate(unittest.TestCase):
    def test_clean_message_passes(self):
        report = hl7port.validate(FIXTURES["msg_ok"], RULESET)
        self.assertEqual(report["verdict"], "pass")
        self.assertEqual(report["rows"], 7)

    def test_oru_message_passes_with_repetitions(self):
        report = hl7port.validate(FIXTURES["msg_oru"], RULESET)
        self.assertEqual(report["verdict"], "pass")
        self.assertEqual(report["rows"], 12)

    def test_dirty_message_fails_not_empty(self):
        report = hl7port.validate(FIXTURES["msg_dirty"], RULESET)
        self.assertEqual(report["verdict"], "fail")
        self.assertEqual(report["violation_count"], 2)
        rules = sorted(v["rule"] for v in report["violations"])
        self.assertEqual(rules, ["not_empty", "not_empty"])

    def test_source_block_postures_stated(self):
        source = hl7port.validate(FIXTURES["msg_ok"], RULESET)["source"]
        self.assertEqual(source["format"], "hl7v2-pipe")
        self.assertEqual(source["adapter"], "stdlib-cleanroom")
        self.assertFalse(source["components_exploded"])
        self.assertFalse(source["mllp_unwrapped"])
        self.assertFalse(source["batches_split"])
        self.assertEqual(source["message_type_selection"],
                         "declared in MSH-9, never sniffed")

    def test_census_pins(self):
        census = hl7port.census()
        self.assertEqual(census["adapter"], "stdlib-cleanroom")
        self.assertEqual(census["message_types"], 4)
        self.assertEqual(census["segments"], 6)
        self.assertEqual(census["registry_fields"], 10)
        self.assertEqual(census["required_fields"], 5)
        self.assertFalse(census["components_exploded"])
        self.assertIn("hl7", census["refused_dependency"])


if __name__ == "__main__":
    unittest.main()
