"""EvidenceProof demo (ADR-0135): evidencegate's conflicting-fact
resolution rail. Candidate values are PROPOSED with supporting
and opposing passages — a copied document never earns a second
vote — conflicts stay PENDING until a qualified reviewer decides
with a recorded reason, decisions are append-only, and stale
edits refuse naming the current revision. Live reviewer workload
is stated unverified.

Eight drills:
1. decisions-are-closed-four-eyes-data
2. copies-never-earn-a-second-vote
3. conflicts-stay-pending-never-auto-resolve
4. decisions-record-reason-and-supersede
5. stale-edits-refuse-naming-revision
6. live-reviewer-workload-unverified (amber)
7. adoption-real-adjudicator-evidence-decision-report
8. census
"""

import copy
import hashlib
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "payloadio"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "evidencegate"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "adjudicator"))

import payloadio  # noqa: E402
import evidencegate  # noqa: E402
import adjudicator  # noqa: E402

DEMO_VERSION = "evidenceproof-demo@1.0.0"
CLOCK = "2026-12-31T00:00:00Z"
OUT = os.path.join(os.path.dirname(__file__), "..", "..", "apps",
                   "pwa", "evidenceproof.json")

MECHANISM = {
    "name": "evidencegate-conflicting-fact-resolution",
    "port": "packages/evidencegate",
    "engine": "stdlib-exact — deterministic DRAFT/PENDING "
              "proposals; decisions are four-eyes closed data",
    "pattern": "propose with evidence, hold the conflict, decide "
               "with a reason — append-only, never silent",
    "adopted_by": "adjudicator evidence-decision-report — first "
                  "site, from the rail's demo wave",
}

TRUTH = {
    "drill_names": [
        "decisions-are-closed-four-eyes-data",
        "copies-never-earn-a-second-vote",
        "conflicts-stay-pending-never-auto-resolve",
        "decisions-record-reason-and-supersede",
        "stale-edits-refuse-naming-revision",
        "live-reviewer-workload-unverified",
        "adoption-real-adjudicator-evidence-decision-report",
        "census",
    ],
    "severities": ["green", "green", "green", "green", "green",
                   "amber", "green", "green"],
}


def _proposal():
    return evidencegate.propose_fact(
        "stage", [{"value": "pT1", "source": "D1"},
                  {"value": "pT1", "source": "D1"},
                  {"value": "pT2", "source": "D3"}])


def _stamp(body):
    body["sha256"] = hashlib.sha256(json.dumps(
        body, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    return body


def _drill_closed_four_eyes():
    refusals = []
    try:
        evidencegate.get_decision("guess")
        refusals.append(None)
    except evidencegate.EvidenceError as exc:
        refusals.append(str(exc))
    ghost = copy.deepcopy(evidencegate.DECISIONS)
    ghost["guess"] = {"name": "g", "ratified_by": ("one",)}
    try:
        evidencegate.get_decision("guess", ghost)
        refusals.append(None)
    except evidencegate.EvidenceError as exc:
        refusals.append(str(exc))
    good = (all(refusals)
            and all(len(e["ratified_by"]) >= 2
                    for e in evidencegate.DECISIONS.values()))
    return {"name": "decisions-are-closed-four-eyes-data",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "decisions": sorted(evidencegate.DECISIONS),
            "refusals": refusals,
            "evidence": [
                "an unknown decision refuses naming candidates",
                "an unratified decision refuses — four eyes, not two"]}


def _drill_copies_never_vote_twice():
    p = _proposal()
    good = [c["source"] for c in p["candidates"]] == ["D1", "D3"]
    return {"name": "copies-never-earn-a-second-vote",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "candidates": p["candidates"],
            "evidence": [
                "D2 is a byte-copy of D1 — it supplies a second "
                "pointer to the same evidence, never a second vote"]}


def _drill_conflicts_stay_pending():
    p = _proposal()
    refusal = None
    try:
        evidencegate.decide(p, decision="accept", by="a",
                            witness="b", reason="r")
    except evidencegate.EvidenceError as exc:
        refusal = str(exc)
    good = p["status"] == "PENDING" and refusal
    return {"name": "conflicts-stay-pending-never-auto-resolve",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "status": p["status"],
            "distinct_values": p["distinct_values"],
            "evidence": [
                "pT1 and pT2 both stay on the reviewer screen — "
                "neither enters the approved field",
                "accept with two distinct values refuses"]}


def _drill_decisions_record_reason():
    p = _proposal()
    d = evidencegate.decide(p, decision="correct", by="evd-kemi",
                            witness="evd-seun",
                            reason="addendum D3 explicitly documents pT2",
                            new_value="pT2")
    no_reason = None
    try:
        evidencegate.decide(_proposal(), decision="defer", by="a",
                            witness="b", reason=" ")
    except evidencegate.EvidenceError as exc:
        no_reason = str(exc)
    good = (d["decided_value"] == "pT2" and d["revision"] == 1
            and len(d["history"]) == 1 and no_reason)
    return {"name": "decisions-record-reason-and-supersede",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "decided_value": d["decided_value"],
            "history": d["history"],
            "evidence": [
                "the reviewer picked pT2 with a recorded reason — "
                "pT1 stays in history, superseded never erased",
                "a decision without a reason refuses"]}


def _drill_stale_edits_refuse():
    d = evidencegate.decide(_proposal(), decision="correct",
                            by="a", witness="b", reason="r",
                            new_value="pT2")
    refusal = None
    try:
        evidencegate.verify_revision(d, expected_revision=0)
    except evidencegate.EvidenceError as exc:
        refusal = str(exc)
    good = bool(refusal) and "revision 1" in refusal
    return {"name": "stale-edits-refuse-naming-revision",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "refusal": refusal,
            "evidence": [
                "two reviewers on revision 0 — the first write wins, "
                "the second gets the conflict naming revision 1"]}


def _drill_live_reviewer_workload_unverified():
    return {"name": "live-reviewer-workload-unverified",
            "fate": "amber",
            "severity": "amber",
            "evidence": [
                "the 25% review-time target is a proposed pilot "
                "measure, not a demonstrated result — stated, "
                "never claimed"]}


def _drill_adoption_real():
    rep = adjudicator.evidence_decision_report()
    good = (rep["engine"] == "evidencegate:" + evidencegate.VERSION
            and rep["decided_value"] == "pT2"
            and rep["copy_votes"] == 1)
    return {"name": "adoption-real-adjudicator-evidence-decision-report",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "report": rep,
            "evidence": [
                "adjudicator resolves its fixture conflict THROUGH "
                "evidencegate — adopted from birth"]}


def _drill_census():
    c = evidencegate.census()
    good = (c["decision_count"] == 4
            and not any(c["posture"].values())
            and c["adopters"] == ["packages/adjudicator"])
    return {"name": "census",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "census": c}


DRILLS = [
    _drill_closed_four_eyes,
    _drill_copies_never_vote_twice,
    _drill_conflicts_stay_pending,
    _drill_decisions_record_reason,
    _drill_stale_edits_refuse,
    _drill_live_reviewer_workload_unverified,
    _drill_adoption_real,
    _drill_census,
]

DOCTRINE = [
    "a copied statement never earns a second vote",
    "conflicts stay PENDING until a reviewer decides",
    "a decision without a reason refuses",
    "the old value is superseded, never erased",
    "stale edits refuse naming the current revision",
    "absence is not a value",
]


def run_demo():
    body = {"demo": DEMO_VERSION,
            "generated_at": CLOCK,
            "mechanism": MECHANISM,
            "adapter": evidencegate.census(),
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
