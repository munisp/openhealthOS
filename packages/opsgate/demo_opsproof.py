"""OpsProof demo (ADR-0151): opsgate's operations-evidence
rail. Ops areas are closed four-eyes data; coverage is
COMPUTED — a missing required kind refuses NAMED. A restore
drill REPLAYS the backup through an injected restorer and
byte-compares digests — a mismatch is NAMED. Live datacenter
variance is stated unverified.

Eight drills:
1. areas-are-closed-four-eyes-data
2. missing-kind-refuses-named
3. undeclared-kind-refuses
4. drill-replays-byte-identical
5. mismatch-is-named
6. live-datacenter-variance-unverified (amber)
7. adoption-real-shipgate-ops-evidence-report
8. census
"""

import hashlib
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "payloadio"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "opsgate"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "shipgate"))

import payloadio  # noqa: E402
import opsgate  # noqa: E402
import shipgate  # noqa: E402

DEMO_VERSION = "opsproof-demo@1.0.0"
CLOCK = "2026-12-31T00:00:00Z"
OUT = os.path.join(os.path.dirname(__file__), "..", "..", "apps",
                   "pwa", "opsproof.json")

DIGEST = "a" * 64
MANIFEST = {"name": "nightly-2026-12-31", "digest": DIGEST}
EVIDENCE = {"restore-drill": "drills/2026-12.json",
            "checksum-manifest": "manifests/nightly.json"}

MECHANISM = {
    "name": "opsgate-computed-coverage",
    "port": "packages/opsgate",
    "engine": "stdlib-exact — closed areas; coverage "
              "computed; drills replay through injected "
              "restorers",
    "pattern": "declare, cover, replay — a backup you have "
               "never restored is a rumor",
    "adopted_by": "shipgate ops-evidence-report — first "
                  "site, from the rail's demo wave",
}

TRUTH = {
    "drill_names": [
        "areas-are-closed-four-eyes-data",
        "missing-kind-refuses-named",
        "undeclared-kind-refuses",
        "drill-replays-byte-identical",
        "mismatch-is-named",
        "live-datacenter-variance-unverified",
        "adoption-real-shipgate-ops-evidence-report",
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


def _drill_areas_closed():
    a = opsgate.get_area("backup-restore")
    refusal = None
    try:
        opsgate.get_area("vibes-area")
    except opsgate.OpsError as exc:
        refusal = str(exc)
    good = (sorted(a["required"])
            == ["checksum-manifest", "restore-drill"]
            and refusal is not None and "vibes-area" in refusal)
    return {"name": "areas-are-closed-four-eyes-data",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "refusal": refusal,
            "evidence": [
                "ops areas are closed four-eyes data — an "
                "unknown area refuses NAMING candidates"]}


def _drill_missing_kind_refuses():
    refusal = None
    try:
        opsgate.audit_area(
            "backup-restore",
            {"checksum-manifest": "manifests/nightly.json"})
    except opsgate.OpsError as exc:
        refusal = str(exc)
    good = refusal is not None and "restore-drill" in refusal
    return {"name": "missing-kind-refuses-named",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "refusal": refusal,
            "evidence": [
                "a missing restore-drill is NAMED — coverage "
                "is computed, never asserted"]}


def _drill_undeclared_kind_refuses():
    refusal = None
    try:
        opsgate.audit_area("backup-restore",
                           dict(EVIDENCE, vibes="z"))
    except opsgate.OpsError as exc:
        refusal = str(exc)
    good = refusal is not None and "vibes" in refusal
    return {"name": "undeclared-kind-refuses",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "refusal": refusal,
            "evidence": [
                "undeclared evidence kinds refuse NAMED — "
                "prose is never absorbed"]}


def _drill_replay_identical():
    res = opsgate.restore_drill(
        MANIFEST, lambda m: {"digest": m["digest"]})
    good = (res["replay_identical"] is True
            and res["status"] == "RESTORED")
    return {"name": "drill-replays-byte-identical",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "result": res,
            "evidence": [
                "the drill REPLAYS the backup through an "
                "injected restorer and byte-compares — the "
                "checksum is the contract"]}


def _drill_mismatch_named():
    res = opsgate.restore_drill(
        MANIFEST, lambda m: {"digest": "b" * 64})
    good = (res["replay_identical"] is False
            and "nightly-2026-12-31" in res["mismatch"])
    return {"name": "mismatch-is-named",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "result": res,
            "evidence": [
                "a tampered restore is NAMED by backup — "
                "never averaged into a percentage"]}


def _drill_live_variance_unverified():
    return {"name": "live-datacenter-variance-unverified",
            "fate": "amber",
            "severity": "amber",
            "evidence": [
                "fidelity of these drills against live "
                "datacenter failure modes is not "
                "independently verified here — stated, "
                "never claimed"]}


def _drill_adoption_real():
    rep = shipgate.ops_evidence_report()
    good = (rep["engine"] == "opsgate:" + opsgate.VERSION
            and rep["coverage"]["status"] == "COVERED"
            and rep["drill"]["replay_identical"] is True
            and rep["mismatch"]["replay_identical"] is False)
    return {"name": "adoption-real-shipgate-ops-evidence-report",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "report": rep,
            "evidence": [
                "shipgate audits coverage and replays its "
                "fixture backup THROUGH opsgate — adopted "
                "from birth"]}


def _drill_census():
    c = opsgate.census()
    good = (c["area_count"] == 4 and c["kind_count"] == 4
            and not any(c["posture"].values()))
    return {"name": "census",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "census": c}


DRILLS = [
    _drill_areas_closed,
    _drill_missing_kind_refuses,
    _drill_undeclared_kind_refuses,
    _drill_replay_identical,
    _drill_mismatch_named,
    _drill_live_variance_unverified,
    _drill_adoption_real,
    _drill_census,
]

DOCTRINE = [
    "a backup you have never restored is a rumor",
    "coverage is computed, never asserted",
    "a mismatch is named, never averaged",
    "the restorer is injected — never ambient",
    "ops areas are closed four-eyes data",
    "absence is not a value",
]


def run_demo():
    body = {"demo": DEMO_VERSION,
            "generated_at": CLOCK,
            "mechanism": MECHANISM,
            "adapter": opsgate.census(),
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
