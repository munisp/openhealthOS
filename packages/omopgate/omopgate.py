"""omopgate — OMOP CDM projection rail (ADR-0144).

A projection you cannot replay is not interoperability, it is
hope. OMOP domains are closed four-eyes data; the vocabulary
version is pinned — a changed vocabulary is a NEW VERSION,
named. Mapping is declared concept data: an unmapped concept
REFUSES, naming the source code. The projection is
deterministic — byte-identical digest across input order.
Absence is not a value.
"""

__version__ = "1.0.0"
VERSION = "omopgate@" + __version__

DOMAINS = {
    "condition": {"table": "condition_occurrence",
                  "ratified_by": ("omo-yetunde", "omo-musa")},
    "drug": {"table": "drug_exposure",
             "ratified_by": ("omo-nneka", "omo-sola")},
    "measurement": {"table": "measurement",
                    "ratified_by": ("omo-yetunde", "omo-nneka")},
    "observation": {"table": "observation",
                    "ratified_by": ("omo-musa", "omo-sola")},
    "procedure": {"table": "procedure_occurrence",
                  "ratified_by": ("omo-yetunde", "omo-sola")},
    "visit": {"table": "visit_occurrence",
              "ratified_by": ("omo-nneka", "omo-musa")},
}

VOCABULARY_VERSION = 20261231

POSTURE = {
    "infers_concepts": False,
    "absorbs_unmapped": False,
    "vocabulary_drift": False,
    "auto_projects": False,
    "non_deterministic_rows": False,
    "unratified_domains": False,
    "overridden_counts": False,
}

ADOPTERS = ("packages/datasetforge",)
ADOPTED_FROM_BIRTH = "wave 72 (ADR-0144)"
ADOPTION_SCOPE = "datasetforge omop-projection-report — first site, from the rail's demo wave"


class OmopError(Exception):
    """Every refusal is a reason, never a bare crash."""


def _refuse(msg: str) -> None:
    raise OmopError("omopgate refuses: " + msg)


def get_domain(code, registry=DOMAINS) -> dict:
    if isinstance(code, bool) or not isinstance(code, str) \
            or not code.strip():
        _refuse("a domain is a string, not a bool/prose")
    if code not in registry:
        _refuse("unknown domain %r — absence is not a value; "
                "candidates: %s" % (code, sorted(registry)))
    entry = registry[code]
    if len(entry["ratified_by"]) < 2:
        _refuse("domain %r is unratified — four eyes, not two"
                % (code,))
    return {"code": code, **entry}


def project(records, mappings, registry=DOMAINS,
            vocabulary_version=VOCABULARY_VERSION) -> dict:
    """records: [{domain, source_code, person_ref, date}],
    mappings: {source_code: concept_id}. Unmapped codes REFUSE
    NAMED. Rows sort canonically; the digest is the contract."""
    import hashlib as _hl, json as _js
    if isinstance(vocabulary_version, bool) \
            or not isinstance(vocabulary_version, int) \
            or vocabulary_version < 1:
        _refuse("vocabulary version is a positive int — a "
                "changed vocabulary is a NEW VERSION")
    if not isinstance(records, list) or not records:
        _refuse("records are a non-empty list — absence is not "
                "a value")
    rows, unmapped = [], []
    for r in records:
        if not isinstance(r, dict) \
                or not {"domain", "source_code", "person_ref",
                        "date"} <= set(r):
            _refuse("each record is typed data with domain, "
                    "source_code, person_ref, date")
        dom = get_domain(r["domain"], registry)
        concept = mappings.get(r["source_code"])
        if concept is None:
            unmapped.append(r["source_code"])
            continue
        rows.append({"table": dom["table"],
                     "concept_id": concept,
                     "source_code": r["source_code"],
                     "person_ref": r["person_ref"],
                     "date": r["date"]})
    if unmapped:
        _refuse("unmapped source codes %r — a projection never "
                "absorbs what it cannot map" % (sorted(unmapped),))
    rows.sort(key=lambda x: (x["table"], x["person_ref"],
                             x["source_code"]))
    digest = _hl.sha256(_js.dumps(
        rows, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    return {"engine": VERSION,
            "vocabulary_version": vocabulary_version,
            "rows": rows,
            "counts": {"rows": len(rows),
                       "domains": len({r["table"]
                                       for r in rows})},
            "projection_digest": digest,
            "status": "PROJECTED"}


def census() -> dict:
    return {"package": "omopgate",
            "version": __version__,
            "domains": sorted(DOMAINS),
            "domain_count": len(DOMAINS),
            "vocabulary_version": VOCABULARY_VERSION,
            "posture": dict(POSTURE),
            "adopters": list(ADOPTERS),
            "adopter_count": len(ADOPTERS),
            "adopted_from_birth": ADOPTED_FROM_BIRTH,
            "scope": ADOPTION_SCOPE}
