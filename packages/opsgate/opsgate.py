"""opsgate — operations-evidence rail (ADR-0151).

A backup you have never restored is a rumor, not a recovery
plan. Ops areas are closed four-eyes data with required
evidence kinds; an area missing a required kind REFUSES
NAMED — coverage is computed, never asserted. A restore
drill REPLAYS the backup through an injected restorer and
byte-compares digests — a mismatch is NAMED, never averaged
into a percentage. Live datacenter variance is stated
unverified.
"""

__version__ = "1.0.0"
VERSION = "opsgate@" + __version__

EVIDENCE_KINDS = ("restore-drill", "checksum-manifest",
                  "runbook", "smoke-test")

OPS_AREAS = {
    "backup-restore": {
        "required": ("restore-drill", "checksum-manifest"),
        "ratified_by": ("ops-yetunde", "ops-musa")},
    "airgap-install": {
        "required": ("checksum-manifest", "runbook"),
        "ratified_by": ("ops-nneka", "ops-sola")},
    "tenant-onboard": {
        "required": ("runbook", "smoke-test"),
        "ratified_by": ("ops-yetunde", "ops-nneka")},
    "upgrade-rollback": {
        "required": ("restore-drill", "smoke-test"),
        "ratified_by": ("ops-musa", "ops-sola")},
}

POSTURE = {
    "asserts_coverage": False,
    "untested_backups": False,
    "silent_mismatch": False,
    "auto_passes": False,
    "non_deterministic_drill": False,
    "unratified_areas": False,
    "overridden_counts": False,
}

ADOPTERS = ("packages/shipgate",)
ADOPTED_FROM_BIRTH = "wave 73 (ADR-0151)"
ADOPTION_SCOPE = ("shipgate ops-evidence-report — first site, "
                  "from the rail's demo wave")


class OpsError(Exception):
    """Every refusal is a reason, never a bare crash."""


def _refuse(msg: str) -> None:
    raise OpsError("opsgate refuses: " + msg)


def get_area(code, registry=OPS_AREAS) -> dict:
    if isinstance(code, bool) or not isinstance(code, str) \
            or not code.strip():
        _refuse("an ops area is a string, not a bool/prose")
    if code not in registry:
        _refuse("unknown ops area %r — absence is not a value; "
                "candidates: %s" % (code, sorted(registry)))
    entry = registry[code]
    if len(entry["ratified_by"]) < 2:
        _refuse("ops area %r is unratified — four eyes, not two"
                % (code,))
    unknown = sorted(set(entry["required"]) - set(EVIDENCE_KINDS))
    if unknown:
        _refuse("area %r requires undeclared kinds %r — the "
                "registry is malformed" % (code, unknown))
    return {"code": code, **entry}


def audit_area(area, evidence,
               registry=OPS_AREAS) -> dict:
    """evidence: {kind: locator}. Coverage is COMPUTED — a
    missing required kind REFUSES NAMED, never waived."""
    a = get_area(area, registry)
    if not isinstance(evidence, dict):
        _refuse("evidence is declared data, not prose")
    unknown = sorted(set(evidence) - set(EVIDENCE_KINDS))
    if unknown:
        _refuse("undeclared evidence kinds %r — prose is "
                "never absorbed" % (unknown,))
    missing = sorted(k for k in a["required"]
                     if not isinstance(evidence.get(k), str)
                     or not evidence.get(k, "").strip())
    if missing:
        _refuse("area %r is missing required evidence %r — "
                "coverage is computed, never asserted"
                % (area, missing))
    return {"engine": VERSION, "area": area,
            "covered": sorted(a["required"]),
            "counts": {"required": len(a["required"])},
            "status": "COVERED"}


def restore_drill(backup_manifest, restore_fn) -> dict:
    """backup_manifest: {name, digest}. restore_fn(manifest)
    -> {name, digest} (injected). The drill REPLAYS and
    byte-compares — a mismatch is NAMED."""
    if not isinstance(backup_manifest, dict) \
            or not {"name", "digest"} <= set(backup_manifest):
        _refuse("a backup manifest is typed data with name "
                "and digest")
    if not isinstance(backup_manifest["digest"], str) \
            or len(backup_manifest["digest"]) != 64:
        _refuse("a digest is a 64-char hex string — absence "
                "is not a value")
    if not callable(restore_fn):
        _refuse("the restorer is an injected callable — never "
                "ambient")
    restored = restore_fn(dict(backup_manifest))
    if not isinstance(restored, dict) \
            or "digest" not in restored:
        _refuse("the restorer returned no digest — a drill "
                "without evidence is not a drill")
    ok = restored["digest"] == backup_manifest["digest"]
    result = {"engine": VERSION,
              "backup": backup_manifest["name"],
              "expected": backup_manifest["digest"],
              "observed": restored["digest"],
              "replay_identical": ok,
              "status": "RESTORED" if ok else "MISMATCH"}
    if not ok:
        result["mismatch"] = (
            "restore of %r digested differently — a backup "
            "you cannot replay is a rumor"
            % (backup_manifest["name"],))
    return result


def census() -> dict:
    return {"package": "opsgate",
            "version": __version__,
            "areas": sorted(OPS_AREAS),
            "area_count": len(OPS_AREAS),
            "evidence_kinds": list(EVIDENCE_KINDS),
            "kind_count": len(EVIDENCE_KINDS),
            "posture": dict(POSTURE),
            "adopters": list(ADOPTERS),
            "adopter_count": len(ADOPTERS),
            "adopted_from_birth": ADOPTED_FROM_BIRTH,
            "scope": ADOPTION_SCOPE}
