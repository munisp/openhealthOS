"""PackProof demo (ADR-0148): regpack's compliance
evidence-pack rail. Frameworks are closed four-eyes data;
every requirement must point at verifiable evidence — a hole
REFUSES NAMED, never waived. The pack is DRAFT: it assembles
evidence, it certifies nothing. Live regulator review is
stated unverified.

Eight drills:
1. frameworks-are-closed-four-eyes-data
2. hole-refuses-named
3. undeclared-evidence-refuses
4. pack-is-deterministic-byte-identical
5. verification-is-four-eyes
6. live-regulator-review-unverified (amber)
7. adoption-real-proofindex-compliance-pack-report
8. census
"""

import hashlib
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "payloadio"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "regpack"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "proofindex"))

import payloadio  # noqa: E402
import regpack  # noqa: E402
import proofindex  # noqa: E402

DEMO_VERSION = "packproof-demo@1.0.0"
CLOCK = "2026-12-31T00:00:00Z"
OUT = os.path.join(os.path.dirname(__file__), "..", "..", "apps",
                   "pwa", "packproof.json")

EVIDENCE = {"consent-records": "apps/pwa/consentproof.json",
            "data-minimization": "apps/pwa/limitproof.json",
            "breach-notification": "apps/pwa/limitproof.json",
            "subject-access": "apps/pwa/archeproof.json"}

MECHANISM = {
    "name": "regpack-evidence-packs",
    "port": "packages/regpack",
    "engine": "stdlib-exact — closed frameworks, computed "
              "coverage, DRAFT packs",
    "pattern": "declare, map, assemble — a pack with a hole "
               "is not a pack",
    "adopted_by": "proofindex compliance-pack-report — "
                  "first site, from the rail's demo wave",
}

TRUTH = {
    "drill_names": [
        "frameworks-are-closed-four-eyes-data",
        "hole-refuses-named",
        "undeclared-evidence-refuses",
        "pack-is-deterministic-byte-identical",
        "verification-is-four-eyes",
        "live-regulator-review-unverified",
        "adoption-real-proofindex-compliance-pack-report",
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


def _drill_frameworks_closed():
    fw = regpack.get_framework("ndpc-2023")
    refusal = None
    try:
        regpack.get_framework("hipaa")
    except regpack.RegpackError as exc:
        refusal = str(exc)
    good = (len(fw["requirements"]) == 4
            and refusal is not None and "hipaa" in refusal)
    return {"name": "frameworks-are-closed-four-eyes-data",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "refusal": refusal,
            "evidence": [
                "frameworks are closed four-eyes data — an "
                "unknown framework refuses NAMING candidates"]}


def _drill_hole_refuses():
    partial = {k: v for k, v in EVIDENCE.items()
               if k != "breach-notification"}
    refusal = None
    try:
        regpack.assemble("ndpc-2023", partial)
    except regpack.RegpackError as exc:
        refusal = str(exc)
    good = (refusal is not None
            and "breach-notification" in refusal)
    return {"name": "hole-refuses-named",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "refusal": refusal,
            "evidence": [
                "a pack with a hole is not a pack — the "
                "uncovered requirement is NAMED, never waived"]}


def _drill_undeclared_refuses():
    refusal = None
    try:
        regpack.assemble("ndpc-2023",
                         dict(EVIDENCE,
                              **{"vibes": "apps/pwa/x.json"}))
    except regpack.RegpackError as exc:
        refusal = str(exc)
    good = refusal is not None and "vibes" in refusal
    return {"name": "undeclared-evidence-refuses",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "refusal": refusal,
            "evidence": [
                "evidence for an undeclared requirement "
                "refuses NAMED — prose is never absorbed"]}


def _drill_pack_deterministic():
    a = regpack.assemble("ndpc-2023", EVIDENCE)
    b = regpack.assemble("ndpc-2023",
                         dict(reversed(list(EVIDENCE.items()))))
    good = (a["pack_digest"] == b["pack_digest"]
            and a["status"] == "DRAFT" and a["commits"] == 0)
    return {"name": "pack-is-deterministic-byte-identical",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "pack_digest": a["pack_digest"],
            "replay_identical": a["pack_digest"]
            == b["pack_digest"],
            "evidence": [
                "the same evidence yields a byte-identical "
                "pack digest — and a DRAFT certifies nothing"]}


def _drill_verification_four_eyes():
    pack = regpack.assemble("ndpc-2023", EVIDENCE)
    refusal = None
    try:
        regpack.verify_pack(pack, preparer="a", reviewer="a")
    except regpack.RegpackError as exc:
        refusal = str(exc)
    ok = regpack.verify_pack(pack, preparer="a", reviewer="b")
    good = refusal is not None and ok["overridden"] is False
    return {"name": "verification-is-four-eyes",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "refusal": refusal, "verified": ok,
            "evidence": [
                "self-review refuses; distinct eyes verify "
                "with overridden False"]}


def _drill_live_review_unverified():
    return {"name": "live-regulator-review-unverified",
            "fate": "amber",
            "severity": "amber",
            "evidence": [
                "acceptance by NDPC/MDCN/NHIA reviewers is "
                "not independently verified here — the pack "
                "is DRAFT, stated never claimed"]}


def _drill_adoption_real():
    rep = proofindex.compliance_pack_report()
    good = (rep["engine"] == "regpack:" + regpack.VERSION
            and rep["pack"]["counts"]["requirements"] == 4
            and "breach-notification" in rep["hole_refusal"])
    return {"name": "adoption-real-proofindex-compliance-pack-report",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "report": rep,
            "evidence": [
                "proofindex assembles the NDPC fixture pack "
                "THROUGH regpack — adopted from birth"]}


def _drill_census():
    c = regpack.census()
    good = (c["framework_count"] == 3
            and c["requirement_count"] == 8
            and not any(c["posture"].values()))
    return {"name": "census",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "census": c}


DRILLS = [
    _drill_frameworks_closed,
    _drill_hole_refuses,
    _drill_undeclared_refuses,
    _drill_pack_deterministic,
    _drill_verification_four_eyes,
    _drill_live_review_unverified,
    _drill_adoption_real,
    _drill_census,
]

DOCTRINE = [
    "a pack with a hole is not a pack",
    "a DRAFT certifies nothing",
    "coverage is computed, never waived",
    "frameworks are closed four-eyes data",
    "verification is four eyes, not two",
    "absence is not a value",
]


def run_demo():
    body = {"demo": DEMO_VERSION,
            "generated_at": CLOCK,
            "mechanism": MECHANISM,
            "adapter": regpack.census(),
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
