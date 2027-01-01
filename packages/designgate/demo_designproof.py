"""DesignProof demo (ADR-0154): designgate's token rail.
Tokens are closed four-eyes data; the theme digest is
computed over the canonical set; drift is NAMED by token.
Token contrast is verified THROUGH a11ygate — a seam
adopted by its own estate. Live rendered pixels are stated
unverified.

Eight drills:
1. tokens-are-closed-four-eyes-data
2. theme-drift-named-by-token
3. undeclared-token-refuses
4. digest-byte-identical-across-runs
5. contrast-through-a11ygate-seam
6. live-rendered-contrast-unverified (amber)
7. adoption-real-shipgate-design-report
8. census
"""

import hashlib
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "payloadio"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "designgate"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "shipgate"))

import payloadio  # noqa: E402
import designgate  # noqa: E402
import shipgate  # noqa: E402

DEMO_VERSION = "designproof-demo@1.0.0"
CLOCK = "2027-01-01T00:00:00Z"
OUT = os.path.join(os.path.dirname(__file__), "..", "..", "apps",
                   "pwa", "designproof.json")

DECLARED = {k: v["value"] for k, v in designgate.TOKENS.items()}

MECHANISM = {
    "name": "designgate-canonical-theme",
    "port": "packages/designgate",
    "engine": "stdlib-exact — closed tokens; digest computed "
              "over the canonical set; contrast THROUGH "
              "a11ygate",
    "pattern": "declare, digest, verify — a theme you cannot "
               "re-derive is a rumor",
    "adopted_by": "shipgate design-report — first site, from "
                  "the rail's demo wave",
}

TRUTH = {
    "drill_names": [
        "tokens-are-closed-four-eyes-data",
        "theme-drift-named-by-token",
        "undeclared-token-refuses",
        "digest-byte-identical-across-runs",
        "contrast-through-a11ygate-seam",
        "live-rendered-contrast-unverified",
        "adoption-real-shipgate-design-report",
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


def _drill_tokens_closed():
    t = designgate.get_token("color-accent")
    refusal = None
    try:
        designgate.get_token("color-vibes")
    except designgate.DesignError as exc:
        refusal = str(exc)
    good = (t["value"] == "#1b5e20"
            and len(t["ratified_by"]) == 2
            and refusal is not None and "color-vibes" in refusal)
    return {"name": "tokens-are-closed-four-eyes-data",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "refusal": refusal,
            "evidence": [
                "6 design tokens, each ratified by two named "
                "eyes — an unknown token refuses NAMED"]}


def _drill_drift_named():
    refusal = None
    try:
        designgate.verify_theme(
            dict(DECLARED, **{"color-accent": "#0000ff"}))
    except designgate.DesignError as exc:
        refusal = str(exc)
    good = refusal is not None and "color-accent" in refusal
    return {"name": "theme-drift-named-by-token",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "refusal": refusal,
            "evidence": [
                "drift is NAMED by token — the checksum is "
                "the contract"]}


def _drill_undeclared_refuses():
    refusal = None
    try:
        designgate.verify_theme(dict(DECLARED,
                                     **{"color-vibes": "#fff"}))
    except designgate.DesignError as exc:
        refusal = str(exc)
    good = refusal is not None and "color-vibes" in refusal
    return {"name": "undeclared-token-refuses",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "refusal": refusal,
            "evidence": [
                "undeclared tokens refuse NAMED — prose is "
                "never absorbed"]}


def _drill_digest_identical():
    a = designgate.theme_digest()
    b = designgate.theme_digest()
    good = a == b and len(a) == 64
    return {"name": "digest-byte-identical-across-runs",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "digest": a,
            "evidence": [
                "the theme digest is computed over the "
                "canonical token set — byte-identical across "
                "runs"]}


def _drill_contrast_seam():
    rep = designgate.token_contrast_report()
    good = (rep["all_pass"] is True
            and len(rep["checks"]) == 3
            and "a11ygate@" in rep["engine"])
    return {"name": "contrast-through-a11ygate-seam",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "report": rep,
            "evidence": [
                "every token contrast pair is gated THROUGH "
                "a11ygate — a seam adopted by its own estate"]}


def _drill_live_pixels_unverified():
    return {"name": "live-rendered-contrast-unverified",
            "fate": "amber",
            "severity": "amber",
            "evidence": [
                "fidelity of token ratios against live "
                "rendered pixels on real devices is not "
                "independently verified here — stated, never "
                "claimed"]}


def _drill_adoption_real():
    rep = shipgate.design_report()
    good = (rep["engine"] == "designgate:" + designgate.VERSION
            and rep["verified"]["status"] == "VERIFIED"
            and "color-accent" in rep["drift_refusal"]
            and rep["contrast"]["all_pass"] is True)
    return {"name": "adoption-real-shipgate-design-report",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "report": rep,
            "evidence": [
                "shipgate verifies the theme and names drift "
                "THROUGH designgate — adopted from birth"]}


def _drill_census():
    c = designgate.census()
    good = (c["token_count"] == 6 and len(c["theme_digest"]) == 64
            and not any(c["posture"].values()))
    return {"name": "census",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "census": c}


DRILLS = [
    _drill_tokens_closed,
    _drill_drift_named,
    _drill_undeclared_refuses,
    _drill_digest_identical,
    _drill_contrast_seam,
    _drill_live_pixels_unverified,
    _drill_adoption_real,
    _drill_census,
]

DOCTRINE = [
    "a theme you cannot re-derive is a rumor",
    "the checksum is the contract",
    "drift is named by token, never absorbed",
    "contrast is verified THROUGH a11ygate",
    "tokens are closed four-eyes data",
    "absence is not a value",
]


def run_demo():
    body = {"demo": DEMO_VERSION,
            "generated_at": CLOCK,
            "mechanism": MECHANISM,
            "adapter": designgate.census(),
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
