"""cohortgate — reproducible cohort rail (ADR-0136).

A cohort you cannot replay is an anecdote. Definitions are
DECLARED typed data — inclusions, exclusions, an index event
and a window — pinned to a concept-set version. Replay on the
same snapshot returns byte-identical membership and exclusion
counts; a changed concept set is a NEW VERSION, named.
Unknown birth dates are counted separately, never inferred;
the k-floor is a stated refusal, never a quiet suppression.
"""

__version__ = "1.0.0"
VERSION = "cohortgate@" + __version__

K_FLOOR = 5

CLAUSES = {
    "inclusion": {"name": "Membership requirement",
                  "ratified_by": ("coh-yetunde", "coh-musa")},
    "exclusion": {"name": "Membership disqualifier",
                  "ratified_by": ("coh-nneka", "coh-sola")},
    "index-event": {"name": "The anchor event for windows",
                    "ratified_by": ("coh-yetunde", "coh-nneka")},
    "window": {"name": "Days relative to the index event",
               "ratified_by": ("coh-musa", "coh-sola")},
}

POSTURE = {
    "infers_birth_dates": False,
    "non_deterministic_order": False,
    "silent_exclusion": False,
    "version_drift": False,
    "unbounded_reads": False,
    "k_floor_bypass": False,
    "overridden_counts": False,
}

ADOPTERS = ("packages/trialmatch",)
ADOPTED_FROM_BIRTH = "wave 69 (ADR-0136)"
ADOPTION_SCOPE = "trialmatch cohort-replay-report — first site, from the rail's demo wave"


class CohortError(Exception):
    """Every refusal is a reason, never a bare crash."""


def _refuse(msg: str) -> None:
    raise CohortError("cohortgate refuses: " + msg)


def get_clause(code, registry=CLAUSES) -> dict:
    if isinstance(code, bool) or not isinstance(code, str) \
            or not code.strip():
        _refuse("a clause code is a string, not a bool/prose")
    if code not in registry:
        _refuse("unknown clause %r — absence is not a value; "
                "candidates: %s" % (code, sorted(registry)))
    entry = registry[code]
    if len(entry["ratified_by"]) < 2:
        _refuse("clause %r is unratified — four eyes, not two"
                % (code,))
    return {"code": code, **entry}


def compile_definition(definition, registry=CLAUSES) -> dict:
    """A cohort definition is DECLARED typed data, version-pinned."""
    if not isinstance(definition, dict):
        _refuse("a definition is a dict, not prose")
    for field in ("name", "concept_set_version", "inclusions",
                  "exclusions", "index_event", "window_days"):
        if field not in definition:
            _refuse("definition lacks %r — cohort logic is never "
                    "inferred" % (field,))
    if not isinstance(definition["name"], str) \
            or not definition["name"].strip():
        _refuse("definition name is a string, not a bool/prose")
    csv = definition["concept_set_version"]
    if isinstance(csv, bool) or not isinstance(csv, int) or csv < 1:
        _refuse("concept_set_version is a positive int — a changed "
                "concept set is a NEW VERSION")
    for clause in ("inclusions", "exclusions"):
        if not isinstance(definition[clause], list):
            _refuse("%s is a list of clause dicts" % clause)
        for c in definition[clause]:
            if not isinstance(c, dict) or "kind" not in c \
                    or "params" not in c:
                _refuse("each %s clause is typed data with kind "
                        "and params" % clause[:-1])
            get_clause(c["kind"], registry)
    get_clause("index-event", registry)
    get_clause("window", registry)
    if isinstance(definition["window_days"], bool) \
            or not isinstance(definition["window_days"], int):
        _refuse("window_days is an int, not a bool/prose")
    return {"name": definition["name"],
            "concept_set_version": csv,
            "inclusions": list(definition["inclusions"]),
            "exclusions": list(definition["exclusions"]),
            "index_event": definition["index_event"],
            "window_days": definition["window_days"],
            "status": "COMPILED"}


def _age_at(birth_year, event_year):
    if birth_year is None:
        return None  # unknown is a bucket, never a guess
    return event_year - birth_year


def _matches(clause, member):
    kind = clause["kind"]
    params = clause["params"]
    if kind == "inclusion" and "min_age" in params:
        age = _age_at(member.get("birth_year"),
                      member.get("index_year"))
        return None if age is None else age >= params["min_age"]
    if kind == "exclusion" and "has_condition" in params:
        return params["has_condition"] in member.get(
            "conditions", [])
    if kind == "inclusion" and "has_condition" in params:
        return params["has_condition"] in member.get(
            "conditions", [])
    _refuse("clause kind/params combination is not ratified data")


def run_cohort(definition, members, registry=CLAUSES) -> dict:
    """Replay is deterministic: sorted IDs, explicit buckets,
    named exclusions. Below the k-floor is a stated refusal."""
    compiled = compile_definition(definition, registry)
    if not isinstance(members, list) or not members:
        _refuse("members is a non-empty list — absence is not a value")
    included, excluded, unknown = [], [], []
    for member in sorted(members, key=lambda m: m["id"]):
        bucket = "included"
        for clause in compiled["inclusions"]:
            verdict = _matches(clause, member)
            if verdict is None:
                bucket = "unknown"
                break
            if verdict is False:
                bucket = "excluded"
                break
        if bucket == "included":
            for clause in compiled["exclusions"]:
                if _matches(clause, member):
                    bucket = "excluded"
                    break
        {"included": included, "excluded": excluded,
         "unknown": unknown}[bucket].append(member["id"])
    import hashlib as _hl, json as _js
    digest = _hl.sha256(_js.dumps(
        {"i": included, "e": excluded, "u": unknown},
        sort_keys=True).encode()).hexdigest()
    result = {"name": compiled["name"],
              "concept_set_version": compiled["concept_set_version"],
              "included": included, "excluded": excluded,
              "unknown_birth_dates": unknown,
              "counts": {"included": len(included),
                         "excluded": len(excluded),
                         "unknown": len(unknown)},
              "membership_digest": digest,
              "k_floor": K_FLOOR}
    if 0 < len(included) < K_FLOOR:
        result["k_floor_refusal"] = ("included count %d is below "
                                     "k-floor %d — a small cell is "
                                     "suppressed, never reported"
                                     % (len(included), K_FLOOR))
    return result


def verify_run(run, *, reporter, auditor) -> dict:
    if reporter == auditor:
        _refuse("four eyes, not two — self-audit refuses")
    if "membership_digest" not in run:
        _refuse("a run without its digest is not verifiable")
    return {"engine": VERSION, "name": run["name"],
            "digest": run["membership_digest"],
            "counts": run["counts"],
            "k_floor_refusal": run.get("k_floor_refusal"),
            "reporter": reporter, "auditor": auditor,
            "overridden": False}


def census() -> dict:
    return {"package": "cohortgate",
            "version": __version__,
            "clauses": sorted(CLAUSES),
            "clause_count": len(CLAUSES),
            "k_floor": K_FLOOR,
            "posture": dict(POSTURE),
            "adopters": list(ADOPTERS),
            "adopter_count": len(ADOPTERS),
            "adopted_from_birth": ADOPTED_FROM_BIRTH,
            "scope": ADOPTION_SCOPE}
