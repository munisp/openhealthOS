"""mentiongate — clinical-context mention rail (ADR-0134).

A negated diagnosis, a mother's cancer, a suspected infection
and a resolved one are four different statements — collapsing
them into "the patient has it" is how registries learn lies.
Assertion, experiencer and certainty are four-eyes closed
data; a mention is DECLARED; only an affirmed, confirmed
mention about the patient counts as a patient fact — family
history never does. The 2015 finding stands: keep the
affected person explicit.
"""

__version__ = "1.0.0"
VERSION = "mentiongate@" + __version__

ASSERTIONS = {
    "affirmed": {"name": "Stated as present",
                 "ratified_by": ("mex-ngozi", "mex-emeka")},
    "negated": {"name": "Stated as absent",
                "ratified_by": ("mex-aisha", "mex-tayo")},
    "suspected": {"name": "Raised, not established",
                  "ratified_by": ("mex-ngozi", "mex-aisha")},
    "historical": {"name": "Resolved or remote in time",
                   "ratified_by": ("mex-emeka", "mex-tayo")},
}

EXPERIENCERS = {
    "patient": {"name": "The patient the chart belongs to",
                "ratified_by": ("mex-ngozi", "mex-tayo")},
    "family-member": {"name": "A relative of the patient",
                      "ratified_by": ("mex-aisha", "mex-emeka")},
    "other": {"name": "Anyone else named in the text",
              "ratified_by": ("mex-ngozi", "mex-aisha")},
}

CERTAINTIES = {
    "confirmed": {"name": "Established",
                  "ratified_by": ("mex-ngozi", "mex-emeka")},
    "probable": {"name": "Likely, not established",
                 "ratified_by": ("mex-aisha", "mex-tayo")},
    "ruled-out": {"name": "Excluded",
                  "ratified_by": ("mex-ngozi", "mex-aisha")},
}

POSTURE = {
    "infers_context": False,
    "conflates_family_history": False,
    "ignores_negation": False,
    "ignores_certainty": False,
    "loses_source_span": False,
    "counts_suspected_as_confirmed": False,
    "overridden_classification": False,
}

ADOPTERS = ("packages/mednlp",)
ADOPTED_FROM_BIRTH = "wave 69 (ADR-0134)"
ADOPTION_SCOPE = "mednlp mention-context-report — first site, from the rail's demo wave"


class MentionError(Exception):
    """Every refusal is a reason, never a bare crash."""


def _refuse(msg: str) -> None:
    raise MentionError("mentiongate refuses: " + msg)


def _get(code, registry, label):
    if isinstance(code, bool) or not isinstance(code, str) \
            or not code.strip():
        _refuse("a %s code is a string, not a bool/prose" % label)
    if code not in registry:
        _refuse("unknown %s %r — absence is not a value; "
                "candidates: %s" % (label, code, sorted(registry)))
    entry = registry[code]
    if len(entry["ratified_by"]) < 2:
        _refuse("%s %r is unratified — four eyes, not two"
                % (label, code))
    return {"code": code, **entry}


def get_assertion(code, registry=ASSERTIONS):
    return _get(code, registry, "assertion")


def get_experiencer(code, registry=EXPERIENCERS):
    return _get(code, registry, "experiencer")


def get_certainty(code, registry=CERTAINTIES):
    return _get(code, registry, "certainty")


def classify_mention(mention) -> dict:
    """A mention is DECLARED data. Nothing is inferred; a
    mention missing its context is refused, not guessed."""
    if not isinstance(mention, dict):
        _refuse("a mention is a dict, not prose")
    for field in ("concept", "experiencer", "assertion",
                  "certainty", "source_span"):
        if field not in mention:
            _refuse("mention lacks %r — context is never inferred"
                    % (field,))
    get_experiencer(mention["experiencer"])
    get_assertion(mention["assertion"])
    get_certainty(mention["certainty"])
    span = mention["source_span"]
    if (not isinstance(span, (list, tuple)) or len(span) != 2
            or any(isinstance(x, bool) or not isinstance(x, int)
                   or x < 0 for x in span) or span[0] >= span[1]):
        _refuse("source_span is [start, end) of positive extent — "
                "a mention without a span is a rumour")
    return {"concept": mention["concept"],
            "experiencer": mention["experiencer"],
            "assertion": mention["assertion"],
            "certainty": mention["certainty"],
            "source_span": list(span),
            "status": "CLASSIFIED"}


def counts_as_patient_fact(mention) -> bool:
    """Only an affirmed, confirmed mention ABOUT THE PATIENT is
    a patient fact. Family history never counts — keep the
    affected person explicit."""
    cls = classify_mention(mention)
    return (cls["experiencer"] == "patient"
            and cls["assertion"] == "affirmed"
            and cls["certainty"] == "confirmed")


def verify_mentions(mentions, *, reporter, auditor) -> dict:
    if not isinstance(mentions, list) or not mentions:
        _refuse("mentions is a non-empty list — absence is not a value")
    if not isinstance(reporter, str) or not reporter.strip() \
            or not isinstance(auditor, str) or not auditor.strip():
        _refuse("reporter and auditor are named humans")
    if reporter == auditor:
        _refuse("four eyes, not two — self-audit refuses")
    classified = [classify_mention(m) for m in mentions]
    patient_facts = [c["concept"] for c in classified
                     if counts_as_patient_fact(c)]
    held_out = [{"concept": c["concept"],
                 "experiencer": c["experiencer"],
                 "assertion": c["assertion"],
                 "certainty": c["certainty"]}
                for c in classified
                if not counts_as_patient_fact(c)]
    return {"engine": VERSION,
            "total": len(classified),
            "patient_facts": patient_facts,
            "held_out": held_out,
            "reporter": reporter,
            "auditor": auditor,
            "overridden": False}


def census() -> dict:
    return {"package": "mentiongate",
            "version": __version__,
            "assertions": sorted(ASSERTIONS),
            "assertion_count": len(ASSERTIONS),
            "experiencers": sorted(EXPERIENCERS),
            "experiencer_count": len(EXPERIENCERS),
            "certainties": sorted(CERTAINTIES),
            "certainty_count": len(CERTAINTIES),
            "posture": dict(POSTURE),
            "adopters": list(ADOPTERS),
            "adopter_count": len(ADOPTERS),
            "adopted_from_birth": ADOPTED_FROM_BIRTH,
            "scope": ADOPTION_SCOPE}
