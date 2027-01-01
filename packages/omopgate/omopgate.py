"""omopgate — OMOP CDM projection rail (ADR-0144).

A projection you cannot replay is not interoperability, it is
hope. OMOP domains are closed four-eyes data; the vocabulary
version is pinned — a changed vocabulary is a NEW VERSION,
named. Mapping is declared concept data: an unmapped concept
REFUSES, naming the source code. The projection is
deterministic — byte-identical digest across input order.
Absence is not a value.
"""

__version__ = "1.1.0"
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

CONCEPT_HIERARCHY = {
    201826: {"ancestors": (201820,), "ratified_by": ("omo-yetunde", "omo-musa")},
    201820: {"ancestors": (), "ratified_by": ("omo-nneka", "omo-sola")},
    320128: {"ancestors": (316866,), "ratified_by": ("omo-yetunde", "omo-nneka")},
    316866: {"ancestors": (), "ratified_by": ("omo-musa", "omo-sola")},
    1503297: {"ancestors": (1502809,), "ratified_by": ("omo-yetunde", "omo-sola")},
    1502809: {"ancestors": (), "ratified_by": ("omo-nneka", "omo-musa")},
}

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


def ancestors(concept_id, hierarchy=CONCEPT_HIERARCHY) -> dict:
    """The ancestor closure is COMPUTED from ratified data —
    an unknown concept REFUSES NAMED, never inferred."""
    if isinstance(concept_id, bool) or not isinstance(concept_id, int):
        _refuse("a concept id is a positive int, not prose")
    if concept_id not in hierarchy:
        _refuse("unknown concept %r — absence is not a value; "
                "candidates: %s" % (concept_id, sorted(hierarchy)))
    if len(hierarchy[concept_id]["ratified_by"]) < 2:
        _refuse("concept %r is unratified — four eyes, not two"
                % (concept_id,))
    closure, seen, cur = [], set(), concept_id
    while hierarchy[cur]["ancestors"]:
        nxt = hierarchy[cur]["ancestors"][0]
        if nxt in seen or nxt not in hierarchy:
            _refuse("hierarchy drift at concept %r — the "
                    "registry is malformed" % (nxt,))
        seen.add(nxt)
        closure.append(nxt)
        cur = nxt
    return {"engine": VERSION, "concept_id": concept_id,
            "ancestors": closure, "depth": len(closure)}


def rollup(records, mappings, hierarchy=CONCEPT_HIERARCHY) -> dict:
    """Project, then roll every row up one ancestor level.
    Replayable: byte-identical digest across input order."""
    import hashlib as _hl, json as _js
    base = project(records, mappings)
    rows = []
    for r in base["rows"]:
        anc = ancestors(r["concept_id"], hierarchy)
        target = anc["ancestors"][0] if anc["ancestors"] else r["concept_id"]
        rows.append({"table": r["table"],
                     "concept_id": target,
                     "rolled_from": r["concept_id"],
                     "person_ref": r["person_ref"],
                     "date": r["date"]})
    rows.sort(key=lambda x: (x["table"], x["person_ref"],
                             x["rolled_from"]))
    digest = _hl.sha256(_js.dumps(
        rows, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    return {"engine": VERSION,
            "vocabulary_version": base["vocabulary_version"],
            "rows": rows,
            "counts": {"rows": len(rows),
                       "rolled": sum(1 for r in rows
                                     if r["concept_id"]
                                     != r["rolled_from"])},
            "rollup_digest": digest,
            "status": "ROLLED-UP"}


def census() -> dict:
    return {"package": "omopgate",
            "version": __version__,
            "domains": sorted(DOMAINS),
            "domain_count": len(DOMAINS),
            "hierarchy_concept_count": len(CONCEPT_HIERARCHY),
            "vocabulary_version": VOCABULARY_VERSION,
            "posture": dict(POSTURE),
            "adopters": list(ADOPTERS),
            "adopter_count": len(ADOPTERS),
            "adopted_from_birth": ADOPTED_FROM_BIRTH,
            "scope": ADOPTION_SCOPE}
