"""HL7v2Port clean-room messaging bridge (ADR-0099).

Reads a declared HL7 v2.x pipe-delimited message and emits pinned
field rows that validate through csvpath's closed contract
(hl7-fields-v1).  Everything the bridge believes is data in this
module; nothing is sniffed from a library and nothing is heurised.

Refusals are fail-closed and named:
- v2.xml payloads refuse (operator converts upstream).
- MLLP-framed messages refuse (operator unwraps upstream) — the
  bridge never silently strips transport framing.
- HL7 batch envelopes (FHS/BHS/BTS/FTS) refuse (operator splits
  upstream) — the bridge reads one message, never a batch.
- Bare-LF segment endings refuse (operator normalises upstream) —
  v2.x segments are carriage-return separated.
- Messages whose first segment is not MSH refuse — the format is
  declared, never sniffed.
- Field separators other than "|" refuse — the pinned subset reads
  the pipe; another declared separator is a conversion, upstream.
- Encoding characters other than "^~\\&" refuse — the subset pins
  the encoding characters.
- Segments outside SEGMENT_REGISTRY refuse (Z-segments included) —
  the operator registers the segment upstream.
- Message types outside MESSAGE_REGISTRY refuse — the operator
  registers the type upstream.
- A required segment absent from a registered message type refuses —
  structural absence is a refusal, never an empty stub.

Absence is not a value (field level): a required field that is
absent or empty is named in absent_fields/empty_fields AND its row
fails the pinned not_empty rule — the absence is stated twice.
Components are never exploded: a field value carries ^, ~ and &
verbatim; the bridge is a validator, not a terminology service.
Repetitions are legal data: repeated segments become repeated rows
in wire order, never sorted, never deduplicated.
"""

import csv
import io
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..",
                                "csvpath"))
import csvpath  # noqa: E402

__version__ = "1.0.0"

ADAPTER = "stdlib-cleanroom"
REFUSED_DEPENDENCY = ("hl7 (BSD) — refused: not for licence, for "
                      "dependency purity (ADR-0005); a v2.x "
                      "pipe-delimited message is MSH-1-separated "
                      "fields between carriage returns, and "
                      "str.split is the whole engine")

SUBSET = ("HL7 v2.x pipe-delimited message: MSH first segment, "
          "field separator declared by MSH-1, encoding characters "
          "declared by MSH-2, segments carriage-return separated, "
          "message type declared in MSH-9 — anything beyond refuses "
          "naming the feature")

COMPONENTS_EXPLODED = False   # pinned as data
MLLP_UNWRAPPED = False        # pinned as data
BATCHES_SPLIT = False         # pinned as data

EXPECTED_ENCODING_CHARS = "^~\\&"
BATCH_SEGMENT_IDS = ("FHS", "BHS", "BTS", "FTS")

# Message registry — closed data.  Message type -> descriptor.
MESSAGE_REGISTRY = {
    "ADT^A01": {"description": "admit / visit notification",
                "required_segments": ("MSH", "EVN", "PID", "PV1")},
    "ADT^A03": {"description": "discharge / end visit",
                "required_segments": ("MSH", "EVN", "PID", "PV1")},
    "ADT^A08": {"description": "update patient information",
                "required_segments": ("MSH", "EVN", "PID", "PV1")},
    "ORU^R01": {"description": "unsolicited observation result",
                "required_segments": ("MSH", "PID", "OBR", "OBX")},
}

# Segment registry — closed data.  Segment id -> description.
SEGMENT_REGISTRY = {
    "MSH": "message header",
    "EVN": "event type",
    "PID": "patient identification",
    "PV1": "patient visit",
    "OBR": "observation request",
    "OBX": "observation / result",
}

# Field registry — closed data.  (segment, index) -> (name, type).
# Type 1 = required (absence is named twice); type 3 = optional.
FIELD_REGISTRY = {
    ("MSH", 9): ("MessageType", 1),
    ("MSH", 10): ("MessageControlID", 1),
    ("MSH", 12): ("VersionID", 1),
    ("EVN", 1): ("EventTypeCode", 3),
    ("PID", 3): ("PatientIdentifierList", 1),
    ("PID", 5): ("PatientName", 1),
    ("PV1", 2): ("PatientClass", 3),
    ("OBR", 4): ("UniversalServiceIdentifier", 3),
    ("OBX", 3): ("ObservationIdentifier", 3),
    ("OBX", 5): ("ObservationValue", 3),
}


class Hl7Error(Exception):
    """Base error for the bridge."""


class Hl7Refusal(Hl7Error):
    """The message cannot be read under the pinned subset."""


def _open_message(data):
    """Return the message text, refusing anything outside the subset."""
    if isinstance(data, bytes):
        try:
            text = data.decode("utf-8")
        except UnicodeDecodeError as exc:
            raise Hl7Refusal(
                "decode failure at byte %d — refused: the operator "
                "transcodes upstream; the bridge reads UTF-8 message "
                "text only" % exc.start)
    elif isinstance(data, str):
        text = data
    else:
        raise Hl7Refusal(
            "hl7port reads message text or bytes — refused "
            "fail-closed: unexpected payload type %s"
            % type(data).__name__)
    if text.startswith("\x0b"):
        raise Hl7Refusal(
            "MLLP framing (0x0B … 0x1C 0x0D) detected — refused: the "
            "operator unwraps upstream; the bridge never silently "
            "strips transport framing")
    if text.lstrip().startswith("<"):
        raise Hl7Refusal(
            "v2.xml payload detected — refused: the operator converts "
            "upstream; the pinned subset reads pipe-delimited v2.x "
            "only")
    if "\r" not in text and "\n" in text:
        raise Hl7Refusal(
            "bare LF segment endings detected — refused: the operator "
            "normalises upstream; v2.x segments are carriage-return "
            "separated (SUBSET pins this)")
    return text


def _split_segments(text):
    """Split on carriage returns; interior empty segments refuse."""
    segments = text.split("\r")
    if segments and segments[-1] == "":
        segments.pop()  # trailing terminator is the wire ending
    for position, segment in enumerate(segments):
        if segment == "":
            raise Hl7Refusal(
                "empty segment at position %d — refused fail-closed: "
                "an empty segment is a different message, never "
                "silently skipped" % position)
    return segments


def _field(parts, segment_id, index):
    """Return (present, value) for a 1-based field index."""
    if segment_id == "MSH":
        # MSH-1 is the separator itself; MSH-n == parts[n-1].
        if index - 1 < len(parts):
            return True, parts[index - 1]
        return False, ""
    if index < len(parts):
        return True, parts[index]
    return False, ""


def read_message(data):
    """Read one pinned-subset message into declared field rows.

    Returns a dict of rows, declared metadata and absence /
    emptiness / repetition statements.  Raises Hl7Refusal on
    anything outside the pinned subset.
    """
    text = _open_message(data)
    segments = _split_segments(text)
    first = segments[0]
    if first[:3] in BATCH_SEGMENT_IDS:
        raise Hl7Refusal(
            "HL7 batch envelope (%s) detected — refused: the operator "
            "splits upstream; the bridge reads one message, never "
            "silently splits a batch" % first[:3])
    if not first.startswith("MSH"):
        raise Hl7Refusal(
            "first segment is %r, not MSH — refused: the format is "
            "declared, never sniffed" % first[:3])
    if len(first) < 4 or first[3] != "|":
        raise Hl7Refusal(
            "field separator %r declared by MSH-1 is not \"|\" — "
            "refused: the operator converts upstream; the pinned "
            "subset reads the pipe separator"
            % (first[3] if len(first) > 3 else ""))

    parsed = []
    for segment in segments:
        parts = segment.split("|")
        segment_id = parts[0]
        if segment_id in BATCH_SEGMENT_IDS:
            raise Hl7Refusal(
                "HL7 batch envelope (%s) detected — refused: the "
                "operator splits upstream; the bridge reads one "
                "message, never silently splits a batch" % segment_id)
        if segment_id not in SEGMENT_REGISTRY:
            raise Hl7Refusal(
                "segment %r is not in the declared SEGMENT_REGISTRY — "
                "refused: the registry is closed data; the operator "
                "registers the segment upstream (candidates: %s)"
                % (segment_id, ", ".join(sorted(SEGMENT_REGISTRY))))
        parsed.append((segment_id, parts))

    msh_parts = parsed[0][1]
    if msh_parts[1] != EXPECTED_ENCODING_CHARS:
        raise Hl7Refusal(
            "encoding characters %r declared by MSH-2 are not %r — "
            "refused: the pinned subset reads %r only"
            % (msh_parts[1], EXPECTED_ENCODING_CHARS,
               EXPECTED_ENCODING_CHARS))
    message_type = msh_parts[8] if len(msh_parts) > 8 else ""
    if message_type == "":
        raise Hl7Refusal(
            "MSH-9 is absent or empty — refused fail-closed: the "
            "message type is declared, never sniffed")
    if message_type not in MESSAGE_REGISTRY:
        raise Hl7Refusal(
            "message type %r is not in the declared MESSAGE_REGISTRY "
            "— refused: the registry is closed data; the operator "
            "registers the type upstream (candidates: %s)"
            % (message_type, ", ".join(sorted(MESSAGE_REGISTRY))))

    present_ids = [segment_id for segment_id, _ in parsed]
    for required in MESSAGE_REGISTRY[message_type]["required_segments"]:
        if required not in present_ids:
            raise Hl7Refusal(
                "required segment %s absent from %s message — refused "
                "fail-closed: structural absence is a refusal, never "
                "an empty stub" % (required, message_type))

    rows = []
    seen_rows = set()
    empty_fields = []
    registered_fields = 0
    undeclared_fields = 0
    repetitions = 0
    present_keys = set()
    for segment_id, parts in parsed:
        # MSH carries the separator as field 1, so its field count is
        # len(parts); other segments carry field n at parts[n].
        width = len(parts) if segment_id == "MSH" else len(parts) - 1
        declared = [index for (seg, index) in FIELD_REGISTRY
                    if seg == segment_id]
        for index in sorted(declared):
            present, value = _field(parts, segment_id, index)
            if not present:
                continue
            key = "%s-%d" % (segment_id, index)
            present_keys.add((segment_id, index))
            rows.append((key, value))
            registered_fields += 1
            if key in seen_rows:
                repetitions += 1
            seen_rows.add(key)
            if value == "":
                empty_fields.append(key)
        undeclared_fields += width - len(declared)

    absent_fields = []
    for (segment_id, index), (_name, field_type) in \
            FIELD_REGISTRY.items():
        if field_type == 1 and (segment_id, index) not in present_keys:
            absent_fields.append("%s-%d" % (segment_id, index))
            rows.append(("%s-%d" % (segment_id, index), ""))

    return {
        "rows": rows,
        "message_type": message_type,
        "message_description":
            MESSAGE_REGISTRY[message_type]["description"],
        "version": msh_parts[11] if len(msh_parts) > 11 else "",
        "control_id": msh_parts[9] if len(msh_parts) > 9 else "",
        "segments": len(segments),
        "registered_fields": registered_fields,
        "undeclared_fields": undeclared_fields,
        "absent_fields": absent_fields,
        "empty_fields": empty_fields,
        "repetitions": repetitions,
    }


def _rows_to_csv(rows):
    """Render declared field rows as pinned csvpath rows."""
    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator="\n")
    writer.writerow(["field_name", "field_value"])
    for key, value in rows:
        writer.writerow([key, value])
    return buf.getvalue()


def validate(data, ruleset_name):
    """Validate a message through the pinned csvpath contract."""
    message = read_message(data)
    report = csvpath.validate(_rows_to_csv(message["rows"]),
                              ruleset_name)
    report["source"] = {
        "format": "hl7v2-pipe",
        "adapter": ADAPTER,
        "subset": SUBSET,
        "message_type": message["message_type"],
        "message_type_selection": "declared in MSH-9, never sniffed",
        "message_description": message["message_description"],
        "version": message["version"],
        "control_id": message["control_id"],
        "segments": message["segments"],
        "fields": len(message["rows"]),
        "registered_fields": message["registered_fields"],
        "undeclared_fields": message["undeclared_fields"],
        "undeclared_stated": ("the field registry is closed data — "
                              "only declared (segment, field) pairs "
                              "become rows; undeclared fields are "
                              "counted, never silently rowed"),
        "absent_fields": message["absent_fields"],
        "empty_fields": message["empty_fields"],
        "absence_stated": ("absence is not a value — a required field "
                           "absent or empty is named in "
                           "absent_fields/empty_fields AND fails the "
                           "pinned not_empty rule"),
        "repetitions": message["repetitions"],
        "repetitions_stated": ("repetitions are legal data — repeated "
                               "segments become repeated rows in wire "
                               "order, never sorted, never "
                               "deduplicated"),
        "components_exploded": COMPONENTS_EXPLODED,
        "components_stated": ("components and repetitions inside a "
                              "field (^, ~, &) pass through verbatim "
                              "— a validator is not a terminology "
                              "service"),
        "mllp_unwrapped": MLLP_UNWRAPPED,
        "batches_split": BATCHES_SPLIT,
        "field_order": ("wire order, never sorted; required fields "
                        "absent appended in registry order"),
    }
    return report


def census():
    """Return the registry census — everything the demo pins."""
    return {
        "adapter": ADAPTER,
        "version": __version__,
        "refused_dependency": REFUSED_DEPENDENCY,
        "subset": SUBSET,
        "components_exploded": COMPONENTS_EXPLODED,
        "mllp_unwrapped": MLLP_UNWRAPPED,
        "batches_split": BATCHES_SPLIT,
        "message_types": len(MESSAGE_REGISTRY),
        "segments": len(SEGMENT_REGISTRY),
        "registry_fields": len(FIELD_REGISTRY),
        "required_fields": sum(1 for (_key, (_name, field_type))
                               in FIELD_REGISTRY.items()
                               if field_type == 1),
    }
