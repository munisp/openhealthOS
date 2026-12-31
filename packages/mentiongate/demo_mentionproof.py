"""MentionProof demo (ADR-0134): mentiongate's clinical-context
mention rail. Negated, family, suspected and historical mentions
stay distinct from a confirmed current patient condition —
assertion, experiencer and certainty are four-eyes closed data,
a mention is DECLARED, and family history never counts as a
patient fact. Live NLP context accuracy is stated unverified.

Eight drills:
1. context-sets-are-closed-four-eyes-data
2. mentions-are-declared-never-inferred
3. negation-and-certainty-stay-distinct
4. family-history-never-counts-as-patient-fact
5. source-spans-are-proof-obligations
6. live-nlp-context-unverified (amber)
7. adoption-real-mednlp-mention-context-report
8. census
"""

import copy
import hashlib
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "payloadio"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "mentiongate"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "mednlp"))

import payloadio  # noqa: E402
import mentiongate  # noqa: E402
import mednlp  # noqa: E402

DEMO_VERSION = "mentionproof-demo@1.0.0"
CLOCK = "2026-12-31T00:00:00Z"
OUT = os.path.join(os.path.dirname(__file__), "..", "..", "apps",
                   "pwa", "mentionproof.json")

MECHANISM = {
    "name": "mentiongate-clinical-context",
    "port": "packages/mentiongate",
    "engine": "stdlib-exact — deterministic DECLARED mentions; "
              "context is four-eyes closed data, never inferred",
    "pattern": "assertion, experiencer, certainty — a negated "
               "mention is evidence of absence, not presence",
    "adopted_by": "mednlp mention-context-report — first site, "
                  "from the rail's demo wave",
}

TRUTH = {
    "drill_names": [
        "context-sets-are-closed-four-eyes-data",
        "mentions-are-declared-never-inferred",
        "negation-and-certainty-stay-distinct",
        "family-history-never-counts-as-patient-fact",
        "source-spans-are-proof-obligations",
        "live-nlp-context-unverified",
        "adoption-real-mednlp-mention-context-report",
        "census",
    ],
    "severities": ["green", "green", "green", "green", "green",
                   "amber", "green", "green"],
}


def _mention(**kw):
    base = {"concept": "hypertension", "experiencer": "patient",
            "assertion": "affirmed", "certainty": "confirmed",
            "source_span": [10, 22]}
    base.update(kw)
    return base


def _stamp(body):
    body["sha256"] = hashlib.sha256(json.dumps(
        body, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    return body


def _drill_closed_four_eyes():
    refusals = []
    try:
        mentiongate.get_assertion("maybe")
        refusals.append(None)
    except mentiongate.MentionError as exc:
        refusals.append(str(exc))
    ghost = copy.deepcopy(mentiongate.ASSERTIONS)
    ghost["maybe"] = {"name": "m", "ratified_by": ("one",)}
    try:
        mentiongate.get_assertion("maybe", ghost)
        refusals.append(None)
    except mentiongate.MentionError as exc:
        refusals.append(str(exc))
    regs = (mentiongate.ASSERTIONS, mentiongate.EXPERIENCERS,
            mentiongate.CERTAINTIES)
    good = (all(refusals)
            and all(len(e["ratified_by"]) >= 2
                    for reg in regs for e in reg.values()))
    return {"name": "context-sets-are-closed-four-eyes-data",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "assertions": sorted(mentiongate.ASSERTIONS),
            "experiencers": sorted(mentiongate.EXPERIENCERS),
            "certainties": sorted(mentiongate.CERTAINTIES),
            "refusals": refusals,
            "evidence": [
                "an unknown context value refuses naming candidates",
                "an unratified value refuses — four eyes, not two"]}


def _drill_declared_never_inferred():
    refusals = []
    m = _mention()
    del m["certainty"]
    try:
        mentiongate.classify_mention(m)
        refusals.append(None)
    except mentiongate.MentionError as exc:
        refusals.append(str(exc))
    good = all(refusals)
    return {"name": "mentions-are-declared-never-inferred",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "refusals": refusals,
            "evidence": [
                "a mention missing its certainty refuses naming the "
                "field — context is never guessed"]}


def _drill_negation_certainty_distinct():
    neg = mentiongate.counts_as_patient_fact(
        _mention(assertion="negated"))
    prob = mentiongate.counts_as_patient_fact(
        _mention(certainty="probable"))
    good = (not neg) and (not prob)
    return {"name": "negation-and-certainty-stay-distinct",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "evidence": [
                "a negated mention never counts as the condition",
                "a probable mention never counts as confirmed"]}


def _drill_family_never_counts():
    fam = mentiongate.counts_as_patient_fact(
        _mention(concept="breast cancer",
                 experiencer="family-member"))
    good = not fam
    return {"name": "family-history-never-counts-as-patient-fact",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "evidence": [
                "the mother's cancer stays the mother's — the "
                "affected person is explicit (AMIA 2015: 58.7% of "
                "free-text family mentions vs 5.2% structured)"]}


def _drill_spans_proof_obligations():
    refusals = []
    for span in ([5, 5], [9, 3], "10-22"):
        try:
            mentiongate.classify_mention(_mention(source_span=span))
            refusals.append(None)
        except mentiongate.MentionError as exc:
            refusals.append(str(exc))
    good = all(refusals) and len(refusals) == 3
    return {"name": "source-spans-are-proof-obligations",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "refusals": refusals,
            "evidence": [
                "empty, backwards and prose spans all refuse — a "
                "mention without a span is a rumour"]}


def _drill_live_nlp_unverified():
    return {"name": "live-nlp-context-unverified",
            "fate": "amber",
            "severity": "amber",
            "evidence": [
                "live clinical-NLP context accuracy is not "
                "independently adjudicated here — blinded review is "
                "required before any field leaves manual review"]}


def _drill_adoption_real():
    rep = mednlp.mention_context_report()
    good = (rep["engine"] == "mentiongate:" + mentiongate.VERSION
            and rep["patient_facts"] == ["hypertension"]
            and len(rep["held_out"]) == 3)
    return {"name": "adoption-real-mednlp-mention-context-report",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "report": rep,
            "evidence": [
                "mednlp computes its context census THROUGH "
                "mentiongate — adopted from birth"]}


def _drill_census():
    c = mentiongate.census()
    good = (c["assertion_count"] == 4
            and c["experiencer_count"] == 3
            and c["certainty_count"] == 3
            and not any(c["posture"].values()))
    return {"name": "census",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "census": c}


DRILLS = [
    _drill_closed_four_eyes,
    _drill_declared_never_inferred,
    _drill_negation_certainty_distinct,
    _drill_family_never_counts,
    _drill_spans_proof_obligations,
    _drill_live_nlp_unverified,
    _drill_adoption_real,
    _drill_census,
]

DOCTRINE = [
    "context is closed four-eyes data, never inferred",
    "a negated mention is evidence of absence, not presence",
    "family history never counts as a patient fact",
    "suspected and historical stay distinct from confirmed",
    "a mention without a span is a rumour",
    "absence is not a value",
]


def run_demo():
    body = {"demo": DEMO_VERSION,
            "generated_at": CLOCK,
            "mechanism": MECHANISM,
            "adapter": mentiongate.census(),
            "source": {"truth": TRUTH},
            "drills": [d() for d in DRILLS],
            "doctrine": DOCTRINE,
            "self_integrity": {"contract": "compact"}}
    return _stamp(body)


def main():
    payload = run_demo()
    payloadio.write_text(OUT, json.dumps(payload, indent=2,
                                         sort_keys=True) + "\n")
    return payload


if __name__ == "__main__":
    main()
