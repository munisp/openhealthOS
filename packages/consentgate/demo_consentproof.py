"""ConsentProof demo (ADR-0132): consentgate's patient-consent
directive rail. A consent reference with no directive behind it
is a signature with no hand — purposes are four-eyes closed
data, a grant is PROPOSED as DRAFT data (it never applies), a
grantor and a distinct witness ratify it, verification never
infers consent (absence, wrong purpose, and expiry are NAMED),
and revocation is a recorded four-eyes act. Live registry sync
is stated unverified.

Eight drills:
1. purposes-are-closed-four-eyes-data
2. directives-propose-draft-never-apply
3. ratification-four-eyes-self-witness-refuses
4. verify-names-purpose-and-expiry-never-infers
5. revocation-is-recorded-four-eyes
6. live-consent-registry-unverified (amber)
7. adoption-real-appmarket-consent-gate-report
8. census
"""

import copy
import hashlib
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "payloadio"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "consentgate"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "appmarket"))

import payloadio  # noqa: E402
import consentgate  # noqa: E402
import appmarket  # noqa: E402

DEMO_VERSION = "consentproof-demo@1.0.0"
CLOCK = "2026-12-31T00:00:00Z"
OUT = os.path.join(os.path.dirname(__file__), "..", "..", "apps",
                   "pwa", "consentproof.json")

MECHANISM = {
    "name": "consentgate-patient-consent-directives",
    "port": "packages/consentgate",
    "engine": "stdlib-exact — deterministic DRAFT proposals; "
              "purposes are four-eyes closed data",
    "pattern": "a grant proposes, a grantor and a distinct "
               "witness ratify, verification never infers — "
               "absence is not consent",
    "adopted_by": "appmarket consent-gate-report — first site, "
                  "from the rail's demo wave",
}

TRUTH = {
    "drill_names": [
        "purposes-are-closed-four-eyes-data",
        "directives-propose-draft-never-apply",
        "ratification-four-eyes-self-witness-refuses",
        "verify-names-purpose-and-expiry-never-infers",
        "revocation-is-recorded-four-eyes",
        "live-consent-registry-unverified",
        "adoption-real-appmarket-consent-gate-report",
        "census",
    ],
    "severities": ["green", "green", "green", "green", "green",
                   "amber", "green", "green"],
}


def _grant():
    p = consentgate.propose_grant("PSE-7f3a", "treatment",
                                  granted_day=10, expires_day=375)
    return consentgate.ratify_grant(p, grantor="con-amina",
                                    witness="con-tunde")


def _stamp(body):
    body["sha256"] = hashlib.sha256(json.dumps(
        body, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    return body


def _drill_purposes_closed_four_eyes():
    refusals = []
    try:
        consentgate.get_purpose("marketing")
        refusals.append(None)
    except consentgate.ConsentError as exc:
        refusals.append(str(exc))
    ghost = copy.deepcopy(consentgate.PURPOSES)
    ghost["marketing"] = {"name": "m", "ratified_by": ("one",)}
    try:
        consentgate.get_purpose("marketing", ghost)
        refusals.append(None)
    except consentgate.ConsentError as exc:
        refusals.append(str(exc))
    good = (all(refusals)
            and all(len(e["ratified_by"]) >= 2
                    for e in consentgate.PURPOSES.values()))
    return {"name": "purposes-are-closed-four-eyes-data",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "purposes": sorted(consentgate.PURPOSES),
            "refusals": refusals,
            "evidence": [
                "an unknown purpose refuses naming candidates — "
                "absence is not a value",
                "an unratified purpose refuses; every live entry "
                "carries two named ratifiers"]}


def _drill_directives_propose_draft_never_apply():
    p = consentgate.propose_grant("PSE-7f3a", "treatment",
                                  granted_day=10, expires_day=375)
    refusals = []
    try:
        consentgate.propose_grant("PSE-7f3a", "treatment",
                                  granted_day=375, expires_day=10)
        refusals.append(None)
    except consentgate.ConsentError as exc:
        refusals.append(str(exc))
    good = (all(refusals) and p["status"] == "DRAFT"
            and p["applied"] is False)
    return {"name": "directives-propose-draft-never-apply",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "proposal": p, "refusals": refusals,
            "evidence": [
                "a grant is DRAFT data — applied is False, "
                "always",
                "a backdated grant refuses naming both days — "
                "backdates_grants is False"]}


def _drill_ratification_four_eyes():
    p = consentgate.propose_grant("PSE-7f3a", "treatment",
                                  granted_day=10, expires_day=375)
    refusals = []
    try:
        consentgate.ratify_grant(p, grantor="con-amina",
                                 witness="con-amina")
        refusals.append(None)
    except consentgate.ConsentError as exc:
        refusals.append(str(exc))
    d = consentgate.ratify_grant(p, grantor="con-amina",
                                 witness="con-tunde")
    good = (all(refusals) and "four eyes" in refusals[0]
            and d["status"] == "ACTIVE"
            and d["grantor"] != d["witness"])
    return {"name": "ratification-four-eyes-self-witness-refuses",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "directive": d, "refusals": refusals,
            "evidence": [
                "self-witnessing refuses — grants_without_witness "
                "is False",
                "a ratified grant names its grantor and its "
                "DISTINCT witness"]}


def _drill_verify_never_infers():
    d = _grant()
    wrong = consentgate.verify_consent(d, purpose="research-cohort",
                                       day=100)
    expired = consentgate.verify_consent(d, purpose="treatment",
                                         day=400)
    good = (wrong["consented"] is False
            and "never inferred" in wrong["reason"]
            and expired["consented"] is False
            and "25" in expired["reason"])
    return {"name": "verify-names-purpose-and-expiry-never-infers",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "wrong_purpose": wrong, "expired": expired,
            "evidence": [
                "a treatment directive does NOT consent to "
                "research-cohort — infers_consent is False; "
                "the divergence is named",
                "expiry is NAMED as days over (25) — "
                "expires_silently is False"]}


def _drill_revocation_recorded_four_eyes():
    d = _grant()
    revoked = consentgate.revoke_directive(
        d, by="con-sade", witness="con-funke")
    refusals = []
    try:
        consentgate.revoke_directive(revoked, by="con-sade",
                                     witness="con-funke")
        refusals.append(None)
    except consentgate.ConsentError as exc:
        refusals.append(str(exc))
    after = consentgate.verify_consent(revoked,
                                       purpose="treatment", day=100)
    good = (all(refusals) and after["consented"] is False
            and "con-sade" in after["reason"])
    return {"name": "revocation-is-recorded-four-eyes",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "revoked": revoked, "after": after,
            "refusals": refusals,
            "evidence": [
                "revocation names its revoker and witness — the "
                "record stands",
                "a double-revoke refuses — "
                "revokes_without_record is False; verification "
                "after revocation names the revoker"]}


def _drill_live_registry_unverified():
    refusals = []
    try:
        consentgate.propose_grant("PSE-7f3a", "treatment",
                                  granted_day="from-registry",
                                  expires_day=375)
        refusals.append(None)
    except consentgate.ConsentError as exc:
        refusals.append(str(exc))
    live_status = "live-consent-registry-unverified"
    good = all(refusals) and live_status == "live-consent-registry-unverified"
    return {"name": "live-consent-registry-unverified",
            "fate": "amber" if good else "red",
            "severity": "amber" if good else "red",
            "live_status": live_status, "refusals": refusals,
            "evidence": [
                "AMBER: live consent-registry sync is stated "
                "unverified until an operator pins it four-eyes "
                "— the rail verifies DECLARED directives and "
                "says so; never faked green"]}


def _drill_adoption_real_appmarket_consent_gate_report():
    rep = appmarket.consent_gate_report()
    direct = appmarket.consent_gate_report()
    good = (rep == direct
            and rep["engine"] == "consentgate:" + consentgate.VERSION
            and rep["commits"] == 0
            and len(rep["purposes"]) == 5
            and rep["sample_checks"]["valid"]["consented"] is True
            and rep["sample_checks"]["wrong_purpose"]["consented"]
            is False)
    return {"name": "adoption-real-appmarket-consent-gate-report",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "engine": rep["engine"], "report": rep,
            "evidence": [
                "appmarket consent_gate_report computes THROUGH "
                "consentgate@%s at call time — byte-identical on "
                "recompute" % consentgate.VERSION,
                "commits stay 0 — a consent reference now has a "
                "directive behind it; computed, never replayed"]}


def _drill_census():
    c = consentgate.census()
    good = (c["version"] == "1.0.0" and c["purpose_count"] == 5
            and all(v is False for v in c["posture"].values())
            and len(c["posture"]) == 7
            and c["adopters"] == ["packages/appmarket"]
            and c["adopted_from_birth"] == "wave 68 (ADR-0132)")
    return {"name": "census",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "version": c["version"], "purposes": c["purposes"],
            "purpose_count": c["purpose_count"],
            "posture": c["posture"], "adopters": c["adopters"],
            "adopter_count": c["adopter_count"],
            "adopted_from_birth": c["adopted_from_birth"],
            "scope": c["scope"],
            "evidence": [
                "posture 7 × false — infers-consent/grants-"
                "without-witness/backdates-grants/revokes-"
                "without-record/expires-silently/mixes-"
                "provenance/sells-consent",
                "purposes %d; adopters: %s"
                % (c["purpose_count"], c["adopters"])]}


def run_demo() -> dict:
    body = {
        "demo": DEMO_VERSION,
        "generated_at": CLOCK,
        "mechanism": MECHANISM,
        "adapter": consentgate.census(),
        "source": {"truth": TRUTH},
        "drills": [
            _drill_purposes_closed_four_eyes(),
            _drill_directives_propose_draft_never_apply(),
            _drill_ratification_four_eyes(),
            _drill_verify_never_infers(),
            _drill_revocation_recorded_four_eyes(),
            _drill_live_registry_unverified(),
            _drill_adoption_real_appmarket_consent_gate_report(),
            _drill_census(),
        ],
        "doctrine": [
            "a consent reference with no directive behind it "
            "is a signature with no hand (ADR-0132)",
            "a grant proposes — DRAFT data, never applied",
            "a grantor and a DISTINCT witness ratify — four "
            "eyes, not two",
            "consent is never inferred — absence, wrong "
            "purpose, and expiry are NAMED",
            "revocation is a recorded four-eyes act — the "
            "record stands",
            "live registry sync is stated unverified — never "
            "a silent fallback",
            "a seam unadopted by its own estate is decoration "
            "— appmarket's consent-gate-report computes "
            "through this rail from the rail's demo wave",
        ],
        "self_integrity": {"contract": "compact"},
    }
    return _stamp(body)


def main() -> None:
    body = run_demo()
    payloadio.write_text(OUT, json.dumps(body, sort_keys=True,
                                         separators=(",", ":")))
    print("consentproof: %d drills, adapter %s, sha %s -> %s"
          % (len(body["drills"]), body["adapter"]["package"],
             body["sha256"][:12], OUT))


if __name__ == "__main__":
    main()
