"""HuskProof demo (ADR-0156): huskgate's bundle-integrity
rail. Native shells bundle the PWA; the bundle digest must
byte-match the shipped PWA digest — drift is NAMED by
shell, never re-bundled silently. Live store binary
fidelity is stated unverified.

Eight drills:
1. shells-are-closed-four-eyes-data
2. undeclared-shell-refuses
3. bad-digest-refuses
4. bundle-byte-identical-verified
5. drift-named-by-shell
6. live-store-binary-fidelity-unverified (amber)
7. adoption-real-appmarket-shell-integrity-report
8. census
"""

import hashlib
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "payloadio"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "huskgate"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "appmarket"))

import payloadio  # noqa: E402
import huskgate  # noqa: E402
import appmarket  # noqa: E402

DEMO_VERSION = "huskproof-demo@1.0.0"
CLOCK = "2027-01-01T00:00:00Z"
OUT = os.path.join(os.path.dirname(__file__), "..", "..", "apps",
                   "pwa", "huskproof.json")

DIGEST = "a" * 64
OTHER = "b" * 64

MECHANISM = {
    "name": "huskgate-byte-compared-bundles",
    "port": "packages/huskgate",
    "engine": "stdlib-exact — closed shells; bundle digests "
              "byte-compared against the PWA",
    "pattern": "declare, bundle, byte-compare — a shell that "
               "bundles bytes it cannot prove wraps a rumor",
    "adopted_by": "appmarket shell-integrity-report — first "
                  "site, from the rail's demo wave",
}

TRUTH = {
    "drill_names": [
        "shells-are-closed-four-eyes-data",
        "undeclared-shell-refuses",
        "bad-digest-refuses",
        "bundle-byte-identical-verified",
        "drift-named-by-shell",
        "live-store-binary-fidelity-unverified",
        "adoption-real-appmarket-shell-integrity-report",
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


def _drill_shells_closed():
    sh = huskgate.get_shell("android-shell")
    refusal = None
    try:
        huskgate.get_shell("windows-shell")
    except huskgate.HuskError as exc:
        refusal = str(exc)
    good = ("bundle-pwa.sh" in sh["bundle_script"]
            and refusal is not None
            and "windows-shell" in refusal)
    return {"name": "shells-are-closed-four-eyes-data",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "refusal": refusal,
            "evidence": [
                "2 native shells, each ratified by two named "
                "eyes — an unknown shell refuses NAMED"]}


def _drill_undeclared_shell_refuses():
    refusal = None
    try:
        huskgate.audit_shells(
            {"android-shell": {"pwa": DIGEST, "bundle": DIGEST},
             "ios-shell": {"pwa": DIGEST, "bundle": DIGEST},
             "vibes-shell": {"pwa": DIGEST, "bundle": DIGEST}})
    except huskgate.HuskError as exc:
        refusal = str(exc)
    good = refusal is not None and "vibes-shell" in refusal
    return {"name": "undeclared-shell-refuses",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "refusal": refusal,
            "evidence": [
                "an undeclared shell refuses NAMED — prose "
                "is never absorbed"]}


def _drill_bad_digest_refuses():
    refusal = None
    try:
        huskgate.verify_bundle("android-shell", DIGEST, "nothex")
    except huskgate.HuskError as exc:
        refusal = str(exc)
    good = refusal is not None and "64 hex" in refusal
    return {"name": "bad-digest-refuses",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "refusal": refusal,
            "evidence": [
                "a digest is 64 hex chars — prose digests "
                "refuse"]}


def _drill_byte_identical():
    res = huskgate.verify_bundle("android-shell",
                                 DIGEST, DIGEST)
    good = res["identical"] is True \
        and res["status"] == "VERIFIED"
    return {"name": "bundle-byte-identical-verified",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "result": res,
            "evidence": [
                "the bundle digest byte-matches the PWA — "
                "the checksum is the contract"]}


def _drill_drift_named():
    res = huskgate.verify_bundle("ios-shell", DIGEST, OTHER)
    good = (res["identical"] is False
            and res["status"] == "DRIFT"
            and "ios-shell" in res["named"])
    return {"name": "drift-named-by-shell",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "result": res,
            "evidence": [
                "a drifting bundle is NAMED by shell — never "
                "re-bundled silently"]}


def _drill_live_store_unverified():
    return {"name": "live-store-binary-fidelity-unverified",
            "fate": "amber",
            "severity": "amber",
            "evidence": [
                "fidelity of store-distributed binaries "
                "against these fixture digests is not "
                "independently verified here — stated, never "
                "claimed"]}


def _drill_adoption_real():
    rep = appmarket.shell_integrity_report()
    good = (rep["engine"] == "huskgate:" + huskgate.VERSION
            and rep["verified"]["status"] == "VERIFIED"
            and rep["drift"]["identical"] is False
            and "ios-shell" in rep["drift"]["named"])
    return {"name": "adoption-real-appmarket-shell-integrity-report",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "report": rep,
            "evidence": [
                "appmarket verifies bundles and names drift "
                "THROUGH huskgate — adopted from birth"]}


def _drill_census():
    c = huskgate.census()
    good = (c["shell_count"] == 2
            and not any(c["posture"].values()))
    return {"name": "census",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "census": c}


DRILLS = [
    _drill_shells_closed,
    _drill_undeclared_shell_refuses,
    _drill_bad_digest_refuses,
    _drill_byte_identical,
    _drill_drift_named,
    _drill_live_store_unverified,
    _drill_adoption_real,
    _drill_census,
]

DOCTRINE = [
    "a shell that bundles bytes it cannot prove wraps a rumor",
    "the checksum is the contract",
    "drift is named by shell, never re-bundled silently",
    "shells are closed four-eyes data",
    "digests are 64 hex, never prose",
    "absence is not a value",
]


def run_demo():
    body = {"demo": DEMO_VERSION,
            "generated_at": CLOCK,
            "mechanism": MECHANISM,
            "adapter": huskgate.census(),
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
