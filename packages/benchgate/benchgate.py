"""benchgate — throughput budget rail (ADR-0146).

A latency claim you cannot replay is marketing. Budgets are
closed four-eyes data: named operations with ratified ceilings.
A benchmark run measures an INJECTED callable against an
INJECTED clock — deterministic, declared sample counts. A miss
escalates NAMING the operation, its budget, and the observed
value; the tool never hides a regression in an average.
"""

__version__ = "1.0.0"
VERSION = "benchgate@" + __version__

BUDGETS = {
    "cohort-replay-5": {
        "ceiling_ms": 50, "samples": 5,
        "ratified_by": ("bnch-yetunde", "bnch-musa")},
    "payload-write": {
        "ceiling_ms": 100, "samples": 5,
        "ratified_by": ("bnch-nneka", "bnch-sola")},
    "vector-scan-1k": {
        "ceiling_ms": 250, "samples": 5,
        "ratified_by": ("bnch-yetunde", "bnch-nneka")},
}

POSTURE = {
    "infers_budgets": False,
    "hides_regressions": False,
    "undeclared_samples": False,
    "auto_graduates": False,
    "non_deterministic_clock": False,
    "unratified_operations": False,
    "overridden_counts": False,
}

ADOPTERS = ("packages/vectorport",)
ADOPTED_FROM_BIRTH = "wave 72 (ADR-0146)"
ADOPTION_SCOPE = "vectorport bench-report — first site, from the rail's demo wave"


class BenchError(Exception):
    """Every refusal is a reason, never a bare crash."""


def _refuse(msg: str) -> None:
    raise BenchError("benchgate refuses: " + msg)


def get_budget(name, registry=BUDGETS) -> dict:
    if isinstance(name, bool) or not isinstance(name, str) \
            or not name.strip():
        _refuse("an operation is a string, not a bool/prose")
    if name not in registry:
        _refuse("unknown operation %r — absence is not a value; "
                "candidates: %s" % (name, sorted(registry)))
    entry = registry[name]
    if len(entry["ratified_by"]) < 2:
        _refuse("operation %r is unratified — four eyes, not two"
                % (name,))
    if entry["samples"] < 1 or entry["ceiling_ms"] < 1:
        _refuse("budget %r is malformed — samples and ceiling "
                "are positive data" % (name,))
    return {"name": name, **entry}


def run_bench(name, fn, clock, registry=BUDGETS) -> dict:
    """fn(): the measured callable (injected). clock(): returns
    ms (injected, deterministic). p99 over declared samples; a
    miss escalates NAMED."""
    budget = get_budget(name, registry)
    if not callable(fn) or not callable(clock):
        _refuse("fn and clock are injected callables — never "
                "ambient time")
    samples = []
    for _ in range(budget["samples"]):
        start = clock()
        fn()
        end = clock()
        samples.append(end - start)
    ordered = sorted(samples)
    p99 = ordered[-1]
    result = {"engine": VERSION, "operation": name,
              "budget_ms": budget["ceiling_ms"],
              "samples": ordered, "p99_ms": p99,
              "within_budget": p99 <= budget["ceiling_ms"]}
    if not result["within_budget"]:
        result["escalation"] = ("operation %r exceeded its budget "
                                "%dms — p99 %sms; a miss is "
                                "named, never averaged away"
                                % (name, budget["ceiling_ms"], p99))
    return result


def census() -> dict:
    return {"package": "benchgate",
            "version": __version__,
            "operations": sorted(BUDGETS),
            "operation_count": len(BUDGETS),
            "posture": dict(POSTURE),
            "adopters": list(ADOPTERS),
            "adopter_count": len(ADOPTERS),
            "adopted_from_birth": ADOPTED_FROM_BIRTH,
            "scope": ADOPTION_SCOPE}
