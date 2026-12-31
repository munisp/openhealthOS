"""BenchProof demo (ADR-0146): benchgate's latency-budget
rail. Budgets are closed four-eyes data with declared sample
counts. fn and clock are INJECTED callables — ambient time
refuses. p99 is computed over the declared samples; a miss
escalates NAMED, never averaged away. Live-hardware variance
is stated unverified.

Eight drills:
1. budgets-are-closed-four-eyes-data
2. clock-is-injected-never-ambient
3. miss-escalates-named
4. p99-over-declared-samples
5. within-budget-passes-clean
6. live-hardware-variance-unverified (amber)
7. adoption-real-vectorport-bench-report
8. census
"""

import hashlib
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "payloadio"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "benchgate"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "vectorport"))

import payloadio  # noqa: E402
import benchgate  # noqa: E402
import vectorport  # noqa: E402

DEMO_VERSION = "benchproof-demo@1.0.0"
CLOCK = "2026-12-31T00:00:00Z"
OUT = os.path.join(os.path.dirname(__file__), "..", "..", "apps",
                   "pwa", "benchproof.json")

MECHANISM = {
    "name": "benchgate-injected-clock",
    "port": "packages/benchgate",
    "engine": "stdlib-exact — injected fn and clock; p99 over "
              "declared samples; a miss is named",
    "pattern": "declare, inject, measure — a miss is named, "
               "never averaged away",
    "adopted_by": "vectorport bench-report — first site, "
                  "from the rail's demo wave",
}

TRUTH = {
    "drill_names": [
        "budgets-are-closed-four-eyes-data",
        "clock-is-injected-never-ambient",
        "miss-escalates-named",
        "p99-over-declared-samples",
        "within-budget-passes-clean",
        "live-hardware-variance-unverified",
        "adoption-real-vectorport-bench-report",
        "census",
    ],
    "severities": ["green", "green", "green", "green", "green",
                   "amber", "green", "green"],
}


def _noop():
    return None


def _stamp(body):
    packed = json.dumps(body, sort_keys=True,
                        separators=(",", ":")).encode()
    body["sha256"] = hashlib.sha256(packed).hexdigest()
    return body


def _drill_budgets_closed():
    b = benchgate.get_budget("vector-scan-1k")
    refusal = None
    try:
        benchgate.get_budget("vibes-scan")
    except benchgate.BenchError as exc:
        refusal = str(exc)
    good = (len(b["ratified_by"]) >= 2 and b["samples"] == 5
            and refusal is not None and "vibes-scan" in refusal)
    return {"name": "budgets-are-closed-four-eyes-data",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "refusal": refusal,
            "budget": {"operation": b["name"],
                       "ceiling_ms": b["ceiling_ms"],
                       "samples": b["samples"]},
            "evidence": [
                "budgets are closed four-eyes data — an "
                "unknown operation refuses NAMING candidates"]}


def _drill_clock_injected():
    refusal = None
    try:
        benchgate.run_bench("payload-write", _noop, "ambient")
    except benchgate.BenchError as exc:
        refusal = str(exc)
    good = refusal is not None and "injected" in refusal
    return {"name": "clock-is-injected-never-ambient",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "refusal": refusal,
            "evidence": [
                "fn and clock are injected callables — ambient "
                "time refuses; a benchmark is a deterministic "
                "function, not a stopwatch"]}


def _drill_miss_escalates():
    ticks = iter(range(0, 5000, 250))
    res = benchgate.run_bench("cohort-replay-5", _noop,
                              lambda: next(ticks))
    good = (res["within_budget"] is False
            and "cohort-replay-5" in res["escalation"]
            and str(res["budget_ms"]) in res["escalation"])
    return {"name": "miss-escalates-named",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "result": res,
            "evidence": [
                "a miss escalates NAMING operation, budget, "
                "and observed p99 — never averaged away"]}


def _drill_p99_declared_samples():
    ticks = iter([0, 10, 10, 12, 12, 13, 13, 14, 14, 44])
    res = benchgate.run_bench("payload-write", _noop,
                              lambda: next(ticks))
    good = (len(res["samples"]) == 5
            and res["p99_ms"] == 30
            and res["samples"] == sorted(res["samples"]))
    return {"name": "p99-over-declared-samples",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "result": res,
            "evidence": [
                "exactly the declared sample count is taken — "
                "p99 is the worst sample, stated as data"]}


def _drill_within_budget():
    ticks = iter(range(0, 20, 2))
    res = benchgate.run_bench("payload-write", _noop,
                              lambda: next(ticks))
    good = (res["within_budget"] is True
            and "escalation" not in res)
    return {"name": "within-budget-passes-clean",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "result": res,
            "evidence": [
                "a clean run reports within_budget with no "
                "escalation — the gate distinguishes"]}


def _drill_live_hardware_unverified():
    return {"name": "live-hardware-variance-unverified",
            "fate": "amber",
            "severity": "amber",
            "evidence": [
                "fidelity of these budgets against production "
                "hardware in low-resource deployments is not "
                "independently verified here — stated, never "
                "claimed"]}


def _drill_adoption_real():
    rep = vectorport.bench_report()
    good = (rep["engine"] == "benchgate:" + benchgate.VERSION
            and rep["result"]["operation"] == "vector-scan-1k"
            and rep["result"]["within_budget"] is True
            and len(rep["result"]["samples"]) == 5)
    return {"name": "adoption-real-vectorport-bench-report",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "report": rep,
            "evidence": [
                "vectorport measures its exact-scan workload "
                "THROUGH benchgate with an injected clock — "
                "adopted from birth"]}


def _drill_census():
    c = benchgate.census()
    good = (c["operation_count"] == 3
            and not any(c["posture"].values()))
    return {"name": "census",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "census": c}


DRILLS = [
    _drill_budgets_closed,
    _drill_clock_injected,
    _drill_miss_escalates,
    _drill_p99_declared_samples,
    _drill_within_budget,
    _drill_live_hardware_unverified,
    _drill_adoption_real,
    _drill_census,
]

DOCTRINE = [
    "a miss is named, never averaged away",
    "the clock is injected — never ambient",
    "budgets are closed four-eyes data",
    "p99 is the worst declared sample, stated as data",
    "a clean run is distinguished from a miss",
    "absence is not a value",
]


def run_demo():
    body = {"demo": DEMO_VERSION,
            "generated_at": CLOCK,
            "mechanism": MECHANISM,
            "adapter": benchgate.census(),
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
