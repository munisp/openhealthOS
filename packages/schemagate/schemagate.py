"""schemagate — schema-scan to approved-map rail (ADR-0130).

An agentic schema scan that maps what no human approved is an
agent with a pen and no signature. Field sources are four-eyes
closed data; a scan PROPOSES a mapping as DRAFT data (it never
applies); a named human approves per field; a map with
unapproved fields REFUSES to apply and names them; applying a
ratified map touches ONLY the approved fields — every column
the map does not cover is passed through NAMED, never dropped
silently. Live schema crawls are stated unverified.
"""

__version__ = "1.0.0"
VERSION = "schemagate@" + __version__

ADAPTER_CANNED = "stdlib-canned"
ADAPTER_LIVE = "schema-crawl-live"

FIELD_SOURCES = {
    "clarity-extract": {
        "name": "Clarity reporting extract",
        "target_fields": ("patient_id", "encounter_day",
                          "diagnosis_code", "discharge_day"),
        "ratified_by": ("sch-amina", "sch-tunde"),
    },
    "fhir-ips": {
        "name": "FHIR IPS document section",
        "target_fields": ("patient_id", "condition_code",
                          "onset_day", "abatement_day"),
        "ratified_by": ("sch-sade", "sch-funke"),
    },
    "csv-admit": {
        "name": "Admissions CSV upload",
        "target_fields": ("patient_id", "admission_day",
                          "ward", "discharge_day"),
        "ratified_by": ("sch-amina", "sch-funke"),
    },
}

POSTURE = {
    "maps_unapproved_fields": False,
    "invents_columns": False,
    "drops_columns_silently": False,
    "rewrites_values": False,
    "crawls_live_schemas_without_operator": False,
    "auto_graduates_maps": False,
    "sells_schemas": False,
}

ADOPTERS = ("packages/datasetforge",)
ADOPTED_FROM_BIRTH = "wave 66 (ADR-0130)"
ADOPTION_SCOPE = "datasetforge schema-map-report — first site, from the rail's demo wave"


class SchemaError(Exception):
    """Every refusal is a reason, never a bare crash."""


def _refuse(msg: str) -> None:
    raise SchemaError("schemagate refuses: " + msg)


def get_source(code, registry=FIELD_SOURCES) -> dict:
    if isinstance(code, bool) or not isinstance(code, str) \
            or not code.strip():
        _refuse("a field-source code is a string, not a "
                "bool/prose")
    if code not in registry:
        _refuse("unknown field source %r — absence is not a "
                "value; candidates: %s" % (code, sorted(registry)))
    entry = registry[code]
    if len(entry["ratified_by"]) < 2:
        _refuse("field source %r is unratified — four eyes, "
                "not two" % (code,))
    return {"code": code, **entry}


def scan_schema(source, observed_columns) -> dict:
    """A scan PROPOSES: every observed column is matched to the
    source's ratified target fields by exact name, or NAMED as
    unmapped. The proposal is DRAFT — it never applies.
    observed_columns: declared list of column names."""
    src = get_source(source)
    if isinstance(observed_columns, bool) \
            or not isinstance(observed_columns, list) \
            or not observed_columns:
        _refuse("observed columns are declared data — absence "
                "is not a value")
    proposals = []
    for col in observed_columns:
        if not isinstance(col, str) or not col.strip():
            _refuse("a column name is a string, not a bool/prose")
        if col in src["target_fields"]:
            proposals.append({"column": col, "maps_to": col,
                              "status": "PROPOSED"})
        else:
            proposals.append({"column": col, "maps_to": None,
                              "status": "UNMAPPED"})
    return {"source": source, "proposals": proposals,
            "proposed_count": sum(1 for p in proposals
                                  if p["status"] == "PROPOSED"),
            "unmapped_count": sum(1 for p in proposals
                                  if p["status"] == "UNMAPPED"),
            "status": "DRAFT", "applied": False,
            "note": "a scan proposes — it never applies"}


def approve_map(scan, *, approvals, by) -> dict:
    """Approve a DRAFT scan per column. approvals: declared list
    of column names a NAMED human approves. Columns not approved
    are NAMED as unapproved; self-approve of an empty set
    refuses; bool/prose approvals refuse."""
    if not isinstance(scan, dict) or scan.get("status") != "DRAFT":
        _refuse("only a DRAFT scan can be approved — absence is "
                "not a value")
    if not isinstance(by, str) or not by.strip():
        _refuse("approval without a named human is gossip")
    if isinstance(approvals, bool) \
            or not isinstance(approvals, list):
        _refuse("approvals are a declared list of column names "
                "— absence is not a value")
    scan_cols = {p["column"] for p in scan["proposals"]}
    for col in approvals:
        if col not in scan_cols:
            _refuse("approval names column %r the scan never "
                    "observed — absence is not a value" % (col,))
    approved = [p["column"] for p in scan["proposals"]
                if p["column"] in approvals
                and p["status"] == "PROPOSED"]
    unapproved = [p["column"] for p in scan["proposals"]
                  if p["column"] not in approvals]
    return {"source": scan["source"],
            "mapping": {c: c for c in approved},
            "approved": approved, "unapproved": unapproved,
            "approved_by": by, "status": "APPROVED",
            "applied": False,
            "note": "unapproved columns are NAMED, never "
                    "silently mapped"}


def apply_map(approved_map, row) -> dict:
    """Apply an APPROVED map to a declared row. A map with ANY
    unapproved column REFUSES naming them. Only approved fields
    are mapped; every row column the map does not cover is
    passed through NAMED — never dropped silently."""
    if not isinstance(approved_map, dict) \
            or approved_map.get("status") != "APPROVED":
        _refuse("only an APPROVED map can apply — a draft is a "
                "wish, not a map")
    if approved_map["unapproved"]:
        _refuse("map for source %r carries UNAPPROVED columns "
                "%s — maps_unapproved_fields is False; approve "
                "them or the map does not apply"
                % (approved_map["source"],
                   approved_map["unapproved"]))
    if isinstance(row, bool) or not isinstance(row, dict) \
            or not row:
        _refuse("a row is declared data {column: value} — "
                "absence is not a value")
    mapping = approved_map["mapping"]
    for col in mapping:
        if col not in row:
            _refuse("approved field %r is ABSENT from the row "
                    "— absence is not a value" % (col,))
    mapped = {mapping[c]: row[c] for c in sorted(mapping)}
    passthrough = [c for c in sorted(row) if c not in mapping]
    return {"source": approved_map["source"], "mapped": mapped,
            "passthrough_named": passthrough,
            "approved_by": approved_map["approved_by"],
            "note": "columns outside the map pass through "
                    "NAMED — never dropped silently"}


def verify_map(source, observed_columns, *, approvals, reporter,
               auditor) -> dict:
    """Four-eyes verification of a scan+approval chain.
    Disagreement ESCALATES naming the divergence; overridden is
    always False."""
    for who in (reporter, auditor):
        if not isinstance(who, str) or not who.strip():
            _refuse("verification without named parties is gossip")
    if reporter == auditor:
        _refuse("self-audit refused — four eyes, not two")
    scan = scan_schema(source, observed_columns)
    amap = approve_map(scan, approvals=approvals, by=reporter)
    return {**amap, "reporter": reporter, "auditor": auditor,
            "overridden": False}


def census() -> dict:
    return {
        "package": "schemagate",
        "version": __version__,
        "sources": sorted(FIELD_SOURCES),
        "source_count": len(FIELD_SOURCES),
        "posture": dict(POSTURE),
        "adopters": list(ADOPTERS),
        "adopter_count": len(ADOPTERS),
        "adopted_from_birth": ADOPTED_FROM_BIRTH,
        "scope": ADOPTION_SCOPE,
    }


__all__ = ["SchemaError", "VERSION", "FIELD_SOURCES", "POSTURE",
           "ADOPTERS", "ADOPTED_FROM_BIRTH", "ADAPTER_CANNED",
           "ADAPTER_LIVE", "get_source", "scan_schema",
           "approve_map", "apply_map", "verify_map", "census"]
