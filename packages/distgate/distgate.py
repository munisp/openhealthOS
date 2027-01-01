"""distgate — distribution-floor rail (ADR-0150).

In the target market the app IS the platform: a build that
busts its low-end device floor is not a release, it is a
recall. Channels and device floors are closed four-eyes
data. An APK manifest is assessed field by field — a breach
REFUSES NAMING the metric, observed value, and floor, never
shipped quietly. Live store review is stated unverified.
"""

__version__ = "1.0.0"
VERSION = "distgate@" + __version__

CHANNELS = {
    "play-store": {
        "name": "Google Play distribution",
        "ratified_by": ("dis-yetunde", "dis-musa")},
    "direct-apk": {
        "name": "Direct sideload APK",
        "ratified_by": ("dis-nneka", "dis-sola")},
    "mdm-enterprise": {
        "name": "Managed enterprise deployment",
        "ratified_by": ("dis-yetunde", "dis-nneka")},
}

DEVICE_FLOORS = {
    "low-end-android-10": {
        "ram_gb": 2,
        "max_apk_mb": 40,
        "max_cold_start_ms": 4000,
        "ratified_by": ("dis-musa", "dis-sola")},
    "mid-android-13": {
        "ram_gb": 4,
        "max_apk_mb": 60,
        "max_cold_start_ms": 2500,
        "ratified_by": ("dis-yetunde", "dis-musa")},
}

METRICS = ("apk_mb", "cold_start_ms")

POSTURE = {
    "ships_breach_quietly": False,
    "infers_metrics": False,
    "floor_drift": False,
    "auto_approves": False,
    "non_deterministic_assess": False,
    "unratified_channels": False,
    "overridden_counts": False,
}

ADOPTERS = ("packages/appmarket",)
ADOPTED_FROM_BIRTH = "wave 73 (ADR-0150)"
ADOPTION_SCOPE = ("appmarket distribution-report — first "
                  "site, from the rail's demo wave")


class DistError(Exception):
    """Every refusal is a reason, never a bare crash."""


def _refuse(msg: str) -> None:
    raise DistError("distgate refuses: " + msg)


def get_channel(code, registry=CHANNELS) -> dict:
    if isinstance(code, bool) or not isinstance(code, str) \
            or not code.strip():
        _refuse("a channel code is a string, not a bool/prose")
    if code not in registry:
        _refuse("unknown channel %r — absence is not a value; "
                "candidates: %s" % (code, sorted(registry)))
    entry = registry[code]
    if len(entry["ratified_by"]) < 2:
        _refuse("channel %r is unratified — four eyes, not two"
                % (code,))
    return {"code": code, **entry}


def get_floor(code, registry=DEVICE_FLOORS) -> dict:
    if isinstance(code, bool) or not isinstance(code, str) \
            or not code.strip():
        _refuse("a device floor is a string, not a bool/prose")
    if code not in registry:
        _refuse("unknown device floor %r — absence is not a "
                "value; candidates: %s" % (code, sorted(registry)))
    entry = registry[code]
    if len(entry["ratified_by"]) < 2:
        _refuse("device floor %r is unratified — four eyes, "
                "not two" % (code,))
    return {"code": code, **entry}


def assess(manifest, channel, floor,
           registry=CHANNELS,
           floor_registry=DEVICE_FLOORS) -> dict:
    """manifest: {apk_mb, cold_start_ms} — declared build data.
    Every metric is checked against the floor; a breach REFUSES
    NAMING metric, observed value, and floor."""
    ch = get_channel(channel, registry)
    fl = get_floor(floor, floor_registry)
    if not isinstance(manifest, dict):
        _refuse("a manifest is declared data, not prose")
    checks, breaches = [], []
    for metric in METRICS:
        if metric not in manifest:
            _refuse("manifest is missing metric %r — absence "
                    "is not a value" % (metric,))
        observed = manifest[metric]
        if isinstance(observed, bool) \
                or not isinstance(observed, (int, float)) \
                or observed < 0:
            _refuse("metric %r is non-negative data, got %r"
                    % (metric, observed))
        limit = fl["max_" + metric]
        ok = observed <= limit
        checks.append({"metric": metric, "observed": observed,
                       "floor": limit, "within": ok})
        if not ok:
            breaches.append(metric)
    result = {"engine": VERSION, "channel": channel,
              "floor": floor, "checks": checks,
              "verdict": "WITHIN-FLOOR" if not breaches
              else "REFUSED"}
    if breaches:
        result["refusal"] = (
            "floor breach refuses: metrics %r exceed the %r "
            "floor — a breach is never shipped quietly"
            % (breaches, floor))
    return result


def census() -> dict:
    return {"package": "distgate",
            "version": __version__,
            "channels": sorted(CHANNELS),
            "channel_count": len(CHANNELS),
            "device_floors": sorted(DEVICE_FLOORS),
            "floor_count": len(DEVICE_FLOORS),
            "posture": dict(POSTURE),
            "adopters": list(ADOPTERS),
            "adopter_count": len(ADOPTERS),
            "adopted_from_birth": ADOPTED_FROM_BIRTH,
            "scope": ADOPTION_SCOPE}
