"""ReleaseProof demo (ADR-0138): releasegate's controlled
data-release rail. The approver is never the requester; the
manifest pins its versions; one changed fact voids a pending
approval; an expired grant refuses naming the days; a
superseded snapshot refuses naming the revision; revocation
names prior deliveries for follow-up. Live recipient endpoint
verification is stated unverified.

Eight drills:
1. purposes-are-closed-four-eyes-data
2. manifests-are-pinned-never-implied
3. self-approval-refuses-four-eyes
4. one-changed-fact-voids-pending-approval
5. expiry-and-supersession-refuse-naming
6. live-recipient-endpoint-unverified (amber)
7. adoption-real-xrelease-controlled-release-report
8. census
"""

import copy
import hashlib
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "payloadio"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "releasegate"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "xrelease"))

import payloadio  # noqa: E402
import releasegate  # noqa: E402
import xrelease  # noqa: E402

DEMO_VERSION = "releaseproof-demo@1.0.0"
CLOCK = "2026-12-31T00:00:00Z"
OUT = os.path.join(os.path.dirname(__file__), "..", "..", "apps",
                   "pwa", "releaseproof.json")

MECHANISM = {
    "name": "releasegate-controlled-releases",
    "port": "packages/releasegate",
    "engine": "stdlib-exact — deterministic DRAFT/APPROVED/VOID "
              "transitions; manifests are pinned data",
    "pattern": "request, approve with independent eyes, ship "
               "exactly what was pinned — approvals never transfer",
    "adopted_by": "xrelease controlled-release-report — first "
                  "site, from the rail's demo wave",
}

TRUTH = {
    "drill_names": [
        "purposes-are-closed-four-eyes-data",
        "manifests-are-pinned-never-implied",
        "self-approval-refuses-four-eyes",
        "one-changed-fact-voids-pending-approval",
        "expiry-and-supersession-refuse-naming",
        "live-recipient-endpoint-unverified",
        "adoption-real-xrelease-controlled-release-report",
        "census",
    ],
    "severities": ["green", "green", "green", "green", "green",
                   "amber", "green", "green"],
}


def _snapshot(rev=2, digest="sha-facts-001"):
    return {"id": "snap-A", "revision": rev, "fact_digest": digest,
            "manifest": {"dataset": "path-ds@7", "rules": "rules@3",
                         "mappings": "map@11", "models": "models@2"}}


def _request(**kw):
    args = {"requester": "rel-nnenna", "recipient": "registry-ng",
            "purpose": "registry-submission", "expires_day": 400}
    args.update(kw)
    return releasegate.request_release(_snapshot(), **args)


def _approved():
    return releasegate.approve(_request(), approver="rel-kunle",
                               witness="rel-adaeze")


def _stamp(body):
    body["sha256"] = hashlib.sha256(json.dumps(
        body, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    return body


def _drill_closed_four_eyes():
    refusals = []
    try:
        releasegate.get_purpose("marketing")
        refusals.append(None)
    except releasegate.ReleaseError as exc:
        refusals.append(str(exc))
    ghost = copy.deepcopy(releasegate.PURPOSES)
    ghost["marketing"] = {"name": "m", "ratified_by": ("one",)}
    try:
        releasegate.get_purpose("marketing", ghost)
        refusals.append(None)
    except releasegate.ReleaseError as exc:
        refusals.append(str(exc))
    good = (all(refusals)
            and all(len(e["ratified_by"]) >= 2
                    for e in releasegate.PURPOSES.values()))
    return {"name": "purposes-are-closed-four-eyes-data",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "purposes": sorted(releasegate.PURPOSES),
            "refusals": refusals,
            "evidence": [
                "an unknown purpose refuses naming candidates",
                "an unratified purpose refuses — four eyes, not two"]}


def _drill_manifests_pinned():
    refusal = None
    snap = _snapshot()
    snap["manifest"]["models"] = "  "
    try:
        releasegate.request_release(
            snap, requester="a", recipient="b",
            purpose="registry-submission", expires_day=10)
    except releasegate.ReleaseError as exc:
        refusal = str(exc)
    good = bool(refusal) and "models" in refusal
    return {"name": "manifests-are-pinned-never-implied",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "refusal": refusal,
            "evidence": [
                "a blank models pin refuses naming the field — "
                "the manifest is the shipping list"]}


def _drill_self_approval_refuses():
    refusals = []
    try:
        releasegate.approve(_request(), approver="rel-nnenna",
                            witness="rel-kunle")
        refusals.append(None)
    except releasegate.ReleaseError as exc:
        refusals.append(str(exc))
    try:
        releasegate.approve(_request(), approver="rel-kunle",
                            witness="rel-kunle")
        refusals.append(None)
    except releasegate.ReleaseError as exc:
        refusals.append(str(exc))
    good = all(refusals)
    return {"name": "self-approval-refuses-four-eyes",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "refusals": refusals,
            "evidence": [
                "the requester cannot approve their own release",
                "approver and witness are two named humans"]}


def _drill_changed_fact_voids():
    rel = releasegate.void_on_change(
        _request(), changed_fact_digest="sha-facts-002")
    good = rel["status"] == "VOID" and "never transfer" in rel["void_reason"]
    return {"name": "one-changed-fact-voids-pending-approval",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "status": rel["status"],
            "void_reason": rel.get("void_reason"),
            "evidence": [
                "changing one fact voids the pending approval — "
                "approvals never transfer to a new snapshot"]}


def _drill_expiry_supersession():
    refusals = []
    try:
        releasegate.download(_approved(), day=425,
                             snapshot_revision=2)
        refusals.append(None)
    except releasegate.ReleaseError as exc:
        refusals.append(str(exc))
    try:
        releasegate.download(_approved(), day=100,
                             snapshot_revision=3)
        refusals.append(None)
    except releasegate.ReleaseError as exc:
        refusals.append(str(exc))
    good = all(refusals) and "25" in refusals[0] \
        and "revision 3" in refusals[1]
    return {"name": "expiry-and-supersession-refuse-naming",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "refusals": refusals,
            "evidence": [
                "day 425 against a day-400 grant refuses naming "
                "25 days over",
                "an approval for revision 2 refuses on revision 3"]}


def _drill_live_recipient_unverified():
    return {"name": "live-recipient-endpoint-unverified",
            "fate": "amber",
            "severity": "amber",
            "evidence": [
                "live recipient endpoint verification is not "
                "independently verified in this environment — "
                "stated, never claimed"]}


def _drill_adoption_real():
    rep = xrelease.controlled_release_report()
    good = (rep["engine"] == "releasegate:" + releasegate.VERSION
            and rep["self_approval_refused"]
            and rep["expired_refusal_days"] == 25
            and rep["revoked_follow_ups"] == [100])
    return {"name": "adoption-real-xrelease-controlled-release-report",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "report": rep,
            "evidence": [
                "xrelease runs its custody chain THROUGH "
                "releasegate — adopted from birth"]}


def _drill_census():
    c = releasegate.census()
    good = (c["purpose_count"] == 4
            and not any(c["posture"].values())
            and c["adopters"] == ["packages/xrelease"])
    return {"name": "census",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "census": c}


DRILLS = [
    _drill_closed_four_eyes,
    _drill_manifests_pinned,
    _drill_self_approval_refuses,
    _drill_changed_fact_voids,
    _drill_expiry_supersession,
    _drill_live_recipient_unverified,
    _drill_adoption_real,
    _drill_census,
]

DOCTRINE = [
    "the approver is never the requester",
    "the manifest pins every version it ships",
    "one changed fact voids a pending approval",
    "an expired grant refuses naming the days",
    "approvals never transfer across revisions",
    "absence is not a value",
]


def run_demo():
    body = {"demo": DEMO_VERSION,
            "generated_at": CLOCK,
            "mechanism": MECHANISM,
            "adapter": releasegate.census(),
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
