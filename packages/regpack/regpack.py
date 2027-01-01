"""regpack — compliance evidence-pack rail (ADR-0148).

A compliance pack with a hole is not a pack. Frameworks are
closed four-eyes data; every requirement must point at
verifiable evidence (a proofindex payload path) — an
uncovered requirement REFUSES NAMED, never waived. The pack
is DRAFT: it assembles evidence, it certifies nothing. The
pack digest is the contract; live regulator review is stated
unverified.
"""

__version__ = "1.0.0"
VERSION = "regpack@" + __version__

FRAMEWORKS = {
    "ndpc-2023": {
        "name": "Nigeria Data Protection Act 2023",
        "requirements": {
            "consent-records": "verified consent directives",
            "data-minimization": "minimum-necessary release gates",
            "breach-notification": "named disclosure refusals",
            "subject-access": "traceable record export",
        },
        "ratified_by": ("reg-yetunde", "reg-musa")},
    "mdcn-governance": {
        "name": "MDCN clinical governance",
        "requirements": {
            "clinical-governance": "four-eyes clinical rails",
            "record-keeping": "archetyped, replayable records",
        },
        "ratified_by": ("reg-nneka", "reg-sola")},
    "nhia-accreditation": {
        "name": "NHIA HMO accreditation",
        "requirements": {
            "claims-integrity": "hash-chained claim evidence",
            "capitation-audit": "panel analytics with k-floor",
        },
        "ratified_by": ("reg-yetunde", "reg-nneka")},
}

POSTURE = {
    "waives_uncovered": False,
    "certifies_anything": False,
    "invents_evidence": False,
    "auto_approves": False,
    "non_deterministic_pack": False,
    "unratified_frameworks": False,
    "overridden_counts": False,
}

ADOPTERS = ("packages/proofindex",)
ADOPTED_FROM_BIRTH = "wave 73 (ADR-0148)"
ADOPTION_SCOPE = ("proofindex compliance-pack-report — first "
                  "site, from the rail's demo wave")


class RegpackError(Exception):
    """Every refusal is a reason, never a bare crash."""


def _refuse(msg: str) -> None:
    raise RegpackError("regpack refuses: " + msg)


def get_framework(code, registry=FRAMEWORKS) -> dict:
    if isinstance(code, bool) or not isinstance(code, str) \
            or not code.strip():
        _refuse("a framework code is a string, not a bool/prose")
    if code not in registry:
        _refuse("unknown framework %r — absence is not a value; "
                "candidates: %s" % (code, sorted(registry)))
    entry = registry[code]
    if len(entry["ratified_by"]) < 2:
        _refuse("framework %r is unratified — four eyes, not two"
                % (code,))
    return {"code": code, **entry}


def assemble(framework, evidence_map,
             registry=FRAMEWORKS) -> dict:
    """evidence_map: {requirement: payload_path}. EVERY
    requirement must map to a non-empty evidence locator —
    uncovered requirements REFUSE NAMED, never waived."""
    import hashlib as _hl, json as _js
    fw = get_framework(framework, registry)
    if not isinstance(evidence_map, dict):
        _refuse("evidence is declared data, not prose")
    covered, missing = [], []
    for req in sorted(fw["requirements"]):
        loc = evidence_map.get(req)
        if not isinstance(loc, str) or not loc.strip():
            missing.append(req)
        else:
            covered.append({"requirement": req,
                            "evidence": loc})
    if missing:
        _refuse("uncovered requirements %r for %r — a pack "
                "with a hole is not a pack"
                % (missing, framework))
    unknown = sorted(set(evidence_map) - set(fw["requirements"]))
    if unknown:
        _refuse("evidence for undeclared requirements %r — "
                "prose is never absorbed" % (unknown,))
    digest = _hl.sha256(_js.dumps(
        covered, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    return {"engine": VERSION, "framework": framework,
            "covered": covered,
            "counts": {"requirements": len(covered)},
            "pack_digest": digest,
            "status": "DRAFT", "commits": 0}


def verify_pack(pack, *, preparer, reviewer) -> dict:
    if preparer == reviewer:
        _refuse("four eyes, not two — self-review refuses")
    if "pack_digest" not in pack:
        _refuse("a pack without a digest is not verifiable")
    return {"engine": VERSION,
            "framework": pack["framework"],
            "pack_digest": pack["pack_digest"],
            "preparer": preparer, "reviewer": reviewer,
            "overridden": False}


def census() -> dict:
    return {"package": "regpack",
            "version": __version__,
            "frameworks": sorted(FRAMEWORKS),
            "framework_count": len(FRAMEWORKS),
            "requirement_count": sum(len(f["requirements"])
                                     for f in FRAMEWORKS.values()),
            "posture": dict(POSTURE),
            "adopters": list(ADOPTERS),
            "adopter_count": len(ADOPTERS),
            "adopted_from_birth": ADOPTED_FROM_BIRTH,
            "scope": ADOPTION_SCOPE}
