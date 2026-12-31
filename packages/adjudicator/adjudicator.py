

def evidence_decision_report():
    """Evidence-decision report — computed THROUGH evidencegate
    (ADR-0135). The pathology stage fixture: pT1 (D1, with D2 a
    copy) against addendum pT2 (D3); the conflict holds PENDING,
    then a reviewer corrects to the explicitly documented pT2."""
    import os as _os, sys as _sys
    _sys.path.insert(0, _os.path.join(_os.path.dirname(__file__), "..", "evidencegate"))
    import evidencegate
    proposal = evidencegate.propose_fact(
        "stage", [{"value": "pT1", "source": "D1"},
                  {"value": "pT1", "source": "D1"},
                  {"value": "pT2", "source": "D3"}])
    copy_votes = 3 - len(proposal["candidates"])
    decision = evidencegate.decide(
        proposal, decision="correct", by="evd-kemi",
        witness="evd-seun",
        reason="addendum D3 explicitly documents pT2",
        new_value="pT2")
    return {"engine": "evidencegate:" + evidencegate.VERSION,
            "draft": True, "commits": 0,
            "status_before": proposal["status"],
            "decided_value": decision["decided_value"],
            "revision": decision["revision"],
            "copy_votes": copy_votes,
            "history": decision["history"],
            "adopted_from_birth": evidencegate.ADOPTED_FROM_BIRTH}
