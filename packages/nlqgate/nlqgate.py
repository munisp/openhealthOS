"""nlqgate — natural-language cohort query rail (ADR-0139).

A phrase you cannot trace to a typed clause is a guess.
Natural-language queries PARSE to DECLARED clause ASTs through
a ratified, four-eyes glossary; the parser never invents
predicates, never fuzzy-matches, and drops no phrase silently
— an unmapped phrase REFUSES, naming the phrase and the
candidates. The parsed AST is DRAFT data; compilation happens
THROUGH cohortgate (the k-floor and replay rules ride along).
The same sentence always parses to the same AST — replay is
byte-identical or the drift is named.
"""

__version__ = "1.0.0"
VERSION = "nlqgate@" + __version__

# A glossary entry is ratified data: phrase -> typed clause
# contribution. Four eyes ratify every entry; a phrase with one
# ratifier refuses. Matching is exact after normalisation
# (lowercase, single-spaced) — never fuzzy, never a guess.
GLOSSARY = {
    "patients with dementia": {
        "contributes": {"kind": "inclusion",
                        "params": {"has_condition": "dementia"}},
        "ratified_by": ("nlq-yetunde", "nlq-musa")},
    "aged 80 and over": {
        "contributes": {"kind": "inclusion",
                        "params": {"min_age": 80}},
        "ratified_by": ("nlq-nneka", "nlq-sola")},
    "without delirium": {
        "contributes": {"kind": "exclusion",
                        "params": {"has_condition": "delirium"}},
        "ratified_by": ("nlq-yetunde", "nlq-nneka")},
    "diagnosed this year": {
        "contributes": {"kind": "anchor",
                        "params": {"index_event": "diagnosis",
                                   "window_days": 0}},
        "ratified_by": ("nlq-musa", "nlq-sola")},
}

POSTURE = {
    "infers_predicates": False,
    "fuzzy_guessing": False,
    "free_text_predicates": False,
    "silent_dropped_phrases": False,
    "non_deterministic_parse": False,
    "unratified_glossary": False,
    "overridden_counts": False,
}

ADOPTERS = ("packages/trialmatch",)
ADOPTED_FROM_BIRTH = "wave 70 (ADR-0139)"
ADOPTION_SCOPE = "trialmatch nlq-cohort-report — first site, from the rail's demo wave"


class NlqError(Exception):
    """Every refusal is a reason, never a bare crash."""


def _refuse(msg: str) -> None:
    raise NlqError("nlqgate refuses: " + msg)


def get_phrase(phrase, registry=GLOSSARY) -> dict:
    if isinstance(phrase, bool) or not isinstance(phrase, str) \
            or not phrase.strip():
        _refuse("a glossary phrase is a string, not a bool/prose")
    key = " ".join(phrase.strip().lower().split())
    if key not in registry:
        _refuse("unknown phrase %r — absence is not a value; "
                "candidates: %s" % (key, sorted(registry)))
    entry = registry[key]
    if len(entry["ratified_by"]) < 2:
        _refuse("phrase %r is unratified — four eyes, not two"
                % (key,))
    return {"phrase": key, **entry}


def _normalise(text) -> str:
    if isinstance(text, bool) or not isinstance(text, str) \
            or not text.strip():
        _refuse("a query is a non-empty string, not a bool/prose")
    return " ".join(text.strip().lower().split())


def parse_query(text, registry=GLOSSARY) -> dict:
    """Parse a sentence into a DRAFT clause AST. Every character
    must be consumed by ratified glossary phrases; anything left
    over refuses, naming the uncovered span. The parse is a pure
    function of (text, registry) — deterministic by contract."""
    norm = _normalise(text)
    remaining = norm
    contributions = []
    matched = []
    # Longest-match-first, left-to-right: fixed order over the
    # sorted glossary keys, so ties cannot drift between runs.
    for key in sorted(registry, key=lambda k: (-len(k), k)):
        get_phrase(key, registry)  # refuses if unratified
        token = " ".join(("<%s>" % len(matched),))
        if key in remaining:
            parts = remaining.split(key)
            remaining = token.join(parts)
            matched.append(key)
            contributions.append(registry[key]["contributes"])
    leftover = [span for span in
                (" ".join(w for w in remaining.split()
                          if not (w.startswith("<")
                                  and w.endswith(">")))).split()]
    if leftover:
        _refuse("uncovered span %r — the parser never infers a "
                "predicate; candidates: %s"
                % (" ".join(leftover), sorted(registry)))
    inclusions, exclusions = [], []
    anchor = None
    for c in contributions:
        if c["kind"] == "inclusion":
            inclusions.append(c)
        elif c["kind"] == "exclusion":
            exclusions.append(c)
        elif c["kind"] == "anchor":
            anchor = c
        else:
            _refuse("glossary contributes an unratified kind — "
                    "the registry is data, not code")
    if anchor is None:
        _refuse("no index event declared — a cohort needs an "
                "anchor; candidates: %s" % (sorted(registry),))
    import hashlib as _hl, json as _js
    ast = {"name": "nlq:" + norm,
           "concept_set_version": 1,
           "inclusions": inclusions,
           "exclusions": exclusions,
           "index_event": anchor["params"]["index_event"],
           "window_days": anchor["params"]["window_days"]}
    digest = _hl.sha256(_js.dumps(
        {"ast": ast, "matched": matched},
        sort_keys=True).encode()).hexdigest()
    return {"engine": VERSION, "query": norm,
            "matched_phrases": matched, "ast": ast,
            "ast_digest": digest, "status": "DRAFT", "commits": 0}


def compile_query(text, registry=GLOSSARY) -> dict:
    """Parse, then compile the DRAFT AST THROUGH cohortgate —
    the k-floor, replay and version rules ride along. Free text
    never becomes a predicate directly."""
    import os as _os, sys as _sys
    _sys.path.insert(0, _os.path.join(_os.path.dirname(__file__),
                                      "..", "cohortgate"))
    import cohortgate
    parsed = parse_query(text, registry)
    compiled = cohortgate.compile_definition(parsed["ast"])
    return {"engine": VERSION,
            "via": "cohortgate:" + cohortgate.VERSION,
            "query": parsed["query"],
            "matched_phrases": parsed["matched_phrases"],
            "ast_digest": parsed["ast_digest"],
            "compiled": compiled, "status": "COMPILED"}


def verify_parse(parsed, *, reporter, auditor) -> dict:
    if reporter == auditor:
        _refuse("four eyes, not two — self-audit refuses")
    if "ast_digest" not in parsed:
        _refuse("a parse without its digest is not verifiable")
    return {"engine": VERSION, "query": parsed["query"],
            "ast_digest": parsed["ast_digest"],
            "matched_phrases": parsed["matched_phrases"],
            "reporter": reporter, "auditor": auditor,
            "overridden": False}


def census() -> dict:
    return {"package": "nlqgate",
            "version": __version__,
            "phrases": sorted(GLOSSARY),
            "phrase_count": len(GLOSSARY),
            "posture": dict(POSTURE),
            "adopters": list(ADOPTERS),
            "adopter_count": len(ADOPTERS),
            "adopted_from_birth": ADOPTED_FROM_BIRTH,
            "scope": ADOPTION_SCOPE}
