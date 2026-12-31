"""releasegate — controlled data-release rail (ADR-0138).

A release is a chain of custody, not an email attachment. The
approver is never the requester; the manifest pins the dataset,
rule, mapping and model versions; changing one fact VOIDS a
pending approval; a download against an expired grant refuses
naming the days; a superseded snapshot refuses naming the
revision; revocation is recorded and names prior deliveries
for follow-up.
"""

__version__ = "1.0.0"
VERSION = "releasegate@" + __version__

PURPOSES = {
    "treatment-continuity": {
        "name": "Continuity of the patient's own care",
        "ratified_by": ("rel-nnenna", "rel-kunle")},
    "registry-submission": {
        "name": "Statutory registry reporting",
        "ratified_by": ("rel-adaeze", "rel-segun")},
    "research-extract": {
        "name": "Approved de-identified research extract",
        "ratified_by": ("rel-nnenna", "rel-adaeze")},
    "payer-audit": {
        "name": "Insurer audit of paid claims",
        "ratified_by": ("rel-kunle", "rel-segun")},
}

POSTURE = {
    "self_approval": False,
    "transfers_to_new_snapshot": False,
    "expires_silently": False,
    "unpinned_manifest": False,
    "silent_revocation": False,
    "embeds_documents": False,
    "overridden_releases": False,
}

ADOPTERS = ("packages/xrelease",)
ADOPTED_FROM_BIRTH = "wave 69 (ADR-0138)"
ADOPTION_SCOPE = "xrelease controlled-release-report — first site, from the rail's demo wave"


class ReleaseError(Exception):
    """Every refusal is a reason, never a bare crash."""


def _refuse(msg: str) -> None:
    raise ReleaseError("releasegate refuses: " + msg)


def get_purpose(code, registry=PURPOSES) -> dict:
    if isinstance(code, bool) or not isinstance(code, str) \
            or not code.strip():
        _refuse("a purpose code is a string, not a bool/prose")
    if code not in registry:
        _refuse("unknown purpose %r — absence is not a value; "
                "candidates: %s" % (code, sorted(registry)))
    entry = registry[code]
    if len(entry["ratified_by"]) < 2:
        _refuse("purpose %r is unratified — four eyes, not two"
                % (code,))
    return {"code": code, **entry}


def request_release(snapshot, *, requester, recipient, purpose,
                    expires_day, registry=PURPOSES) -> dict:
    """A release is REQUESTED as DRAFT with a pinned manifest.
    It never approves itself."""
    if not isinstance(snapshot, dict):
        _refuse("a snapshot is a dict, not prose")
    for field in ("id", "revision"):
        if field not in snapshot:
            _refuse("snapshot lacks %r — a release pins exactly "
                    "what it ships" % (field,))
    manifest = snapshot.get("manifest")
    if not isinstance(manifest, dict):
        _refuse("snapshot has no manifest — data, rule, mapping "
                "and model versions are pinned, never implied")
    for field in ("dataset", "rules", "mappings", "models"):
        value = manifest.get(field)
        if isinstance(value, bool) or not isinstance(value, str) \
                or not value.strip():
            _refuse("manifest %r is a pinned string, not a "
                    "bool/prose" % (field,))
    for name, value in (("requester", requester),
                        ("recipient", recipient)):
        if not isinstance(value, str) or not value.strip():
            _refuse("%s is a named party, not a bool/prose" % name)
    get_purpose(purpose, registry)
    if isinstance(expires_day, bool) \
            or not isinstance(expires_day, int) or expires_day < 0:
        _refuse("expires_day is a non-negative int")
    return {"snapshot_id": snapshot["id"],
            "snapshot_revision": snapshot["revision"],
            "manifest": dict(manifest),
            "requester": requester, "recipient": recipient,
            "purpose": purpose, "expires_day": expires_day,
            "status": "DRAFT", "deliveries": [],
            "fact_digest": snapshot.get("fact_digest")}


def approve(request, *, approver, witness) -> dict:
    if request.get("status") != "DRAFT":
        _refuse("only a DRAFT request can be approved — status "
                "is %s" % (request.get("status"),))
    if approver == request["requester"]:
        _refuse("self-approval refuses — the approver is never "
                "the requester")
    if approver == witness:
        _refuse("four eyes, not two — approver and witness differ")
    return {**request, "status": "APPROVED",
            "approver": approver, "witness": witness,
            "overridden": False}


def void_on_change(request, *, changed_fact_digest) -> dict:
    """One changed fact voids a pending approval — named, never
    silently carried to the next snapshot."""
    if changed_fact_digest != request.get("fact_digest"):
        return {**request, "status": "VOID",
                "void_reason": "underlying facts changed digest "
                "%s -> %s; approvals never transfer to a new "
                "snapshot" % (request.get("fact_digest"),
                              changed_fact_digest)}
    return request


def download(release, *, day, snapshot_revision) -> dict:
    if release.get("status") != "APPROVED":
        _refuse("only an APPROVED release downloads — status is "
                "%s" % (release.get("status"),))
    if day > release["expires_day"]:
        _refuse("grant expired %d day(s) ago — an expired "
                "approval stops the download" % (
                    day - release["expires_day"],))
    if snapshot_revision != release["snapshot_revision"]:
        _refuse("snapshot moved to revision %s; this approval "
                "covers revision %s — approvals never transfer"
                % (snapshot_revision, release["snapshot_revision"]))
    deliveries = list(release["deliveries"])
    deliveries.append(day)
    return {**release, "deliveries": deliveries}


def revoke(release, *, by, witness) -> dict:
    if by == witness:
        _refuse("four eyes, not two — revoker and witness differ")
    if release.get("status") not in ("APPROVED",):
        _refuse("only an APPROVED release can be revoked")
    return {**release, "status": "REVOKED",
            "revoked_by": by, "revocation_witness": witness,
            "follow_up_deliveries": list(release["deliveries"]),
            "overridden": False}


def verify_releases(releases, *, reporter, auditor) -> dict:
    if not isinstance(releases, list) or not releases:
        _refuse("releases is a non-empty list — absence is not "
                "a value")
    if reporter == auditor:
        _refuse("four eyes, not two — self-audit refuses")
    return {"engine": VERSION,
            "total": len(releases),
            "by_status": {s: sum(1 for r in releases
                                 if r["status"] == s)
                          for s in {r["status"] for r in releases}},
            "reporter": reporter, "auditor": auditor,
            "overridden": False}


def census() -> dict:
    return {"package": "releasegate",
            "version": __version__,
            "purposes": sorted(PURPOSES),
            "purpose_count": len(PURPOSES),
            "posture": dict(POSTURE),
            "adopters": list(ADOPTERS),
            "adopter_count": len(ADOPTERS),
            "adopted_from_birth": ADOPTED_FROM_BIRTH,
            "scope": ADOPTION_SCOPE}
