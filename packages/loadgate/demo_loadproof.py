"""LoadProof demo (ADR-0149): loadgate's load-evidence rail.
Profiles are closed four-eyes data with declared event counts,
throughput floors, and p99 ceilings. fn and clock are INJECTED
callables — ambient time refuses. A miss escalates NAMED,
never averaged away. Live infrastructure variance is stated
unverified.

Eight drills:
1. profiles-are-closed-four-eyes-data
2. clock-is-injected-never-ambient
3. miss-escalates-named
4. throughput-is-computed-data
5. within-profile-passes-clean
6. live-infrastructure-variance-unverified (amber)
7. adoption-real-trialmatch-cohort-load-report
8. census
"""

import hashlib
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "payloadio"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "loadgate"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "trialmatch"))

import payloadio  # noqa: E402
import loadgate  # noqa: E402
import trialmatch  # noqa: E402

DEMO_VERSION = "loadproof-demo@1.0.0"
CLOCK = "2026-12-31T00:00:00Z"
OUT = os.path.join(os.path.dirname(__file__), "..", "..", "apps",
                   "pwa", "loadproof.json")

MECHANISM = {
    "name": "loadgate-injected-evidence",
    "port": "packages/loadgate",
    "engine": "stdlib-exact — injected fn and clock; eps "
              "computed from declared events",
    "pattern": "declare, inject, measure — a throughput "
               "claim without a replayable run is marketing",
    "adopted_by": "trialmatch cohort-load-report — first "
                  "site, from the rail's demo wave",
}

TRUTH = {
    "drill_names": [
        "profiles-are-closed-four-eyes-data",
        "clock-is-injected-never-ambient",
        "miss-escalates-named",
        "throughput-is-computed-data",
        "within-profile-passes-clean",
        "live-infrastructure-variance-unverified",
        "adoption-real-trialmatch-cohort-load-report",
        "census",
    ],
    "severities": ["green", "green", "green", "green", "green",
                   "amber", "green", "green"],
}


def _noop(events):
    return events


def _stamp(body):
    packed = json.dumps(body, sort_keys=True,
                        separators=(",", ":")).encode()
    body["sha256"] = hashlib.sha256(packed).hexdigest()
    return body


def _drill_profiles_closed():
    p = loadgate.get_profile("cohort-replay-100k")
    refusal = None
    try:
        loadgate.get_profile("vibes-storm")
    except loadgate.LoadError as exc:
        refusal = str(exc)
    good = (p["events"] == 100000 and p["samples"] == 3
            and refusal is not None and "vibes-storm" in refusal)
    return {"name": "profiles-are-closed-four-eyes-data",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "refusal": refusal,
            "evidence": [
                "profiles are closed four-eyes data — an "
                "unknown profile refuses NAMING candidates"]}


def _drill_clock_injected():
    refusal = None
    try:
        loadgate.run_load("payload-write-10k", _noop, "now")
    except loadgate.LoadError as exc:
        refusal = str(exc)
    good = refusal is not None and "injected" in refusal
    return {"name": "clock-is-injected-never-ambient",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "refusal": refusal,
            "evidence": [
                "fn and clock are injected callables — "
                "ambient time refuses; a load run is a "
                "deterministic function"]}


def _drill_miss_escalates():
    ticks = iter(range(0, 6000, 1000))
    res = loadgate.run_load("mesh-sync-1k-chw", _noop,
                            lambda: next(ticks))
    good = (res["within_profile"] is False
            and "mesh-sync-1k-chw" in res["escalation"]
            and str(res["floor_eps"]) in res["escalation"])
    return {"name": "miss-escalates-named",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "result": res,
            "evidence": [
                "a miss escalates NAMING profile, floor, and "
                "observed — never averaged away"]}


def _drill_throughput_computed():
    ticks = iter(range(0, 60, 10))  # 10ms per 10k events
    res = loadgate.run_load("payload-write-10k", _noop,
                            lambda: next(ticks))
    good = (res["min_eps_observed"] == 1000.0
            and len(res["elapsed_ms"]) == 3
            and res["within_profile"] is True)
    return {"name": "throughput-is-computed-data",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "result": res,
            "evidence": [
                "eps is events over elapsed — declared counts, "
                "injected clock, computed rates"]}


def _drill_within_profile():
    ticks = iter(range(0, 300, 50))  # 50ms per 100k events
    res = loadgate.run_load("cohort-replay-100k", _noop,
                            lambda: next(ticks))
    good = (res["within_profile"] is True
            and "escalation" not in res)
    return {"name": "within-profile-passes-clean",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "result": res,
            "evidence": [
                "a clean run reports within_profile with no "
                "escalation — the gate distinguishes"]}


def _drill_live_variance_unverified():
    return {"name": "live-infrastructure-variance-unverified",
            "fate": "amber",
            "severity": "amber",
            "evidence": [
                "fidelity of these floors against production "
                "infrastructure in low-resource deployments "
                "is not independently verified here — stated, "
                "never claimed"]}


def _drill_adoption_real():
    rep = trialmatch.cohort_load_report()
    good = (rep["engine"] == "loadgate:" + loadgate.VERSION
            and rep["result"]["profile"] == "cohort-replay-100k"
            and rep["result"]["within_profile"] is True)
    return {"name": "adoption-real-trialmatch-cohort-load-report",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "report": rep,
            "evidence": [
                "trialmatch measures its cohort-replay "
                "workload THROUGH loadgate with an injected "
                "clock — adopted from birth"]}


def _drill_census():
    c = loadgate.census()
    good = (c["profile_count"] == 3
            and not any(c["posture"].values()))
    return {"name": "census",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "census": c}


DRILLS = [
    _drill_profiles_closed,
    _drill_clock_injected,
    _drill_miss_escalates,
    _drill_throughput_computed,
    _drill_within_profile,
    _drill_live_variance_unverified,
    _drill_adoption_real,
    _drill_census,
]

DOCTRINE = [
    "a throughput claim without a replayable run is marketing",
    "a miss is named, never averaged away",
    "the clock is injected — never ambient",
    "profiles are closed four-eyes data",
    "eps is computed from declared events",
    "absence is not a value",
]


def run_demo():
    body = {"demo": DEMO_VERSION,
            "generated_at": CLOCK,
            "mechanism": MECHANISM,
            "adapter": loadgate.census(),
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
