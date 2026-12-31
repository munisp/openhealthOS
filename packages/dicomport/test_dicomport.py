"""Tests for the dicomport clean-room imaging-metadata bridge
(ADR-0098)."""

from __future__ import annotations

import os
import struct
import sys
import unittest

sys.path.insert(0, os.path.dirname(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "csvpath"))

import dicomport  # noqa: E402
import csvpath  # noqa: E402
import demo_dicomport  # noqa: E402  # fixture builder is the shared rail

RULESET = demo_dicomport.RULESET
FIXTURES = demo_dicomport.FIXTURES
COMMON = demo_dicomport.COMMON


class TestAdapterDeclaration(unittest.TestCase):
    def test_single_adapter_no_wheel(self):
        self.assertEqual(dicomport.ADAPTER, "stdlib-cleanroom")

    def test_refused_dependency_stated(self):
        self.assertIn("pydicom", dicomport.REFUSED_DEPENDENCY)
        self.assertIn("refused", dicomport.REFUSED_DEPENDENCY)
        self.assertIn("purity", dicomport.REFUSED_DEPENDENCY)
        self.assertIn("ADR-0005", dicomport.REFUSED_DEPENDENCY)
        self.assertIn("not for licence", dicomport.REFUSED_DEPENDENCY)

    def test_subset_pinned_as_data(self):
        self.assertIn("Part-10", dicomport.SUBSET)
        self.assertIn("DICM", dicomport.SUBSET)
        self.assertIn("Explicit VR Little Endian", dicomport.SUBSET)

    def test_posture_flags_pinned(self):
        self.assertFalse(dicomport.EXTRACTS_PIXELS)
        self.assertFalse(dicomport.FLATTENS_SEQUENCES)


class TestOpenFailClosed(unittest.TestCase):
    def test_str_refused(self):
        with self.assertRaises(dicomport.DicomRefusal) as ctx:
            dicomport.read_dataset("tag_name,tag_value\n")
        self.assertIn("reads file BYTES", str(ctx.exception))

    def test_noise_refused(self):
        with self.assertRaises(dicomport.DicomRefusal) as ctx:
            dicomport.read_dataset(FIXTURES["dcm_noise"])
        self.assertIn("no DICM prefix", str(ctx.exception))
        self.assertIn("never sniffed", str(ctx.exception))

    def test_truncated_preamble_refused(self):
        with self.assertRaises(dicomport.DicomRefusal) as ctx:
            dicomport.read_dataset(FIXTURES["dcm_ok"][:64])
        self.assertIn("no DICM prefix", str(ctx.exception))

    def test_truncated_element_refused(self):
        with self.assertRaises(dicomport.DicomRefusal) as ctx:
            dicomport.read_dataset(FIXTURES["dcm_ok"][:-2])
        self.assertIn("truncated", str(ctx.exception))

    def test_no_transfer_syntax_refused(self):
        payload = b"\x00" * 128 + b"DICM" + b"\x02\x00\x00\x00UL" + \
            struct.pack("<H", 4) + struct.pack("<I", 0)
        with self.assertRaises(dicomport.DicomRefusal) as ctx:
            dicomport.read_dataset(payload)
        self.assertIn("no transfer syntax", str(ctx.exception))


class TestTransferSyntaxDeclared(unittest.TestCase):
    def test_implicit_refused_names_uid(self):
        with self.assertRaises(dicomport.DicomRefusal) as ctx:
            dicomport.read_dataset(FIXTURES["dcm_implicit"])
        self.assertIn("1.2.840.10008.1.2", str(ctx.exception))
        self.assertIn("operator converts upstream", str(ctx.exception))

    def test_bigendian_refused_names_uid(self):
        with self.assertRaises(dicomport.DicomRefusal) as ctx:
            dicomport.read_dataset(FIXTURES["dcm_bigendian"])
        self.assertIn("1.2.840.10008.1.2.2", str(ctx.exception))

    def test_deflated_refused_names_uid(self):
        with self.assertRaises(dicomport.DicomRefusal) as ctx:
            dicomport.read_dataset(FIXTURES["dcm_deflated"])
        self.assertIn("1.2.840.10008.1.2.1.99", str(ctx.exception))

    def test_encapsulated_syntax_refused_transcodes(self):
        dcm = demo_dicomport.build_dcm(
            COMMON, transfer_syntax="1.2.840.10008.1.2.4.50")
        with self.assertRaises(dicomport.DicomRefusal) as ctx:
            dicomport.read_dataset(dcm)
        self.assertIn("1.2.840.10008.1.2.4.50", str(ctx.exception))
        self.assertIn("operator-transcodes-upstream",
                      str(ctx.exception))

    def test_pinned_syntax_passes_selection_stated(self):
        report = dicomport.validate(FIXTURES["dcm_ok"], RULESET)
        source = report["source"]
        self.assertEqual(source["transfer_syntax"],
                         dicomport.EXPLICIT_VR_LE)
        self.assertEqual(source["transfer_syntax_selection"],
                         "declared in the file-meta group, never "
                         "sniffed")


class TestRegistryClosed(unittest.TestCase):
    def test_unknown_public_tag_refused(self):
        dcm = demo_dicomport.build_dcm(
            COMMON + [((0x0008, 0x1030), "LO", b"CT Head")])
        with self.assertRaises(dicomport.DicomRefusal) as ctx:
            dicomport.read_dataset(dcm)
        self.assertIn("(0008,1030)", str(ctx.exception))
        self.assertIn("closed data", str(ctx.exception))

    def test_private_tag_refused(self):
        dcm = demo_dicomport.build_dcm(
            COMMON + [((0x0009, 0x0010), "LO", b"private")])
        with self.assertRaises(dicomport.DicomRefusal) as ctx:
            dicomport.read_dataset(dcm)
        self.assertIn("private data element (0009,0010)",
                      str(ctx.exception))

    def test_vr_mismatch_refused(self):
        dcm = demo_dicomport.build_dcm(
            COMMON[:1] + [((0x0010, 0x0020), "PN", b"OH-0042917")]
            + COMMON[2:])
        with self.assertRaises(dicomport.DicomRefusal) as ctx:
            dicomport.read_dataset(dcm)
        self.assertIn("VR mismatch", str(ctx.exception))
        self.assertIn("declared LO, found PN", str(ctx.exception))

    def test_sequence_refused_naming_tag(self):
        with self.assertRaises(dicomport.DicomRefusal) as ctx:
            dicomport.read_dataset(FIXTURES["dcm_seq"])
        self.assertIn("ReferencedImageSequence", str(ctx.exception))
        self.assertIn("operator expands upstream", str(ctx.exception))
        self.assertIn("FLATTENS_SEQUENCES=False", str(ctx.exception))

    def test_binary_vr_refused_naming_vr(self):
        with self.assertRaises(dicomport.DicomRefusal) as ctx:
            dicomport.read_dataset(FIXTURES["dcm_binary"])
        self.assertIn("binary VR US", str(ctx.exception))
        self.assertIn("operator-converts-upstream", str(ctx.exception))


class TestPixelPosture(unittest.TestCase):
    def test_pixels_counted_never_decoded(self):
        report = dicomport.validate(FIXTURES["dcm_pixels"], RULESET)
        source = report["source"]
        self.assertEqual(source["pixel_bytes"], 512)
        self.assertEqual(source["pixel_frames"], 1)
        self.assertTrue(source["pixel_present"])
        self.assertFalse(source["pixels_extracted"])
        self.assertEqual(report["rows"], 7)

    def test_pixel_file_core_digest_matches_clean_file(self):
        pixels = dicomport.validate(FIXTURES["dcm_pixels"], RULESET)
        clean = dicomport.validate(FIXTURES["dcm_ok"], RULESET)
        self.assertEqual(demo_dicomport._core_digest(pixels),
                         demo_dicomport._core_digest(clean))
        diff = sorted(
            k for k in set(pixels["source"]) | set(clean["source"])
            if pixels["source"].get(k) != clean["source"].get(k))
        self.assertEqual(diff, ["pixel_bytes", "pixel_frames",
                                "pixel_present"])

    def test_pixel_only_refused(self):
        with self.assertRaises(dicomport.DicomRefusal) as ctx:
            dicomport.read_dataset(FIXTURES["dcm_pixel_only"])
        self.assertIn("zero declared tag rows", str(ctx.exception))
        self.assertIn("256 pixel bytes stated", str(ctx.exception))
        self.assertIn("pixel data is never data", str(ctx.exception))

    def test_encapsulated_pixels_refused(self):
        with self.assertRaises(dicomport.DicomRefusal) as ctx:
            dicomport.read_dataset(FIXTURES["dcm_encapsulated"])
        self.assertIn("undefined length", str(ctx.exception))
        self.assertIn("operator-transcodes-upstream",
                      str(ctx.exception))

    def test_frames_default_one_stated(self):
        dcm = demo_dicomport.build_dcm(COMMON[:6] + [
            ((0x7FE0, 0x0010), "OW", b"\x00" * 16)])
        dataset = dicomport.read_dataset(dcm)
        self.assertEqual(dataset["pixel_frames"], 1)


class TestAbsencePosture(unittest.TestCase):
    def test_absent_required_named_twice(self):
        report = dicomport.validate(FIXTURES["dcm_absent"], RULESET)
        self.assertEqual(report["source"]["absent_tags"],
                         ["StudyInstanceUID"])
        self.assertEqual(report["verdict"], "fail")
        viols = [v for v in report["violations"]
                 if v["rule"] == "not_empty"]
        self.assertEqual(len(viols), 1)
        self.assertEqual(viols[0]["column"], "tag_value")
        self.assertIn("absence is not a value", viols[0]["reason"])

    def test_present_but_empty_named_twice(self):
        report = dicomport.validate(FIXTURES["dcm_dirty"], RULESET)
        self.assertEqual(report["source"]["empty_tags"], ["Modality"])
        viols = [v for v in report["violations"]
                 if v["rule"] == "not_empty"]
        self.assertEqual(len(viols), 1)
        self.assertEqual(viols[0]["column"], "tag_value")


class TestDeterminismAndSeam(unittest.TestCase):
    def test_fixture_bytes_deterministic(self):
        a = demo_dicomport.build_dcm(COMMON)
        self.assertEqual(a, FIXTURES["dcm_ok"])

    def test_row_order_declared_never_sorted(self):
        dataset = dicomport.read_dataset(FIXTURES["dcm_ok"])
        self.assertEqual([name for name, _v in dataset["rows"]],
                         ["PatientName", "PatientID",
                          "StudyInstanceUID", "SOPInstanceUID",
                          "Modality", "StudyDate", "NumberOfFrames"])

    def test_two_validations_same_digest(self):
        a = dicomport.validate(FIXTURES["dcm_ok"], RULESET)
        b = dicomport.validate(FIXTURES["dcm_ok"], RULESET)
        self.assertEqual(csvpath.validate_digest(a),
                         csvpath.validate_digest(b))

    def test_source_block_shape(self):
        report = dicomport.validate(FIXTURES["dcm_ok"], RULESET)
        source = report["source"]
        self.assertEqual(source["format"], "dicom")
        self.assertEqual(source["adapter"], "stdlib-cleanroom")
        self.assertEqual(source["transfer_syntax"],
                         dicomport.EXPLICIT_VR_LE)
        self.assertEqual(source["tags"], 7)
        self.assertEqual(source["absent_tags"], [])
        self.assertEqual(source["empty_tags"], [])
        self.assertFalse(source["pixel_present"])
        self.assertFalse(source["pixels_extracted"])
        self.assertFalse(source["sequences_flattened"])

    def test_census_shape(self):
        c = dicomport.census()
        self.assertEqual(c["adapter"], "stdlib-cleanroom")
        self.assertEqual(c["version"], "1.0.0")
        self.assertIn("pydicom", c["refused_dependency"])
        self.assertFalse(c["extracts_pixels"])
        self.assertFalse(c["flattens_sequences"])
        self.assertIn("Part-10", c["subset"])
        self.assertEqual(c["registry_tags"], len(dicomport.TAG_REGISTRY))
        self.assertEqual(c["required_tags"], 5)


class TestViolationsThroughThePinnedContract(unittest.TestCase):
    def test_all_violations_named(self):
        report = dicomport.validate(FIXTURES["dcm_dirty"], RULESET)
        self.assertEqual(report["verdict"], "fail")
        for viol in report["violations"]:
            self.assertIsInstance(viol["row"], int)
            self.assertTrue(viol["column"])
            self.assertTrue(viol["rule"])
            self.assertTrue(viol["reason"])

    def test_duplicate_names_first_row(self):
        report = dicomport.validate(FIXTURES["dcm_dirty"], RULESET)
        viol = next(v for v in report["violations"]
                    if v["rule"] == "unique")
        self.assertEqual(viol["row"], 9)
        self.assertEqual(viol["column"], "tag_name")
        self.assertIn("first seen at row 2", viol["reason"])

    def test_header_contract_exact(self):
        report = dicomport.validate(FIXTURES["dcm_ok"], RULESET)
        self.assertTrue(report["header"]["required_ok"])
        self.assertEqual(report["header"]["missing"], [])
        self.assertEqual(report["header"]["extra"], [])


if __name__ == "__main__":
    unittest.main()


class TestDateshiftReport(unittest.TestCase):
    def test_shape(self):
        from dicomport import dateshift_report
        r = dateshift_report()
        self.assertEqual(r["engine"], "dshiftgate:dshiftgate@1.0.0")
        self.assertTrue(r["draft"])
        self.assertEqual(r["commits"], 0)
        self.assertEqual(len(r["modalities"]), 3)
        self.assertEqual(r["adopted_from_birth"],
                         "wave 64 (ADR-0128)")

    def test_shift_through_gate(self):
        from dicomport import dateshift_report
        r = dateshift_report()
        self.assertTrue(r["sample_plan"]["interval_check"])
        self.assertTrue(r["sample_plan"]["covers_all_frames"])
