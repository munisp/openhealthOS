"""huskgate — native-shell bundle-integrity rail (ADR-0156).

A shell that bundles bytes it cannot prove is a wrapper
around a rumor. The android/ios husks bundle the PWA; the
bundle digest must byte-match the shipped PWA payload
digest — drift is NAMED by shell, never re-bundled
silently. Shells are closed four-eyes data. Live store
binary fidelity is stated unverified.
"""

__version__ = "1.0.0"
VERSION = "huskgate@" + __version__

SHELLS = {
    "android-shell": {
        "bundle_script": "apps/android-shell/bundle-pwa.sh",
        "ratified_by": ("ux-amara", "ops-musa")},
    "ios-shell": {
        "bundle_script": "apps/ios-shell/bundle-pwa.sh",
        "ratified_by": ("ux-tobi", "ops-sola")},
}

POSTURE = {
    "unverified_bundles": False,
    "silent_rebundle": False,
    "declared_digests": False,
    "unratified_shells": False,
    "non_deterministic_verify": False,
    "prose_absorbed": False,
    "overridden_counts": False,
}

ADOPTERS = ("packages/appmarket",)
ADOPTED_FROM_BIRTH = "wave 74 (ADR-0156)"
ADOPTION_SCOPE = ("appmarket shell-integrity-report — first "
                  "site, from the rail's demo wave")


class HuskError(Exception):
    """Every refusal is a reason, never a bare crash."""


def _refuse(msg: str) -> None:
    raise HuskError("huskgate refuses: " + msg)


def _digest(value, what) -> str:
    if not isinstance(value, str) or len(value) != 64:
        _refuse("%s digest is 64 hex chars, not prose"
                % (what,))
    try:
        int(value, 16)
    except ValueError:
        _refuse("%s digest is 64 hex chars, not prose"
                % (what,))
    return value.lower()


def get_shell(code, registry=SHELLS) -> dict:
    if isinstance(code, bool) or not isinstance(code, str) \
            or not code.strip():
        _refuse("a shell is a string, not a bool/prose")
    if code not in registry:
        _refuse("unknown shell %r — absence is not a value; "
                "candidates: %s" % (code, sorted(registry)))
    entry = registry[code]
    if len(entry["ratified_by"]) < 2:
        _refuse("shell %r is unratified — four eyes, not two"
                % (code,))
    return {"code": code, **entry}


def verify_bundle(shell, pwa_digest, bundle_digest,
                  registry=SHELLS) -> dict:
    """The checksum is the contract: the bundle digest must
    byte-match the PWA digest — a mismatch is NAMED by
    shell, never re-bundled silently."""
    sh = get_shell(shell, registry)
    expected = _digest(pwa_digest, "pwa")
    observed = _digest(bundle_digest, "bundle")
    if expected != observed:
        return {"engine": VERSION, "shell": shell,
                "bundle_script": sh["bundle_script"],
                "expected": expected, "observed": observed,
                "identical": False,
                "status": "DRIFT",
                "named": ("shell %r bundles %s but the PWA is "
                          "%s — drift NAMED, rebundle refused"
                          % (shell, observed[:12] + "…",
                             expected[:12] + "…"))}
    return {"engine": VERSION, "shell": shell,
            "bundle_script": sh["bundle_script"],
            "expected": expected, "observed": observed,
            "identical": True, "status": "VERIFIED"}


def audit_shells(manifests, registry=SHELLS) -> dict:
    """manifests: {shell: {pwa, bundle}}. Drift in ANY shell
    is NAMED — one drifting shell fails the estate."""
    if not isinstance(manifests, dict):
        _refuse("manifests are declared data, not prose")
    unknown = sorted(set(manifests) - set(registry))
    if unknown:
        _refuse("undeclared shells %r — prose is never "
                "absorbed" % (unknown,))
    results = {}
    drift = []
    for code in sorted(registry):
        m = manifests.get(code)
        if not isinstance(m, dict) or "pwa" not in m \
                or "bundle" not in m:
            _refuse("shell %r has no manifest — absence is "
                    "not a value" % (code,))
        res = verify_bundle(code, m["pwa"], m["bundle"],
                            registry)
        results[code] = res
        if not res["identical"]:
            drift.append(code)
    return {"engine": VERSION, "shells": results,
            "drift": sorted(drift),
            "status": "VERIFIED" if not drift else "DRIFT"}


def census() -> dict:
    return {"version": VERSION,
            "shell_count": len(SHELLS),
            "shells": sorted(SHELLS),
            "posture": dict(POSTURE),
            "adopters": list(ADOPTERS),
            "adopter_count": len(ADOPTERS),
            "adopted_from_birth": ADOPTED_FROM_BIRTH,
            "scope": "2 native shells; bundle digests "
                     "byte-compared against the PWA — drift "
                     "named by shell"}
