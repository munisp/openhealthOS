"""A11yProof demo (ADR-0153): a11ygate's accessibility rail.
WCAG criteria are closed four-eyes data; surface coverage is
COMPUTED — a missing criterion refuses NAMED. Contrast is a
computed ratio against a pinned 4.5 AA floor — a failing
pair refuses NAMED with ratio and floor. Live assistive-
technology behavior is stated unverified.

Eight drills:
1. criteria-are-closed-four-eyes-data
2. missing-criterion-refuses-named
3. undeclared-criterion-refuses
4. contrast-computed-not-declared
5. failing-pair-named-with-ratio
6. live-screen-reader-behavior-unverified (amber)
7. adoption-real-shipgate-a11y-report
8. census
"""

import hashlib
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "payloadio"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "a11ygate"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "shipgate"))

import payloadio  # noqa: E402
import a11ygate  # noqa: E402
import shipgate  # noqa: E402

DEMO_VERSION = "a11yproof-demo@1.0.0"
CLOCK = "2027-01-01T00:00:00Z"
OUT = os.path.join(os.path.dirname(__file__), "..", "..", "apps",
                   "pwa", "a11yproof.json")

EVIDENCE = {c: "audits/pwa-hub/%s.md" % c for c in a11ygate.CRITERIA}

MECHANISM = {
    "name": "a11ygate-computed-coverage",
    "port": "packages/a11ygate",
    "engine": "stdlib-exact — closed criteria; coverage "
              "computed; contrast a computed ratio",
    "pattern": "declare, cover, compute — a platform that "
               "cannot prove it is usable by everyone is not "
               "world-class",
    "adopted_by": "shipgate a11y-report — first site, from "
                  "the rail's demo wave",
}

TRUTH = {
    "drill_names": [
        "criteria-are-closed-four-eyes-data",
        "missing-criterion-refuses-named",
        "undeclared-criterion-refuses",
        "contrast-computed-not-declared",
        "failing-pair-named-with-ratio",
        "live-screen-reader-behavior-unverified",
        "adoption-real-shipgate-a11y-report",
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


def _drill_criteria_closed():
    c = a11ygate.get_criterion("contrast-minimum")
    refusal = None
    try:
        a11ygate.get_criterion("vibes")
    except a11ygate.A11yError as exc:
        refusal = str(exc)
    good = (c["wcag"] == "1.4.3" and len(c["ratified_by"]) == 2
            and refusal is not None and "vibes" in refusal)
    return {"name": "criteria-are-closed-four-eyes-data",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "refusal": refusal,
            "evidence": [
                "6 WCAG criteria, each ratified by two named "
                "eyes — an unknown criterion refuses NAMED"]}


def _drill_missing_refuses():
    ev = {k: v for k, v in EVIDENCE.items()
          if k != "focus-visible"}
    refusal = None
    try:
        a11ygate.audit_surface("pwa-hub", ev)
    except a11ygate.A11yError as exc:
        refusal = str(exc)
    good = refusal is not None and "focus-visible" in refusal
    return {"name": "missing-criterion-refuses-named",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "refusal": refusal,
            "evidence": [
                "coverage is computed, never asserted — a "
                "missing criterion refuses NAMED"]}


def _drill_undeclared_refuses():
    refusal = None
    try:
        a11ygate.audit_surface("pwa-hub",
                               dict(EVIDENCE, vibes="z"))
    except a11ygate.A11yError as exc:
        refusal = str(exc)
    good = refusal is not None and "vibes" in refusal
    return {"name": "undeclared-criterion-refuses",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "refusal": refusal,
            "evidence": [
                "undeclared criteria refuse NAMED — prose is "
                "never absorbed"]}


def _drill_contrast_computed():
    res = a11ygate.contrast("#000000", "#ffffff")
    good = res["ratio"] == 21.0 and res["aa_normal"] is True
    return {"name": "contrast-computed-not-declared",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "result": res,
            "evidence": [
                "contrast is a computed WCAG ratio — never a "
                "designer's adjective"]}


def _drill_failing_pair_named():
    refusal = None
    try:
        a11ygate.contrast_gate("#777777", "#ffffff")
    except a11ygate.A11yError as exc:
        refusal = str(exc)
    good = (refusal is not None and "4.48" in refusal
            and "4.5" in refusal)
    return {"name": "failing-pair-named-with-ratio",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "refusal": refusal,
            "evidence": [
                "a failing pair refuses NAMED with its ratio "
                "and the floor — never shipped quietly"]}


def _drill_live_at_unverified():
    return {"name": "live-screen-reader-behavior-unverified",
            "fate": "amber",
            "severity": "amber",
            "evidence": [
                "behavior against live screen readers and "
                "assistive technology is not independently "
                "verified here — stated, never claimed"]}


def _drill_adoption_real():
    rep = shipgate.a11y_report()
    good = (rep["engine"] == "a11ygate:" + a11ygate.VERSION
            and rep["coverage"]["status"] == "COVERED"
            and rep["passing_pair"]["aa_normal"] is True
            and "4.48" in rep["named_failure"])
    return {"name": "adoption-real-shipgate-a11y-report",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "report": rep,
            "evidence": [
                "shipgate audits coverage and gates contrast "
                "THROUGH a11ygate — adopted from birth"]}


def _drill_census():
    c = a11ygate.census()
    good = (c["criterion_count"] == 6
            and c["contrast_floor"] == 4.5
            and not any(c["posture"].values()))
    return {"name": "census",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "census": c}


DRILLS = [
    _drill_criteria_closed,
    _drill_missing_refuses,
    _drill_undeclared_refuses,
    _drill_contrast_computed,
    _drill_failing_pair_named,
    _drill_live_at_unverified,
    _drill_adoption_real,
    _drill_census,
]

DOCTRINE = [
    "a platform unusable by some is not world-class",
    "coverage is computed, never asserted",
    "contrast is a computed ratio, never an adjective",
    "a failing pair is named with ratio and floor",
    "criteria are closed four-eyes data",
    "absence is not a value",
]


def run_demo():
    body = {"demo": DEMO_VERSION,
            "generated_at": CLOCK,
            "mechanism": MECHANISM,
            "adapter": a11ygate.census(),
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
