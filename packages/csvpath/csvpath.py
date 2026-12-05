"""CSVPath clean-room validation port (ADR-0092).

CSV validation for bulk ingest — facility imports, claims batches, CHW
rosters — as a clean-room, stdlib-only re-implementation. The LGPL CSVPath
library is refused with a stated reason (ADR-0092): it is never embedded,
never wrapped, never linked. There is exactly one adapter, stdlib-cleanroom,
and it is not a degraded fallback of anything.

Doctrines honoured:
- ADR-0005: stdlib-only packages. The csv module is the whole engine;
  no wheel, no fallback adapter, no amendment needed.
- Fail-closed: unknown ruleset, unknown rule kind, undeclared encoding,
  header-contract mismatch — every one refuses and names its reason.
- Absence is not a value: an empty cell is a not_empty violation named
  by row and column, never silently coerced to zero or "N/A".
- No silent coercion: "1,450" is not an integer (thousands-separator
  coercion refused), "14/03/2026" is not a date (format-guessing refused),
  "45.0" is not an integer (truncation refused), " Name" is not the name
  column (header normalisation refused).
- The checksum is the contract: every ruleset is sha256-pinned and
  registered with inferlock as a "ruleset"-format artifact; any edit
  moves the pin and fails loudly.
- ADR-0071 / inferlock: the artifact registry is the only pinning rail.
- Adoption is census data, not a claim: the estate's existing CSV ingest
  sites are named with their adoption status — a stated remainder, never
  a hidden one.

1.1.0 (wave 29, ADR-0093) — the adoption wave:
- Three estate-owned rulesets added as registry data: graph-nodes and
  graph-edges (AGE bulk-load CSVs) and psp-settlement-csv-v1 (the
  platform reference settlement contract). Digests and inferlock
  artifacts derive from RULESETS, so the new pins are automatic — and
  any edit moves them.
- ADOPTION census flips: all 4 ingest sites adopted. The writers prove
  their own output before bytes reach disk; the settlement parser
  validates raw bytes before parsing — shape violations named, never an
  int() crash.

1.2.0 (wave 30, ADR-0094) — the workbook wave:
- The XLSX bridge (packages/xlsxport) validates rows through the pinned
  rulesets from birth: ADOPTION gains its 5th site, adopted from birth —
  a bridge that never parses without the pinned contract.

1.3.0 (wave 31, ADR-0095) — the document wave:
- The DOCX bridge (packages/docxport) validates table rows through the
  pinned rulesets from birth: ADOPTION gains its 6th site, adopted from
  birth. Prose is never data — only w:tbl rows become rows.

1.4.0 (wave 32, ADR-0096) — the PDF wave:
- The PDF bridge (packages/pdfport) validates AcroForm /Fields rows
  through the pinned acroform-fields-v1 ruleset from birth: ADOPTION
  gains its 7th site, adopted from birth. Prose is never data — only
  declared form fields become rows.

1.5.0 (wave 33, ADR-0097) — the presentation wave:
- The PPTX bridge (packages/pptxport) validates declared a:tbl table
  rows through the pinned slide-indicators-v1 ruleset from birth:
  ADOPTION gains its 8th site, adopted from birth. Prose is never
  data — only declared tables become rows, and merges are never
  flattened.

1.6.0 (wave 34, ADR-0098) — the imaging wave:
- The DICOM bridge (packages/dicomport) validates declared tag rows
  through the pinned dicom-tags-v1 ruleset from birth: ADOPTION gains
  its 9th site, adopted from birth. Pixel data is never data — only
  declared tags become rows, and sequences are never flattened.
1.7.0 (wave 35, ADR-0099) — the messaging wave:
- The HL7 v2 bridge (packages/hl7port) validates declared field rows
  through the pinned hl7-fields-v1 ruleset from birth: ADOPTION gains
  its 10th site, adopted from birth. Components are never exploded —
  only declared fields become rows, and batches are never split.
"""

import csv
import hashlib
import io
import json
import os
import re
import sys
from datetime import datetime

__version__ = "1.7.0"

# ---------------------------------------------------------------------------
# Adapter declaration. Unlike storageport/sketchport there is no wheel;
# unlike medgemma there is no external runtime. The LGPL CSVPath library is
# refused (ADR-0092) and this stdlib re-implementation is the ONLY adapter.
# ---------------------------------------------------------------------------

ADAPTER = "stdlib-cleanroom"
REFUSED_LIBRARY = "csvpath (LGPL) — refused: never embedded, never wrapped"

# ---------------------------------------------------------------------------
# Rule vocabulary as data. A ruleset may use only these kinds; anything
# else refuses fail-closed with the kind named. Closed, like every other
# registry vocabulary on this estate.
# ---------------------------------------------------------------------------

KINDS = (
    "present",    # the column exists in the header contract
    "not_empty",  # the cell is not empty — absence is not a value
    "integer",    # ^-?\d+$ — no thousands separators, no decimals
    "decimal",    # ^-?\d+(\.\d+)?$ — no thousands separators
    "date",       # ISO YYYY-MM-DD — no format guessing
    "datetime",   # ISO 8601 via datetime.fromisoformat
    "enum",       # value in params["values"] — allowed set is data
    "regex",      # full match against params["pattern"]
    "range",      # params["min"] <= numeric(value) <= params["max"]
    "unique",     # no duplicate values across the file
)

RE_INTEGER = re.compile(r"^-?\d+$")
RE_DECIMAL = re.compile(r"^-?\d+(\.\d+)?$")
RE_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
RE_SLASH_DATE = re.compile(r"^\d{1,2}/\d{1,2}/\d{4}$")

_PREVIEW = 40  # violations show a truncated preview, never the whole cell


class CsvError(Exception):
    """Generic port failure."""


class CsvRefusal(CsvError):
    """Stated refusal — always names its reason."""


def _canon(obj):
    return hashlib.sha256(
        json.dumps(obj, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()


def _preview(value):
    text = str(value)
    return text if len(text) <= _PREVIEW else text[:_PREVIEW] + "…"


# ---------------------------------------------------------------------------
# States as registry data. Enum values belong to a deployment, never to a
# code branch — Nigeria's 36 states + FCT are a registry entry, swappable
# by a deployment without touching code.
# ---------------------------------------------------------------------------

NG_STATES = (
    "Abia", "Adamawa", "Akwa Ibom", "Anambra", "Bauchi", "Bayelsa",
    "Benue", "Borno", "Cross River", "Delta", "Ebonyi", "Edo", "Ekiti",
    "Enugu", "Federal Capital Territory", "Gombe", "Imo", "Jigawa",
    "Kaduna", "Kano", "Katsina", "Kebbi", "Kogi", "Kwara", "Lagos",
    "Nasarawa", "Niger", "Ogun", "Ondo", "Osun", "Oyo", "Plateau",
    "Rivers", "Sokoto", "Taraba", "Yobe", "Zamfara",
)

SCHEMES = ("NHIA", "HMO")

# ---------------------------------------------------------------------------
# Rulesets as data. Each is versioned; the digest is computed from the data,
# so any edit moves the pin. allow_extra and delimiter are declared — never
# sniffed, never silently relaxed.
# ---------------------------------------------------------------------------

RULESETS = {
    "facility-import": {
        "version": "1.0.0",
        "description": "Facility registry bulk import",
        "delimiter": ",",
        "encoding": "utf-8",
        "allow_extra": False,
        "columns": [
            {"name": "facility_id", "kinds": [
                {"kind": "present"}, {"kind": "not_empty"},
                {"kind": "unique"}]},
            {"name": "name", "kinds": [
                {"kind": "present"}, {"kind": "not_empty"}]},
            {"name": "lga", "kinds": [
                {"kind": "present"}, {"kind": "not_empty"}]},
            {"name": "state", "kinds": [
                {"kind": "present"}, {"kind": "not_empty"},
                {"kind": "enum", "values": list(NG_STATES)}]},
            {"name": "latitude", "kinds": [
                {"kind": "present"}, {"kind": "not_empty"},
                {"kind": "decimal"},
                {"kind": "range", "min": -90.0, "max": 90.0}]},
            {"name": "longitude", "kinds": [
                {"kind": "present"}, {"kind": "not_empty"},
                {"kind": "decimal"},
                {"kind": "range", "min": -180.0, "max": 180.0}]},
            {"name": "beds", "kinds": [
                {"kind": "present"}, {"kind": "not_empty"},
                {"kind": "integer"},
                {"kind": "range", "min": 0, "max": 100000}]},
        ],
    },
    "claims-batch": {
        "version": "1.0.0",
        "description": "Claims batch ingest",
        "delimiter": ",",
        "encoding": "utf-8",
        "allow_extra": False,
        "columns": [
            {"name": "claim_id", "kinds": [
                {"kind": "present"}, {"kind": "not_empty"},
                {"kind": "unique"}]},
            {"name": "member_id", "kinds": [
                {"kind": "present"}, {"kind": "not_empty"}]},
            {"name": "scheme", "kinds": [
                {"kind": "present"}, {"kind": "not_empty"},
                {"kind": "enum", "values": list(SCHEMES)}]},
            {"name": "service_date", "kinds": [
                {"kind": "present"}, {"kind": "not_empty"},
                {"kind": "date"}]},
            {"name": "tariff_kobo", "kinds": [
                {"kind": "present"}, {"kind": "not_empty"},
                {"kind": "integer"},
                {"kind": "range", "min": 0, "max": 10 ** 12}]},
            {"name": "facility_id", "kinds": [
                {"kind": "present"}, {"kind": "not_empty"}]},
        ],
    },
    "chw-roster": {
        "version": "1.0.0",
        "description": "Community health worker roster import",
        "delimiter": ",",
        "encoding": "utf-8",
        "allow_extra": True,  # rosters often carry HR extras — stated
        "columns": [
            {"name": "chw_id", "kinds": [
                {"kind": "present"}, {"kind": "not_empty"},
                {"kind": "unique"}]},
            {"name": "full_name", "kinds": [
                {"kind": "present"}, {"kind": "not_empty"}]},
            {"name": "phone", "kinds": [
                {"kind": "present"}, {"kind": "not_empty"},
                {"kind": "regex", "pattern": r"^\d{7,15}$"}]},
            {"name": "lga", "kinds": [
                {"kind": "present"}, {"kind": "not_empty"}]},
            {"name": "state", "kinds": [
                {"kind": "present"}, {"kind": "not_empty"},
                {"kind": "enum", "values": list(NG_STATES)}]},
            {"name": "training_date", "kinds": [
                {"kind": "present"}, {"kind": "not_empty"},
                {"kind": "date"}]},
        ],
    },
    # --------------------------------------------------------- wave 29
    # Estate-owned rulesets (ADR-0093): the adoption wave. The estate's own
    # CSV contracts are registry data like every other ruleset — pinned,
    # inferlocked, and refusing drift loudly.
    "graph-nodes": {
        "version": "1.0.0",
        "description": "Graph bulk-load node CSV (AGE ingest)",
        "delimiter": ",",
        "encoding": "utf-8",
        "allow_extra": True,  # per-label properties vary — stated
        "columns": [
            {"name": "id", "kinds": [
                {"kind": "present"}, {"kind": "not_empty"}]},
            {"name": "label", "kinds": [
                {"kind": "present"}, {"kind": "not_empty"}]},
        ],
    },
    "graph-edges": {
        "version": "1.0.0",
        "description": "Graph bulk-load edge CSV (AGE ingest)",
        "delimiter": ",",
        "encoding": "utf-8",
        "allow_extra": True,  # per-type properties vary — stated
        "columns": [
            {"name": "type", "kinds": [
                {"kind": "present"}, {"kind": "not_empty"}]},
            {"name": "src", "kinds": [
                {"kind": "present"}, {"kind": "not_empty"}]},
            {"name": "dst", "kinds": [
                {"kind": "present"}, {"kind": "not_empty"}]},
        ],
    },
    "psp-settlement-csv-v1": {
        "version": "1.0.0",
        "description": "PSP settlement file — platform reference contract "
                       "(amounts already minor units)",
        "delimiter": ",",
        "encoding": "utf-8",
        "allow_extra": False,
        "columns": [
            {"name": "payer", "kinds": [
                {"kind": "present"}, {"kind": "not_empty"}]},
            {"name": "amount_minor", "kinds": [
                {"kind": "present"}, {"kind": "not_empty"},
                {"kind": "integer"},
                {"kind": "range", "min": 0, "max": 10 ** 15}]},
            {"name": "currency", "kinds": [
                {"kind": "present"}, {"kind": "not_empty"}]},
            {"name": "ref", "kinds": [
                {"kind": "present"}, {"kind": "not_empty"}]},
        ],
    },
    "acroform-fields-v1": {
        "version": "1.0.0",
        "description": "PDF AcroForm field pairs — ministry PDF forms "
                       "(field order follows the declared /Fields array, "
                       "never sorted)",
        "delimiter": ",",
        "encoding": "utf-8",
        "allow_extra": False,
        "columns": [
            {"name": "field_name", "kinds": [
                {"kind": "present"}, {"kind": "not_empty"},
                {"kind": "unique"},
                {"kind": "regex",
                 "pattern": r"^[A-Za-z][A-Za-z0-9_.\- ]*$"}]},
            {"name": "field_value", "kinds": [
                {"kind": "present"}, {"kind": "not_empty"}]},
        ],
    },
    "slide-indicators-v1": {
        "version": "1.0.0",
        "description": "PPTX slide indicator pairs — ministry reporting "
                       "decks (row order follows the declared a:tr "
                       "order, never sorted)",
        "delimiter": ",",
        "encoding": "utf-8",
        "allow_extra": False,
        "columns": [
            {"name": "indicator_name", "kinds": [
                {"kind": "present"}, {"kind": "not_empty"},
                {"kind": "unique"},
                {"kind": "regex",
                 "pattern": r"^[A-Za-z][A-Za-z0-9_.\-() ]*$"}]},
            {"name": "indicator_value", "kinds": [
                {"kind": "present"}, {"kind": "not_empty"}]},
        ],
    },
    "dicom-tags-v1": {
        "version": "1.0.0",
        "description": "DICOM tag pairs — imaging metadata ingest "
                       "(row order follows the declared data-element "
                       "order in the file, never sorted)",
        "delimiter": ",",
        "encoding": "utf-8",
        "allow_extra": False,
        "columns": [
            {"name": "tag_name", "kinds": [
                {"kind": "present"}, {"kind": "not_empty"},
                {"kind": "unique"},
                {"kind": "regex",
                 "pattern": r"^[A-Za-z][A-Za-z0-9_.\-() ]*$"}]},
            {"name": "tag_value", "kinds": [
                {"kind": "present"}, {"kind": "not_empty"}]},
        ],
    },
    "hl7-fields-v1": {
        "version": "1.0.0",
        "description": "HL7 v2.x field pairs — clinical messaging "
                       "ingest (row order follows the wire order, "
                       "never sorted; repetitions are legal — no "
                       "unique rule, duplicates are the shape of the "
                       "wire)",
        "delimiter": ",",
        "encoding": "utf-8",
        "allow_extra": False,
        "columns": [
            {"name": "field_name", "kinds": [
                {"kind": "present"}, {"kind": "not_empty"},
                {"kind": "regex", "pattern": r"^[A-Z0-9]{3}-[0-9]+$"}]},
            {"name": "field_value", "kinds": [
                {"kind": "present"}, {"kind": "not_empty"}]},
        ],
    },
}

# Digests computed from data — an edit moves the pin and fails loudly.
RULESET_DIGESTS = {
    name: _canon(dict(ruleset, name=name)) for name, ruleset in RULESETS.items()
}

ARTIFACTS = {
    name: {
        "model_id": "csvpath-ruleset-%s" % name,
        "version": ruleset["version"],
        "fmt": "ruleset",
        "sha256": RULESET_DIGESTS[name],
        "size_bytes": len(json.dumps(
            dict(ruleset, name=name), sort_keys=True, separators=(",", ":")
        )),
        "licence_class": "compose-only",
        "evidence_ref": "clean-room ruleset registry — ADR-0092",
    }
    for name, ruleset in RULESETS.items()
}

# ---------------------------------------------------------------------------
# Adoption census as data. The estate's existing CSV ingest sites are named
# with their adoption status and the seam they adopted through. Wave 28
# recorded zero adopted as a stated remainder; wave 29 (ADR-0093) closes it —
# a seam unadopted by its own estate is decoration, and adoption is census
# data, never a claim.
# ---------------------------------------------------------------------------

ADOPTION = {
    "sites": [
        {"path": "packages/graphspike/lakefeed_bridge.py",
         "adopted": True,
         "via": "write_csvs validates every emitted node/edge CSV against "
                "the pinned graph-nodes/graph-edges rulesets before bytes "
                "reach disk — the writer proves its own output"},
        {"path": "packages/graphspike/synthdata.py",
         "adopted": True,
         "via": "to_csvs validates the golden dataset's CSVs before "
                "returning — a golden dataset that fails its own contract "
                "refuses loudly"},
        {"path": "packages/graphspike/test_bridge_fallback.py",
         "adopted": True,
         "via": "the IO test re-reads written CSVs and demands a pass "
                "verdict; a tampered CSV fails with named violations"},
        {"path": "packages/travelpass/vhpsp.py",
         "adopted": True,
         "via": "_parse_csv_v1 validates raw settlement bytes against the "
                "pinned psp-settlement-csv-v1 ruleset before parsing — "
                "violations named, never an int() crash"},
        {"path": "packages/xlsxport/xlsxport.py",
         "adopted": True,
         "via": "rows validate through csvpath rulesets from birth — the "
                "bridge never parses without the pinned contract"},
        {"path": "packages/docxport/docxport.py",
         "adopted": True,
         "via": "table rows validate through csvpath rulesets from "
                "birth — the bridge never parses without the pinned "
                "contract, and prose is never data"},
        {"path": "packages/pdfport/pdfport.py",
         "adopted": True,
         "via": "AcroForm /Fields rows validate through csvpath "
                "rulesets from birth — the bridge never parses without "
                "the pinned contract, and prose is never data"},
        {"path": "packages/pptxport/pptxport.py",
         "adopted": True,
         "via": "declared a:tbl table rows validate through csvpath "
                "rulesets from birth — the bridge never parses without "
                "the pinned contract, prose is never data, and merges "
                "are never flattened"},
        {"path": "packages/dicomport/dicomport.py",
         "adopted": True,
         "via": "declared tag rows validate through csvpath rulesets "
                "from birth — the bridge never parses without the "
                "pinned contract, pixel data is never data, and "
                "sequences are never flattened"},
        {"path": "packages/hl7port/hl7port.py",
         "adopted": True,
         "via": "declared field rows validate through csvpath rulesets "
                "from birth — the bridge never parses without the "
                "pinned contract, components are never exploded, and "
                "batches are never split"},
    ],
    "adopted_count": 10,
    "remainder": (
        "stated — zero remain; all 10 sites adopted (4 closed in wave "
        "29, 6 adopted from birth in waves 30, 31, 32, 33, 34 and 35, "
        "ADR-0094/ADR-0095/ADR-0096/ADR-0097/ADR-0098/ADR-0099); new "
        "CSV ingest sites enter this census by name"
    ),
}


def get_ruleset(name):
    if name not in RULESETS:
        raise CsvRefusal(
            "unknown ruleset %r — refused: registry is closed data, not a "
            "code path" % name
        )
    return RULESETS[name]


def _check_kinds(ruleset, name):
    for column in ruleset["columns"]:
        for rule in column["kinds"]:
            if rule["kind"] not in KINDS:
                raise CsvRefusal(
                    "unknown rule kind %r in ruleset %r — refused "
                    "fail-closed: KINDS is a closed vocabulary"
                    % (rule["kind"], name)
                )


def _decode(data, declared):
    """Decode with the declared encoding. BOM handled and stated; any other
    encoding is a stated refusal — the operator converts upstream. Never a
    guess."""
    if isinstance(data, str):
        return data, False
    if data.startswith(b"\xff\xfe") or data.startswith(b"\xfe\xff"):
        raise CsvRefusal(
            "utf-16 BOM detected — refused: declared encoding is %s and "
            "encoding is never guessed; the operator converts upstream"
            % declared
        )
    bom = data.startswith(b"\xef\xbb\xbf")
    try:
        text = data.decode("utf-8-sig" if bom else declared)
    except UnicodeDecodeError as exc:
        raise CsvRefusal(
            "decode failure at byte %d — refused: declared encoding is %s "
            "and encoding is never guessed; the operator converts upstream"
            % (exc.start, declared)
        )
    return text, bom


def _violation(row, column, rule, value, reason):
    return {
        "row": row,
        "column": column,
        "rule": rule,
        "value_preview": _preview(value),
        "reason": reason,
    }


def _apply_rule(rule, value, row, col_name, seen):
    kind = rule["kind"]
    if kind == "not_empty":
        if value == "":
            return _violation(row, col_name, kind, value,
                              "absence is not a value — empty cell")
        return None
    if value == "":
        return None  # absence already ruled by not_empty; never double-flag
    if kind == "integer":
        if not RE_INTEGER.match(value):
            if re.match(r"^-?\d{1,3}(,\d{3})+$", value):
                return _violation(row, col_name, kind, value,
                                  "thousands-separator coercion refused")
            if RE_DECIMAL.match(value):
                return _violation(row, col_name, kind, value,
                                  "silent truncation refused — not an "
                                  "integer")
            return _violation(row, col_name, kind, value,
                              "not an integer")
        return None
    if kind == "decimal":
        if not RE_DECIMAL.match(value):
            if re.match(r"^-?\d{1,3}(,\d{3})+(\.\d+)?$", value):
                return _violation(row, col_name, kind, value,
                                  "thousands-separator coercion refused")
            return _violation(row, col_name, kind, value,
                              "not a decimal")
        return None
    if kind == "date":
        if not RE_DATE.match(value):
            if RE_SLASH_DATE.match(value):
                return _violation(row, col_name, kind, value,
                                  "date-format guessing refused — ISO "
                                  "YYYY-MM-DD required")
            return _violation(row, col_name, kind, value,
                              "not ISO YYYY-MM-DD")
        try:
            datetime.strptime(value, "%Y-%m-%d")
        except ValueError:
            return _violation(row, col_name, kind, value,
                              "calendar-invalid date")
        return None
    if kind == "datetime":
        try:
            datetime.fromisoformat(value)
        except ValueError:
            return _violation(row, col_name, kind, value,
                              "not ISO 8601 datetime")
        return None
    if kind == "enum":
        if value not in rule["values"]:
            return _violation(row, col_name, kind, value,
                              "not in enum (%d allowed values are registry "
                              "data)" % len(rule["values"]))
        return None
    if kind == "regex":
        if not re.match(rule["pattern"], value):
            return _violation(row, col_name, kind, value,
                              "does not match pattern %r" % rule["pattern"])
        return None
    if kind == "range":
        if not RE_DECIMAL.match(value):
            return _violation(row, col_name, kind, value,
                              "range rule over non-numeric value")
        number = float(value)
        if not (rule["min"] <= number <= rule["max"]):
            return _violation(row, col_name, kind, value,
                              "outside range [%s, %s]"
                              % (rule["min"], rule["max"]))
        return None
    if kind == "unique":
        if value in seen:
            return _violation(row, col_name, kind, value,
                              "duplicate — first seen at row %d"
                              % seen[value])
        seen[value] = row
        return None
    # present is header-stage; unreachable here because _check_kinds is
    # fail-closed, but a rule that reaches here unhandled is a defect.
    raise CsvRefusal("rule kind %r reached the cell stage unhandled — "
                     "refused fail-closed" % kind)


def validate(data, ruleset_name):
    """Validate CSV text or bytes against a registered ruleset.

    Returns a deterministic report dict — a pure function of the input and
    the ruleset, no clock, no randomness. Verdict pass/fail; violations name
    row, column, rule, and reason; previews truncated, never whole cells.
    """
    ruleset = get_ruleset(ruleset_name)
    _check_kinds(ruleset, ruleset_name)
    text, bom = _decode(data, ruleset["encoding"])
    reader = csv.reader(io.StringIO(text), delimiter=ruleset["delimiter"])
    rows = list(reader)
    header = rows[0] if rows else []
    blank_rows = sum(1 for r in rows[1:] if not r or all(c == "" for c in r))
    data_rows = [r for r in rows[1:] if r and any(c != "" for c in r)]

    violations = []
    columns = ruleset["columns"]
    required = [c["name"] for c in columns
                if any(rule["kind"] == "present" for rule in c["kinds"])]
    missing = [c for c in required if c not in header]
    extras = [h for h in header if h not in [c["name"] for c in columns]]
    extra_allowed = ruleset["allow_extra"]
    duplicates = sorted({h for h in header if header.count(h) > 1})

    for name in missing:
        violations.append(_violation(
            0, name, "present", "",
            "required column absent from header — header contract"))
    if extras and not extra_allowed:
        for name in extras:
            violations.append(_violation(
                0, name, "header-contract", "",
                "extra column refused — allow_extra is false (no silent "
                "header normalisation)"))
    for name in duplicates:
        violations.append(_violation(
            0, name, "header-contract", "",
            "duplicate header name refused"))

    checks = {c["name"]: len([r for r in c["kinds"]
                              if r["kind"] != "present"]) for c in columns}
    seen = {c["name"]: {} for c in columns}

    if not missing:
        col_index = {h: i for i, h in enumerate(header)}
        for offset, row in enumerate(data_rows, start=2):
            if len(row) != len(header):
                violations.append(_violation(
                    offset, "(row)", "width", ",".join(row),
                    "row width %d != header width %d — a shifted row is "
                    "a different row; cell checks skipped, repair width "
                    "first" % (len(row), len(header))))
                continue
            for column in columns:
                name = column["name"]
                idx = col_index[name]
                value = row[idx] if idx < len(row) else ""
                for rule in column["kinds"]:
                    if rule["kind"] == "present":
                        continue
                    found = _apply_rule(rule, value, offset, name,
                                        seen[name])
                    if found is not None:
                        violations.append(found)

    verdict = "pass" if not violations else "fail"
    return {
        "verdict": verdict,
        "ruleset": {
            "name": ruleset_name,
            "version": ruleset["version"],
            "sha256": RULESET_DIGESTS[ruleset_name],
        },
        "rows": len(data_rows),
        "blank_rows": blank_rows,
        "encoding": {
            "declared": ruleset["encoding"],
            "bom": bom,
            "stated": "utf-8 BOM accepted and stated"
                      if bom else "declared encoding, no BOM",
        },
        "delimiter": ruleset["delimiter"],
        "header": {
            "required_ok": not missing,
            "missing": missing,
            "extra": extras,
            "extra_allowed": extra_allowed,
            "duplicates": duplicates,
        },
        "checks": checks,
        "violations": violations,
        "violation_count": len(violations),
    }


def validate_digest(report):
    """Canonical digest of a report — determinism is provable."""
    return _canon(report)


def register_artifacts(registry):
    """Register every ruleset with inferlock as a sha256-pinned artifact in
    the closed 'ruleset' format class. The checksum is the contract."""
    return [
        registry.register(
            artifact["model_id"],
            version=artifact["version"],
            fmt=artifact["fmt"],
            sha256=artifact["sha256"],
            size_bytes=artifact["size_bytes"],
            licence_class=artifact["licence_class"],
            evidence_ref=artifact["evidence_ref"],
        )
        for artifact in ARTIFACTS.values()
    ]


def census():
    """Everything the demo pins is computed here."""
    return {
        "adapter": ADAPTER,
        "version": __version__,
        "refused_library": REFUSED_LIBRARY,
        "kinds": list(KINDS),
        "kind_count": len(KINDS),
        "rulesets": sorted(RULESETS.keys()),
        "ruleset_count": len(RULESETS),
        "digests": {name: digest[:16]
                    for name, digest in RULESET_DIGESTS.items()},
        "states_count": len(NG_STATES),
        "adoption": {
            "sites": [dict(site) for site in ADOPTION["sites"]],
            "adopted_count": ADOPTION["adopted_count"],
            "remainder": ADOPTION["remainder"],
        },
    }


__all__ = [
    "ADAPTER", "REFUSED_LIBRARY", "KINDS", "NG_STATES", "SCHEMES",
    "RULESETS", "RULESET_DIGESTS", "ARTIFACTS", "ADOPTION",
    "CsvError", "CsvRefusal",
    "get_ruleset", "validate", "validate_digest", "register_artifacts",
    "census",
]
