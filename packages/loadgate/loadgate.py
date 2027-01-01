"""loadgate — load-evidence rail (ADR-0149).

A throughput claim without a replayable run is marketing.
Load profiles are closed four-eyes data: declared event
counts, minimum throughput floors, and p99 ceilings. fn and
clock are INJECTED callables — ambient time refuses. A miss
escalates NAMING the profile, floor, and observed — never
averaged away. Live infrastructure variance is stated
unverified.
"""

__version__ = "1.0.0"
VERSION = "loadgate@" + __version__

LOAD_PROFILES = {
    "cohort-replay-100k": {
        "events": 100000,
        "min_eps": 1000,
        "max_p99_ms": 500,
        "samples": 3,
        "ratified_by": ("lod-yetunde", "lod-musa")},
    "payload-write-10k": {
        "events": 10000,
        "min_eps": 500,
        "max_p99_ms": 250,
        "samples": 3,
        "ratified_by": ("lod-nneka", "lod-sola")},
    "mesh-sync-1k-chw": {
        "events": 1000,
        "min_eps": 100,
        "max_p99_ms": 1000,
        "samples": 3,
        "ratified_by": ("lod-yetunde", "lod-nneka")},
}

POSTURE = {
    "ambient_clock": False,
    "silent_miss": False,
    "sample_drift": False,
    "auto_passes": False,
    "non_deterministic_run": False,
    "unratified_profiles": False,
    "overridden_counts": False,
}

ADOPTERS = ("packages/trialmatch",)
ADOPTED_FROM_BIRTH = "wave 73 (ADR-0149)"
ADOPTION_SCOPE = ("trialmatch cohort-load-report — first site, "
                  "from the rail's demo wave")


class LoadError(Exception):
    """Every refusal is a reason, never a bare crash."""


def _refuse(msg: str) -> None:
    raise LoadError("loadgate refuses: " + msg)


def get_profile(name, registry=LOAD_PROFILES) -> dict:
    if isinstance(name, bool) or not isinstance(name, str) \
            or not name.strip():
        _refuse("a profile name is a string, not a bool/prose")
    if name not in registry:
        _refuse("unknown profile %r — absence is not a value; "
                "candidates: %s" % (name, sorted(registry)))
    entry = registry[name]
    if len(entry["ratified_by"]) < 2:
        _refuse("profile %r is unratified — four eyes, not two"
                % (name,))
    for key in ("events", "min_eps", "max_p99_ms", "samples"):
        if isinstance(entry[key], bool) \
                or not isinstance(entry[key], int) \
                or entry[key] < 1:
            _refuse("profile %r is malformed — %s is positive "
                    "data" % (name, key))
    return {"name": name, **entry}


def run_load(name, fn, clock, registry=LOAD_PROFILES) -> dict:
    """fn(events): runs one sample over the declared event
    count (injected). clock(): ms (injected, deterministic).
    Throughput eps = events / elapsed; p99 is the worst
    declared sample. A miss escalates NAMED."""
    profile = get_profile(name, registry)
    if not callable(fn) or not callable(clock):
        _refuse("fn and clock are injected callables — never "
                "ambient time")
    elapsed, eps = [], []
    for _ in range(profile["samples"]):
        start = clock()
        fn(profile["events"])
        end = clock()
        delta = end - start
        elapsed.append(delta)
        eps.append(round(profile["events"] / delta, 3)
                   if delta > 0 else float("inf"))
    p99 = sorted(elapsed)[-1]
    min_eps = min(eps)
    result = {"engine": VERSION, "profile": name,
              "events": profile["events"],
              "floor_eps": profile["min_eps"],
              "ceiling_ms": profile["max_p99_ms"],
              "elapsed_ms": sorted(elapsed),
              "eps": sorted(eps),
              "p99_ms": p99,
              "min_eps_observed": min_eps,
              "within_profile": (p99 <= profile["max_p99_ms"]
                                 and min_eps >= profile["min_eps"])}
    if not result["within_profile"]:
        result["escalation"] = (
            "profile %r missed: floor %d eps / observed %s, "
            "ceiling %dms / p99 %sms — a miss is named, never "
            "averaged away"
            % (name, profile["min_eps"], min_eps,
               profile["max_p99_ms"], p99))
    return result


def census() -> dict:
    return {"package": "loadgate",
            "version": __version__,
            "profiles": sorted(LOAD_PROFILES),
            "profile_count": len(LOAD_PROFILES),
            "posture": dict(POSTURE),
            "adopters": list(ADOPTERS),
            "adopter_count": len(ADOPTERS),
            "adopted_from_birth": ADOPTED_FROM_BIRTH,
            "scope": ADOPTION_SCOPE}
