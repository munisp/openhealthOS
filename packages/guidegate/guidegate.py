"""guidegate — guideline-concordance rail (ADR-0141).

A recommendation you cannot trace to a ratified guideline
section is an opinion. Guidelines are closed four-eyes data;
every section carries its verbatim text. A proposed
recommendation is DRAFT and must cite its section verbatim —
paraphrase refuses. Concordance against a record is COMPUTED,
never inferred: concordant, deviant NAMED by section, or
unknown (absence is not a value).
"""

__version__ = "1.0.0"
VERSION = "guidegate@" + __version__

GUIDELINES = {
    "who-anc-2026": {
        "name": "WHO antenatal contact schedule",
        "ratified_by": ("gde-yetunde", "gde-musa"),
        "sections": {
            "anc-8-contacts": "eight contacts during pregnancy",
            "anc-ifa": "iron and folic acid supplementation",
        }},
    "who-tb-2026": {
        "name": "WHO TB treatment follow-up",
        "ratified_by": ("gde-nneka", "gde-sola"),
        "sections": {
            "tb-monthly-review": "monthly clinical review during "
                                 "treatment",
            "tb-adherence": "directly observed adherence support",
        }},
}

CONCORDANCES = ("concordant", "deviant", "unknown")

POSTURE = {
    "infers_concordance": False,
    "paraphrased_citations": False,
    "silent_deviance": False,
    "auto_applies": False,
    "non_deterministic_score": False,
    "unratified_guidelines": False,
    "overridden_counts": False,
}

ADOPTERS = ("packages/cdshooks",)
ADOPTED_FROM_BIRTH = "wave 72 (ADR-0141)"
ADOPTION_SCOPE = "cdshooks guideline-concordance-report — first site, from the rail's demo wave"


class GuideError(Exception):
    """Every refusal is a reason, never a bare crash."""


def _refuse(msg: str) -> None:
    raise GuideError("guidegate refuses: " + msg)


def get_guideline(code, registry=GUIDELINES) -> dict:
    if isinstance(code, bool) or not isinstance(code, str) \
            or not code.strip():
        _refuse("a guideline code is a string, not a bool/prose")
    if code not in registry:
        _refuse("unknown guideline %r — absence is not a value; "
                "candidates: %s" % (code, sorted(registry)))
    entry = registry[code]
    if len(entry["ratified_by"]) < 2:
        _refuse("guideline %r is unratified — four eyes, not two"
                % (code,))
    return {"code": code, **entry}


def propose_recommendation(guideline, section, quote,
                           registry=GUIDELINES) -> dict:
    """A recommendation is DRAFT and must cite its section
    verbatim — paraphrase is not evidence."""
    g = get_guideline(guideline, registry)
    if section not in g["sections"]:
        _refuse("unknown section %r in %r — candidates: %s"
                % (section, guideline, sorted(g["sections"])))
    if not isinstance(quote, str) or not quote.strip():
        _refuse("a citation is verbatim text — absence is not "
                "a value")
    if quote != g["sections"][section]:
        _refuse("quote does not match section %r verbatim — "
                "paraphrase is not evidence" % (section,))
    return {"guideline": guideline, "section": section,
            "quote": quote, "status": "DRAFT", "commits": 0}


def concordance(record_sections, guideline,
                registry=GUIDELINES) -> dict:
    """Compute concordance of a record's performed sections
    against the ratified guideline — deviance NAMED, absence
    a value (unknown), never inferred."""
    g = get_guideline(guideline, registry)
    if not isinstance(record_sections, list):
        _refuse("record sections are a declared list — never "
                "inferred from prose")
    ratified = set(g["sections"])
    performed = set()
    for s in record_sections:
        if s not in ratified:
            _refuse("performed section %r is not ratified in %r "
                    "— unknown actions are named, never "
                    "absorbed" % (s, guideline))
        performed.add(s)
    missing = sorted(ratified - performed)
    verdict = ("concordant" if not missing else
               "deviant" if performed else "unknown")
    return {"engine": VERSION, "guideline": guideline,
            "verdict": verdict,
            "performed": sorted(performed),
            "deviant_sections": missing,
            "counts": {"ratified": len(ratified),
                       "performed": len(performed),
                       "deviant": len(missing)}}


def verify_concordance(result, *, reporter, auditor) -> dict:
    if reporter == auditor:
        _refuse("four eyes, not two — self-audit refuses")
    if "verdict" not in result or result["verdict"] \
            not in CONCORDANCES:
        _refuse("a concordance without a ratified verdict is "
                "not verifiable")
    return {"engine": VERSION, "guideline": result["guideline"],
            "verdict": result["verdict"],
            "counts": result["counts"],
            "reporter": reporter, "auditor": auditor,
            "overridden": False}


def census() -> dict:
    return {"package": "guidegate",
            "version": __version__,
            "guidelines": sorted(GUIDELINES),
            "guideline_count": len(GUIDELINES),
            "concordances": list(CONCORDANCES),
            "posture": dict(POSTURE),
            "adopters": list(ADOPTERS),
            "adopter_count": len(ADOPTERS),
            "adopted_from_birth": ADOPTED_FROM_BIRTH,
            "scope": ADOPTION_SCOPE}
