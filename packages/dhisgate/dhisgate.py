"""dhisgate — DHIS2 aggregate export rail (ADR-0147).

A ministry report you cannot trace to a ratified indicator is
a spreadsheet, not data. DHIS2 org units and data elements are
closed four-eyes registries; periods are pinned YYYYMM data.
An unmapped indicator REFUSES NAMED — the export never absorbs
what it cannot map. The dataValueSet is deterministic —
byte-identical digest across input order. Absence is not a
value; a live DHIS2 server is stated unverified.
"""

__version__ = "1.0.0"
VERSION = "dhisgate@" + __version__

ORG_UNITS = {
    "lagos-phc-001": {
        "uid": "OU-LAS-PHC001",
        "name": "Lagos PHC Ikeja",
        "ratified_by": ("dhi-yetunde", "dhi-musa")},
    "kano-phc-002": {
        "uid": "OU-KAN-PHC002",
        "name": "Kano PHC Nassarawa",
        "ratified_by": ("dhi-nneka", "dhi-sola")},
    "fct-phc-003": {
        "uid": "OU-FCT-PHC003",
        "name": "FCT PHC Gwagwalada",
        "ratified_by": ("dhi-yetunde", "dhi-nneka")},
}

DATA_ELEMENTS = {
    "anc-1st-contact": {
        "uid": "DE-ANC-001",
        "name": "ANC first contact count",
        "ratified_by": ("dhi-musa", "dhi-sola")},
    "anc-8-contacts": {
        "uid": "DE-ANC-008",
        "name": "ANC eight-contact completion",
        "ratified_by": ("dhi-yetunde", "dhi-musa")},
    "tb-cases-notified": {
        "uid": "DE-TB-001",
        "name": "TB cases notified",
        "ratified_by": ("dhi-nneka", "dhi-sola")},
    "tb-treatment-complete": {
        "uid": "DE-TB-002",
        "name": "TB treatment completed",
        "ratified_by": ("dhi-yetunde", "dhi-sola")},
}

POSTURE = {
    "absorbs_unmapped": False,
    "floating_period": False,
    "silent_drops": False,
    "auto_aggregates": False,
    "non_deterministic_export": False,
    "unratified_units": False,
    "overridden_counts": False,
}

ADOPTERS = ("packages/lakehouse",)
ADOPTED_FROM_BIRTH = "wave 73 (ADR-0147)"
ADOPTION_SCOPE = ("lakehouse dhis2-export-report — first site, "
                  "from the rail's demo wave")


class DhisError(Exception):
    """Every refusal is a reason, never a bare crash."""


def _refuse(msg: str) -> None:
    raise DhisError("dhisgate refuses: " + msg)


def get_org_unit(code, registry=ORG_UNITS) -> dict:
    if isinstance(code, bool) or not isinstance(code, str) \
            or not code.strip():
        _refuse("an org unit code is a string, not a bool/prose")
    if code not in registry:
        _refuse("unknown org unit %r — absence is not a value; "
                "candidates: %s" % (code, sorted(registry)))
    entry = registry[code]
    if len(entry["ratified_by"]) < 2:
        _refuse("org unit %r is unratified — four eyes, not two"
                % (code,))
    return {"code": code, **entry}


def get_data_element(code, registry=DATA_ELEMENTS) -> dict:
    if isinstance(code, bool) or not isinstance(code, str) \
            or not code.strip():
        _refuse("a data element code is a string, not a "
                "bool/prose")
    if code not in registry:
        _refuse("unknown data element %r — absence is not a "
                "value; candidates: %s" % (code, sorted(registry)))
    entry = registry[code]
    if len(entry["ratified_by"]) < 2:
        _refuse("data element %r is unratified — four eyes, "
                "not two" % (code,))
    return {"code": code, **entry}


def _period(period) -> str:
    if isinstance(period, bool) or not isinstance(period, str) \
            or len(period) != 6 or not period.isdigit() \
            or not 1 <= int(period[4:]) <= 12:
        _refuse("a period is YYYYMM data, not prose — got %r"
                % (period,))
    return period


def export(records, period, org_unit,
           registry=DATA_ELEMENTS,
           unit_registry=ORG_UNITS) -> dict:
    """records: [{indicator, count}]. Every indicator maps to a
    ratified data element or REFUSES NAMED. Rows sort by
    (dataElement, orgUnit, period); the digest is the contract."""
    import hashlib as _hl, json as _js
    p = _period(period)
    ou = get_org_unit(org_unit, unit_registry)
    if not isinstance(records, list) or not records:
        _refuse("records are a non-empty list — absence is not "
                "a value")
    rows = []
    for r in records:
        if not isinstance(r, dict) \
                or not {"indicator", "count"} <= set(r):
            _refuse("each record is typed data with indicator "
                    "and count")
        de = get_data_element(r["indicator"], registry)
        if isinstance(r["count"], bool) \
                or not isinstance(r["count"], int) \
                or r["count"] < 0:
            _refuse("a count is a non-negative int, got %r"
                    % (r["count"],))
        rows.append({"dataElement": de["uid"],
                     "orgUnit": ou["uid"],
                     "period": p,
                     "value": r["count"]})
    rows.sort(key=lambda x: (x["dataElement"], x["orgUnit"],
                             x["period"]))
    digest = _hl.sha256(_js.dumps(
        rows, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    return {"engine": VERSION,
            "dataValueSet": rows,
            "counts": {"values": len(rows),
                       "org_unit": org_unit},
            "export_digest": digest,
            "status": "EXPORTED"}


def verify_export(result, *, reporter, auditor) -> dict:
    if reporter == auditor:
        _refuse("four eyes, not two — self-audit refuses")
    if "export_digest" not in result:
        _refuse("an export without a digest is not verifiable")
    return {"engine": VERSION,
            "export_digest": result["export_digest"],
            "reporter": reporter, "auditor": auditor,
            "overridden": False}


def census() -> dict:
    return {"package": "dhisgate",
            "version": __version__,
            "org_units": sorted(ORG_UNITS),
            "org_unit_count": len(ORG_UNITS),
            "data_elements": sorted(DATA_ELEMENTS),
            "data_element_count": len(DATA_ELEMENTS),
            "posture": dict(POSTURE),
            "adopters": list(ADOPTERS),
            "adopter_count": len(ADOPTERS),
            "adopted_from_birth": ADOPTED_FROM_BIRTH,
            "scope": ADOPTION_SCOPE}
