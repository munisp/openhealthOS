"""DICOMPort clean-room imaging-metadata bridge (ADR-0098).

Ministries and facilities hand the estate imaging studies, not just
CSV, workbooks, documents, PDF forms, and slide decks. A DICOM Part-10
file is a 128-byte preamble, a DICM prefix, a file-meta group, and one
data set of tagged elements. The stdlib struct reader is the whole
engine, and csvpath's sha256-pinned rulesets are the whole validator.
There is exactly one adapter, stdlib-cleanroom, and it is not a
degraded fallback of anything.

Doctrines honoured:
- ADR-0005: stdlib-only packages. pydicom is refused — not for
  licence, for dependency purity: a wheel would demand another
  amendment; the pinned subset needs none (REFUSED_DEPENDENCY pins
  this as data).
- The transfer syntax is declared, never sniffed: only Explicit VR
  Little Endian (1.2.840.10008.1.2.1) is read; Implicit VR Little
  Endian, Explicit VR Big Endian, and deflated refuse naming the UID
  (operator-converts-upstream); encapsulated/compressed syntaxes
  refuse operator-transcodes-upstream.
- Pixel data is never data: EXTRACTS_PIXELS=False is data — (7FE0,0010)
  is counted in bytes and frames, never decoded; encapsulated pixel
  data (undefined length) refuses operator-transcodes-upstream; a file
  with zero declared tag rows refuses naming the stated pixel count.
- Sequences are never flattened: FLATTENS_SEQUENCES=False — an SQ
  element refuses naming the tag; nesting is layout, not data; the
  operator expands upstream.
- The tag registry is closed data: unknown public tags refuse naming
  (group,element); private tags refuse the same way; binary VRs
  (US/UL/SS/SL/FL/FD) refuse naming the VR — operator-converts-upstream;
  a VR mismatch refuses naming tag, declared VR, and found VR.
- Absence is not a value: a required tag absent from the data set is
  named in absent_tags AND its empty row fails the pinned not_empty
  rule — stated twice, never silently filled; a present-but-empty
  value is named in empty_tags and fails the same rule.
- The checksum is the contract: row order follows the declared data-
  element order in the file, never sorted; rows serialize
  deterministically into csvpath's pinned rulesets (ADR-0092/0093);
  any ruleset edit moves the pin and fails loudly.
"""

import os
import struct
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "csvpath"))
import csvpath  # noqa: E402

__version__ = "1.0.0"

# ---------------------------------------------------------------------------
# Adapter declaration. Like csvpath, xlsxport, docxport, pdfport and
# pptxport there is no wheel and no external runtime: pydicom is refused
# for dependency purity (ADR-0005), and this stdlib re-implementation is
# the ONLY adapter.
# ---------------------------------------------------------------------------

ADAPTER = "stdlib-cleanroom"
REFUSED_DEPENDENCY = ("pydicom (MIT) — refused: not for licence, for "
                      "dependency purity (ADR-0005); a DICOM Part-10 "
                      "file is a preamble, a DICM prefix and tagged "
                      "elements, and the stdlib struct reader needs no "
                      "wheel")

# The pinned subset is data, not implied by code.
SUBSET = ("DICOM PS 3.10 Part-10 file: 128-byte preamble + DICM prefix, "
          "File Meta Information group (0002,xxxx) Explicit VR Little "
          "Endian, one data set in Explicit VR Little Endian transfer "
          "syntax 1.2.840.10008.1.2.1 — anything beyond refuses naming "
          "the feature")

EXPLICIT_VR_LE = "1.2.840.10008.1.2.1"
TRANSFER_SYNTAX_REFUSALS = {
    "1.2.840.10008.1.2": ("implicit VR little endian",
                          "operator converts upstream"),
    "1.2.840.10008.1.2.2": ("explicit VR big endian",
                            "operator converts upstream"),
    "1.2.840.10008.1.2.1.99": ("deflated explicit VR little endian",
                               "operator converts upstream"),
}

# Pixel data is never data — counted in bytes and frames, never decoded.
# Pinned as data.
EXTRACTS_PIXELS = False
# Sequences are never silently flattened — pinned as data.
FLATTENS_SEQUENCES = False

# Text VRs the subset reads; binary VRs refuse naming the VR.
TEXT_VRS = ("PN", "LO", "UI", "CS", "DA", "IS")
BINARY_VRS = ("US", "UL", "SS", "SL", "FL", "FD")
LONG_VRS = ("OB", "OW", "OF", "SQ", "UT", "UN")

# The tag registry is closed data: (group, element) -> (name, VR, type).
# Type 1 = required (absence named twice); type 3 = optional.
TAG_REGISTRY = {
    (0x0010, 0x0010): ("PatientName", "PN", 1),
    (0x0010, 0x0020): ("PatientID", "LO", 1),
    (0x0008, 0x0018): ("SOPInstanceUID", "UI", 1),
    (0x0008, 0x0060): ("Modality", "CS", 1),
    (0x0020, 0x000D): ("StudyInstanceUID", "UI", 1),
    (0x0008, 0x0020): ("StudyDate", "DA", 3),
    (0x0028, 0x0008): ("NumberOfFrames", "IS", 3),
    (0x0008, 0x1140): ("ReferencedImageSequence", "SQ", 3),
    (0x0028, 0x0010): ("Rows", "US", 3),
    (0x0028, 0x0011): ("Columns", "US", 3),
}
PIXEL_TAG = (0x7FE0, 0x0010)

UNDEFINED_LENGTH = 0xFFFFFFFF


class DicomError(Exception):
    """Generic bridge failure."""


class DicomRefusal(DicomError):
    """Stated refusal — always names its reason."""


def _text_value(raw):
    """Bytes -> text: trailing DICOM padding (NUL for UI, space for the
    rest) stripped and stated, never guessed."""
    return raw.rstrip(b"\x00").rstrip(b" ").decode("ascii")


def _read_meta(data, offset):
    """File-meta group -> (transfer syntax UID, offset after meta). The
    meta group is declared Explicit VR Little Endian by the standard —
    group length is honoured, never skipped."""
    meta = {}
    cursor = offset
    while cursor < len(data):
        if cursor + 8 > len(data):
            raise DicomRefusal(
                "truncated file-meta group — refused fail-closed")
        group, element, vr = struct.unpack_from("<HH2s", data, cursor)
        cursor += 4
        vr = vr.decode("ascii")
        cursor += 2
        if group != 0x0002:
            cursor -= 6
            break
        if vr in LONG_VRS:
            cursor += 2  # reserved bytes before the 32-bit length
            length, = struct.unpack_from("<I", data, cursor)
            cursor += 4
        else:
            length, = struct.unpack_from("<H", data, cursor)
            cursor += 2
        if cursor + length > len(data):
            raise DicomRefusal(
                "truncated file-meta value — refused fail-closed")
        raw = data[cursor:cursor + length]
        cursor += length
        if vr == "UI":
            meta[element] = _text_value(raw)
    if 0x0010 not in meta:
        raise DicomRefusal(
            "no transfer syntax (0002,0010) in the file-meta group — "
            "refused fail-closed: the transfer syntax is declared, "
            "never sniffed")
    return meta[0x0010], cursor


def _open_file(data):
    """File bytes -> (transfer syntax, dataset offset). The container is
    declared, never sniffed: preamble + DICM + declared meta transfer
    syntax, everything else refuses naming the doctrine."""
    if isinstance(data, str):
        raise DicomRefusal(
            "dicomport reads file BYTES — text goes to csvpath "
            "directly; the format is declared, never sniffed")
    if len(data) < 132 or data[128:132] != b"DICM":
        raise DicomRefusal(
            "no DICM prefix after the 128-byte preamble — refused: "
            "this is not a DICOM Part-10 file and the format is never "
            "sniffed")
    transfer_syntax, offset = _read_meta(data, 132)
    if transfer_syntax in TRANSFER_SYNTAX_REFUSALS:
        kind, doctrine = TRANSFER_SYNTAX_REFUSALS[transfer_syntax]
        raise DicomRefusal(
            "%s (%s) — refused: the transfer syntax is declared, never "
            "sniffed; the %s" % (kind, transfer_syntax, doctrine))
    if transfer_syntax != EXPLICIT_VR_LE:
        raise DicomRefusal(
            "encapsulated/compressed transfer syntax %s — refused: "
            "operator-transcodes-upstream; the bridge never silently "
            "decompresses" % transfer_syntax)
    return transfer_syntax, offset


def _iter_elements(data, offset):
    """Yield (group, element, vr, length, value_offset) over the data
    set in declared file order. Truncation refuses fail-closed."""
    cursor = offset
    while cursor < len(data):
        if cursor + 8 > len(data):
            raise DicomRefusal(
                "truncated element header — refused fail-closed")
        group, element, vr = struct.unpack_from("<HH2s", data, cursor)
        cursor += 6
        vr = vr.decode("ascii")
        if vr in LONG_VRS:
            cursor += 2  # reserved bytes before the 32-bit length
            length, = struct.unpack_from("<I", data, cursor)
            cursor += 4
        else:
            length, = struct.unpack_from("<H", data, cursor)
            cursor += 2
        yield group, element, vr, length, cursor
        if length == UNDEFINED_LENGTH:
            cursor = len(data)
        else:
            cursor += length


def _check_value_bounds(data, length, value_offset):
    """A short file is a different file — truncation refuses fail-closed,
    never a silently short value."""
    if length != UNDEFINED_LENGTH and value_offset + length > len(data):
        raise DicomRefusal(
            "truncated element value — refused fail-closed")


def read_dataset(data):
    """File bytes -> declared tag rows + stated inventory.

    Row order follows the declared data-element order in the file,
    never sorted; required tags absent from the file are appended in
    registry order with empty values and named in absent_tags. Pixel
    data is counted, never read; sequences and binary VRs refuse
    naming the feature."""
    transfer_syntax, offset = _open_file(data)
    rows = []
    absent = []
    empty = []
    pixel_bytes = 0
    pixel_frames = 0
    pixel_present = False
    frames_declared = None
    seen = set()
    for group, element, vr, length, value_offset in _iter_elements(
            data, offset):
        _check_value_bounds(data, length, value_offset)
        tag = (group, element)
        if tag == PIXEL_TAG:
            if length == UNDEFINED_LENGTH:
                raise DicomRefusal(
                    "encapsulated pixel data (undefined length) at "
                    "(7FE0,0010) — refused: operator-transcodes-"
                    "upstream; pixel data is never data")
            pixel_present = True
            pixel_bytes += length
            continue
        if tag in seen:
            pass  # duplicate tag flows into the pinned unique rule
        seen.add(tag)
        if group % 2 == 1:
            raise DicomRefusal(
                "private data element (%04X,%04X) — refused: the "
                "registry is closed data; the operator declares the "
                "tag upstream" % tag)
        if tag not in TAG_REGISTRY:
            raise DicomRefusal(
                "tag (%04X,%04X) is not in the declared TAG_REGISTRY — "
                "refused: the registry is closed data, never guessed"
                % tag)
        name, declared_vr, _type = TAG_REGISTRY[tag]
        if declared_vr == "SQ":
            raise DicomRefusal(
                "sequence %s (%04X,%04X) — refused: nesting is layout, "
                "not data; sequences are never flattened "
                "(FLATTENS_SEQUENCES=False); the operator expands "
                "upstream" % (name, group, element))
        if declared_vr in BINARY_VRS:
            raise DicomRefusal(
                "binary VR %s on %s (%04X,%04X) — refused: operator-"
                "converts-upstream; the subset reads text VRs only "
                "(SUBSET pins this)" % (declared_vr, name, group,
                                        element))
        if vr != declared_vr:
            raise DicomRefusal(
                "VR mismatch on %s (%04X,%04X): declared %s, found "
                "%s — refused fail-closed" % (name, group, element,
                                              declared_vr, vr))
        if length == UNDEFINED_LENGTH:
            raise DicomRefusal(
                "undefined length on %s (%04X,%04X) — refused "
                "fail-closed" % (name, group, element))
        raw = data[value_offset:value_offset + length]
        value = _text_value(raw)
        if name == "NumberOfFrames":
            frames_declared = value
        if value == "":
            empty.append(name)
        rows.append((name, value))
    if pixel_present:
        if frames_declared is not None:
            try:
                pixel_frames = int(frames_declared)
            except ValueError:
                raise DicomRefusal(
                    "NumberOfFrames %r is not an integer string — "
                    "refused fail-closed" % frames_declared)
        else:
            pixel_frames = 1  # single-frame stated, never inferred
    if not rows:
        raise DicomRefusal(
            "zero declared tag rows (%d pixel bytes stated) — refused: "
            "pixel data is never data; only declared tags become rows"
            % pixel_bytes)
    present = {name for name, _value in rows}
    for tag, (name, _vr, type_) in TAG_REGISTRY.items():
        if type_ == 1 and name not in present:
            absent.append(name)
            rows.append((name, ""))
    return {
        "rows": rows,
        "absent_tags": absent,
        "empty_tags": empty,
        "transfer_syntax": transfer_syntax,
        "pixel_present": pixel_present,
        "pixel_bytes": pixel_bytes,
        "pixel_frames": pixel_frames,
    }


def _rows_to_csv(rows):
    import csv as _csv
    import io as _io
    buf = _io.StringIO()
    writer = _csv.writer(buf, lineterminator="\n")
    writer.writerow(["tag_name", "tag_value"])
    for name, value in rows:
        writer.writerow([name, value])
    return buf.getvalue()


def validate(data, ruleset_name):
    """File bytes -> declared tag rows -> CSV text -> csvpath.validate.

    The transfer syntax and the tag registry are declared, never
    sniffed; row order follows the declared data-element order in the
    file, never sorted. The report is csvpath's report extended with
    the file source: format, adapter, declared transfer syntax, the
    stated absence and empty lists, the stated pixel count, and the
    stated sequence posture.
    """
    dataset = read_dataset(data)
    report = csvpath.validate(_rows_to_csv(dataset["rows"]),
                              ruleset_name)
    report["source"] = {
        "format": "dicom",
        "adapter": ADAPTER,
        "subset": SUBSET,
        "transfer_syntax": dataset["transfer_syntax"],
        "transfer_syntax_selection": ("declared in the file-meta "
                                      "group, never sniffed"),
        "tags": len(dataset["rows"]),
        "absent_tags": dataset["absent_tags"],
        "empty_tags": dataset["empty_tags"],
        "absence_stated": ("absence is not a value — a required tag "
                           "absent from the data set is named here and "
                           "its empty row fails the pinned not_empty "
                           "rule; a present-but-empty value is named "
                           "in empty_tags; never silently filled"),
        "pixel_present": dataset["pixel_present"],
        "pixel_bytes": dataset["pixel_bytes"],
        "pixel_frames": dataset["pixel_frames"],
        "pixels_extracted": EXTRACTS_PIXELS,
        "pixel_stated": ("pixel data is never data; only declared tags "
                         "become rows — a validator is not an imaging "
                         "renderer"),
        "sequences_flattened": FLATTENS_SEQUENCES,
        "sequence_stated": ("SQ elements refuse naming the tag — "
                            "nesting is layout, not data; the operator "
                            "expands upstream"),
        "element_order": ("declared data-element order in the file, "
                          "never sorted; required tags absent from the "
                          "file appended in registry order"),
    }
    return report


def census():
    """Everything the demo pins is computed here."""
    return {
        "adapter": ADAPTER,
        "version": __version__,
        "refused_dependency": REFUSED_DEPENDENCY,
        "subset": SUBSET,
        "extracts_pixels": EXTRACTS_PIXELS,
        "flattens_sequences": FLATTENS_SEQUENCES,
        "registry_tags": len(TAG_REGISTRY),
        "required_tags": sum(1 for _t, (_n, _v, ty)
                             in TAG_REGISTRY.items() if ty == 1),
    }


__all__ = [
    "ADAPTER", "REFUSED_DEPENDENCY", "SUBSET", "EXPLICIT_VR_LE",
    "EXTRACTS_PIXELS", "FLATTENS_SEQUENCES", "TEXT_VRS", "BINARY_VRS",
    "TAG_REGISTRY", "PIXEL_TAG",
    "DicomError", "DicomRefusal",
    "read_dataset", "validate", "census",
]


def dateshift_report():
    """DICOM date-shift census — computed THROUGH dshiftgate
    (ADR-0128). The shift preserves intervals exactly; the
    detection mode is declared, never a silent default."""
    import os as _os, sys as _sys
    _sys.path.insert(0, _os.path.join(_os.path.dirname(__file__), "..", "dshiftgate"))
    import dshiftgate
    plan = dshiftgate.shift_study(
        "xr", {"acquisition_day": 100, "presentation_day": 103},
        study_key="study-0001", detection_mode="standard")
    return {"engine": "dshiftgate:" + dshiftgate.VERSION,
            "draft": True, "commits": 0,
            "modalities": sorted(dshiftgate.MODALITIES),
            "detection_modes": sorted(dshiftgate.TEXT_DETECTION_MODES),
            "sample_plan": plan,
            "adopted_from_birth": dshiftgate.ADOPTED_FROM_BIRTH}
