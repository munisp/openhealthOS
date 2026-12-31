"""GuideProof demo (ADR-0141): guidegate's guideline-
concordance rail. Guidelines are closed four-eyes data; a
recommendation is DRAFT and must cite its section verbatim —
paraphrase refuses. Concordance is COMPUTED against a record's
performed sections: concordant, deviant NAMED, or unknown.
Live guideline-text fidelity is stated unverified.

Eight drills:
1. guidelines-are-closed-four-eyes-data
2. paraphrase-is-not-evidence
3. concordance-is-computed-never-inferred
4. unratified-action-refuses-named
5. verification-is-four-eyes
6. live-guideline-text-unverified (amber)
7. adoption-real-cdshooks-guideline-concordance-report
8. census
"""

import hashlib
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "payloadio"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "guidegate"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "cdshooks"))

import payloadio  # noqa: E402
import guidegate  # noqa: E402
import cdshooks  # noqa: E402

DEMO_VERSION = "guideproof-demo@1.0.0"
CLOCK = "2026-12-31T00:00:00Z"
OUT = os.path.join(os.path.dirname(__file__), "..", "..", "apps",
                   "pwa", "guideproof.json")

MECHANISM = {
    "name": "guidegate-verbatim-concordance",
    "port": "packages/guidegate",
    "engine": "stdlib-exact — ratified sections carry verbatim "
              "text; concordance is computed, never inferred",
    "pattern": "declare, cite, compute — a recommendation you "
               "cannot quote is an opinion",
    "adopted_by": "cdshooks guideline-concordance-report — "
                  "first site, from the rail's demo wave",
}

TRUTH = {
    "drill_names": [
        "guidelines-are-closed-four-eyes-data",
        "paraphrase-is-not-evidence",
        "concordance-is-computed-never-inferred",
        "unratified-action-refuses-named",
        "verification-is-four-eyes",
        "live-guideline-text-unverified",
        "adoption-real-cdshooks-guideline-concordance-report",
        "census",
    ],
    "severities": ["green", "green", "green", "green", "green",
                   "amber", "green", "green"],
}


def _stamp(body):
    packed = json.dumps(body, sort_keys=True,
                        separators=(",", ":")).encode()
    body["sha256"] = hashlib.sha256(packed).hexdigest()
    return body


def _drill_guidelines_closed():
    g = guidegate.get_guideline("who-anc-2026")
    refusal = None
    try:
        guidegate.get_guideline("nppes-2026")
    except guidegate.GuideError as exc:
        refusal = str(exc)
    good = (len(g["ratified_by"]) >= 2 and refusal is not None
            and "nppes-2026" in refusal
            and "who-anc-2026" in refusal)
    return {"name": "guidelines-are-closed-four-eyes-data",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "refusal": refusal,
            "evidence": [
                "the registry is closed four-eyes data — an "
                "unknown guideline refuses NAMING the "
                "candidates; absence is not a value"]}


def _drill_paraphrase_refuses():
    verbatim = guidegate.GUIDELINES["who-anc-2026"]["sections"]["anc-ifa"]
    draft = guidegate.propose_recommendation(
        "who-anc-2026", "anc-ifa", verbatim)
    refusal = None
    try:
        guidegate.propose_recommendation(
            "who-anc-2026", "anc-ifa", "iron tablets daily")
    except guidegate.GuideError as exc:
        refusal = str(exc)
    good = (draft["status"] == "DRAFT" and refusal is not None
            and "paraphrase" in refusal)
    return {"name": "paraphrase-is-not-evidence",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "draft": draft, "refusal": refusal,
            "evidence": [
                "the verbatim citation lands a DRAFT — it "
                "commits nothing",
                "the paraphrase refuses NAMING the section — "
                "a recommendation you cannot quote is an "
                "opinion"]}


def _drill_concordance_computed():
    conc = guidegate.concordance(["anc-ifa"], "who-anc-2026")
    good = (conc["verdict"] == "deviant"
            and conc["deviant_sections"] == ["anc-8-contacts"]
            and conc["counts"]["performed"] == 1)
    return {"name": "concordance-is-computed-never-inferred",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "concordance": conc,
            "evidence": [
                "deviance is NAMED by section — performed and "
                "missing are computed sets, never vibes"]}


def _drill_unratified_action_refuses():
    refusal = None
    try:
        guidegate.concordance(["vibes"], "who-anc-2026")
    except guidegate.GuideError as exc:
        refusal = str(exc)
    good = refusal is not None and "vibes" in refusal
    return {"name": "unratified-action-refuses-named",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "refusal": refusal,
            "evidence": [
                "a performed section outside the ratified "
                "guideline refuses NAMED — unknown actions are "
                "never absorbed"]}


def _drill_verification_four_eyes():
    conc = guidegate.concordance(["anc-ifa"], "who-anc-2026")
    refusal = None
    try:
        guidegate.verify_concordance(
            conc, reporter="dr-ayo", auditor="dr-ayo")
    except guidegate.GuideError as exc:
        refusal = str(exc)
    ok = guidegate.verify_concordance(
        conc, reporter="dr-ayo", auditor="dr-funke")
    good = (refusal is not None and "four eyes" in refusal
            and ok["overridden"] is False)
    return {"name": "verification-is-four-eyes",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "refusal": refusal, "verified": ok,
            "evidence": [
                "self-audit refuses; distinct eyes verify with "
                "overridden False"]}


def _drill_live_text_unverified():
    return {"name": "live-guideline-text-unverified",
            "fate": "amber",
            "severity": "amber",
            "evidence": [
                "fidelity against the published WHO guideline "
                "PDF is not independently verified here — "
                "stated, never claimed"]}


def _drill_adoption_real():
    rep = cdshooks.guideline_concordance_report()
    good = (rep["engine"] == "guidegate:" + guidegate.VERSION
            and rep["concordance"]["verdict"] == "deviant"
            and "paraphrase" in rep["paraphrase_refusal"])
    return {"name": "adoption-real-cdshooks-guideline-concordance-report",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "report": rep,
            "evidence": [
                "cdshooks scores its fixture ANC record THROUGH "
                "guidegate — adopted from birth"]}


def _drill_census():
    c = guidegate.census()
    good = (c["guideline_count"] == 2
            and not any(c["posture"].values()))
    return {"name": "census",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "census": c}


DRILLS = [
    _drill_guidelines_closed,
    _drill_paraphrase_refuses,
    _drill_concordance_computed,
    _drill_unratified_action_refuses,
    _drill_verification_four_eyes,
    _drill_live_text_unverified,
    _drill_adoption_real,
    _drill_census,
]

DOCTRINE = [
    "a recommendation you cannot quote is an opinion",
    "paraphrase is not evidence",
    "concordance is computed — deviance is named, never inferred",
    "verification is four eyes, not two",
    "a DRAFT commits nothing",
    "absence is not a value",
]


def run_demo():
    body = {"demo": DEMO_VERSION,
            "generated_at": CLOCK,
            "mechanism": MECHANISM,
            "adapter": guidegate.census(),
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
