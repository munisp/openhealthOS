"""TermProof demo (ADR-0108): the terms-compliance and deployment-
posture rail. MedGemma 2's fine print is a deployment contract: the
licence lets the licensor restrict use "remotely or otherwise", safety
testing was mostly English, the small model regressed on three image
modalities, and every published benchmark number is vendor-computed.
A deployment that cannot refuse is a deployment that cannot comply.

Eight drills:
1. terms-acceptance-is-four-eyes — acceptance is recorded (who,
   witnessed by whom, when, which version); self-witnessed, wrong
   version, and unrecorded all refuse.
2. kill-switch-is-a-refusal-path — a deactivated deployment refuses to
   serve NAMING the reason; the deletion procedure enumerates and
   verifies zero copies remain.
3. offline-posture-phi-never-leaves — the offline configuration has no
   network path and no PHI upload path; violations refuse.
4. language-scope-gate — shipped languages stay inside the
   safety-tested set; an untested language refuses NAMING itself.
5. image-regression-gate — a regressed modality on the small tier
   refuses without four-eyes non-inferiority evidence; the retained
   older tier is the stated route.
6. vendor-claims-are-not-facts (amber) — every published number is
   pinned as DATA with status vendor-claim-unverified; citing one as
   fact refuses; live independent verification needs operator-supplied
   weights, absent in the suite. Stated, never faked.
7. adoption-real-medgemma-deployment-report — the estate adoption is
   real: medgemma@1.7.0's deployment_report() computes the posture
   THROUGH this gate at call time, byte-identical to a direct
   recompute.
8. census — the gate reports posture, languages, claims, adopters, and
   adoption scope as computed data.
"""

import hashlib
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "payloadio"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "termgate"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "medgemma"))

import payloadio  # noqa: E402
import termgate  # noqa: E402
import medgemma  # noqa: E402

DEMO_VERSION = "termproof-demo@1.0.0"
CLOCK = "2026-12-06T00:00:00Z"
OUT = os.path.join(
    os.path.dirname(__file__), "..", "..", "apps", "pwa", "termproof.json"
)

MECHANISM = {
    "name": "termgate-compliance-rail",
    "port": "packages/termgate",
    "engine": "stdlib-exact — the posture is checked data; no seed "
              "because there is no randomness",
    "pattern": "MedGemma 2 fine print (2026-12-03) operationalized: "
               "terms are a contract, the kill-switch is a refusal "
               "path, and vendor claims carry their status",
    "adopted_by": "medgemma@1.7.0 deployment-report — first site, "
                  "from the rail's demo wave",
}

TRUTH = {
    "drill_names": [
        "terms-acceptance-is-four-eyes",
        "kill-switch-is-a-refusal-path",
        "offline-posture-phi-never-leaves",
        "language-scope-gate",
        "image-regression-gate",
        "vendor-claims-are-not-facts",
        "adoption-real-medgemma-deployment-report",
        "census",
    ],
    "severities": ["green", "green", "green", "green", "green",
                   "amber", "green", "green"],
}

EXPECTED_CLAIMS = 4
EXPECTED_IMAGE_GATES_ROUTED = 3


def _ledger():
    ledger = {}
    termgate.record_acceptance(
        ledger, "dr-amina", witnessed_by="dr-bello",
        terms_version=termgate.TERMS["version_required"],
        accepted_at="2026-12-04T09:00:00Z")
    return ledger


def _deployment(**over):
    dep = {"name": "synthetic-hospital-edge", "active": True,
           "offline": True, "network_calls": 0,
           "phi_leaves_device": False, "languages": ["en"],
           "tier_model": "medgemma-2-e4b",
           "image_tier_model": "medgemma-1.x-image"}
    dep.update(over)
    return dep


def _stamp(body):
    body["sha256"] = hashlib.sha256(json.dumps(
        body, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    return body


def _drill_terms_acceptance_is_four_eyes():
    ledger = _ledger()
    try:
        termgate.record_acceptance(
            {}, "dr-amina", witnessed_by="dr-amina",
            terms_version=termgate.TERMS["version_required"],
            accepted_at="2026-12-04T09:00:00Z")
        self_refused, self_msg = False, ""
    except termgate.TermRefusal as exc:
        self_msg = str(exc)
        self_refused = "four-eyes" in self_msg
    try:
        termgate.assert_serving_allowed({})
        absent_refused, absent_msg = False, ""
    except termgate.TermRefusal as exc:
        absent_msg = str(exc)
        absent_refused = "terms unrecorded" in absent_msg
    good = (ledger["dr-amina"]["witnessed_by"] == "dr-bello"
            and self_refused and absent_refused)
    return {
        "name": "terms-acceptance-is-four-eyes",
        "fate": "green" if good else "red",
        "severity": "green" if good else "red",
        "recorded": ledger["dr-amina"],
        "self_witness_refusal": self_msg,
        "unrecorded_refusal": absent_msg,
        "evidence": [
            "acceptance recorded: dr-amina accepted, dr-bello "
            "witnessed, version %s" % termgate.TERMS["version_required"],
            "self-witnessed refuses: %s" % self_msg[:64],
            "unrecorded terms refuse serving: %s" % absent_msg[:64],
        ],
    }


def _drill_kill_switch_is_a_refusal_path():
    dep = termgate.deactivate(
        _deployment(), reason="licensor termination notice",
        by="ops-lead")
    try:
        termgate.serve(dep)
        refused, msg = False, ""
    except termgate.TermRefusal as exc:
        msg = str(exc)
        refused = "licensor termination notice" in msg
    steps = termgate.deletion_procedure()
    good = (refused and not dep["active"]
            and len(steps) >= 4
            and any("zero copies remain" in s for s in steps))
    return {
        "name": "kill-switch-is-a-refusal-path",
        "fate": "green" if good else "red",
        "severity": "green" if good else "red",
        "deactivated": {"active": dep["active"],
                        "by": dep["deactivated_by"]},
        "serve_refusal": msg,
        "deletion_steps": steps,
        "evidence": [
            "deactivated deployment refuses: %s" % msg[:88],
            "deletion procedure: %d steps, ends with verify zero "
            "copies remain" % len(steps),
            "the licence restricts use 'remotely or otherwise' — a "
            "deployment that never rehearsed refusal is not compliant",
        ],
    }


def _drill_offline_posture_phi_never_leaves():
    ok = termgate.assert_offline_posture(_deployment())
    try:
        termgate.assert_offline_posture(_deployment(network_calls=1))
        net_refused, net_msg = False, ""
    except termgate.TermRefusal as exc:
        net_msg = str(exc)
        net_refused = "network" in net_msg
    try:
        termgate.assert_offline_posture(
            _deployment(phi_leaves_device=True))
        phi_refused, phi_msg = False, ""
    except termgate.TermRefusal as exc:
        phi_msg = str(exc)
        phi_refused = "PHI" in phi_msg
    good = ok and net_refused and phi_refused
    return {
        "name": "offline-posture-phi-never-leaves",
        "fate": "green" if good else "red",
        "severity": "green" if good else "red",
        "clean_passes": ok,
        "network_refusal": net_msg,
        "phi_refusal": phi_msg,
        "evidence": [
            "offline + zero network calls + PHI on-device: passes",
            "a network call in the offline configuration refuses: "
            "%s" % net_msg[:64],
            "PHI leaving the device refuses: %s" % phi_msg[:64],
        ],
    }


def _drill_language_scope_gate():
    passed = termgate.check_language_scope(["en"])
    try:
        termgate.check_language_scope(["en", "yo"])
        refused, msg = False, ""
    except termgate.TermRefusal as exc:
        msg = str(exc)
        refused = "yo" in msg
    try:
        termgate.check_language_scope([])
        empty_refused = False
    except termgate.TermRefusal as exc:
        empty_refused = "absence is not a language" in str(exc)
    good = (passed["scope"] == "subset" and refused and empty_refused)
    return {
        "name": "language-scope-gate",
        "fate": "green" if good else "red",
        "severity": "green" if good else "red",
        "shipped": passed["shipped"],
        "tested": passed["tested"],
        "untested_refusal": msg,
        "evidence": [
            "shipped [en] inside tested [en]: subset — passes",
            "shipping yo refuses NAMING it: %s" % msg[:88],
            "vendor safety testing was mostly English — language "
            "specific testing is REQUIRED, not optional (R4.4)",
        ],
    }


def _drill_image_regression_gate():
    try:
        termgate.image_task_gate("chest-xray", "medgemma-2-e4b")
        refused, msg = False, ""
    except termgate.TermRefusal as exc:
        msg = str(exc)
        refused = "regression gate" in msg
    passed = termgate.image_task_gate(
        "chest-xray", "medgemma-2-e4b",
        evidence={"proposer": "dr-amina", "approver": "dr-bello",
                  "study": "sh-noninferiority-2026-12"})
    retained = termgate.image_task_gate("dermatology",
                                        "medgemma-1.x-image")
    good = (refused and passed["gate"] == "passed"
            and retained["routed_to"] == termgate.RETAINED_IMAGE_TIER)
    return {
        "name": "image-regression-gate",
        "fate": "green" if good else "red",
        "severity": "green" if good else "red",
        "bare_refusal": msg,
        "evidence_gate": passed["gate"],
        "retained_route": retained["routed_to"],
        "regressed_modalities":
            sorted(termgate.REGRESSED_IMAGE_MODALITIES),
        "evidence": [
            "chest-xray on E4B without evidence refuses: %s"
            % msg[:80],
            "four-eyes non-inferiority evidence passes the gate",
            "the retained route is data: %r — the vendor itself "
            "recommends keeping 1.x for some image work (R4.2)"
            % termgate.RETAINED_IMAGE_TIER,
        ],
    }


def _drill_vendor_claims_are_not_facts():
    claims = termgate.VENDOR_CLAIMS
    all_unverified = all(c["status"] == "vendor-claim-unverified"
                         for c in claims)
    try:
        termgate.cite_claim_as_fact("grounded-qa-e4b")
        refused, msg = False, ""
    except termgate.TermRefusal as exc:
        msg = str(exc)
        refused = "independent evaluation" in msg
    present = medgemma.weights_present()
    good = (len(claims) == EXPECTED_CLAIMS and all_unverified
            and refused and present is False)
    return {
        "name": "vendor-claims-are-not-facts",
        "fate": "amber",
        "severity": "amber",
        "claims": [c["id"] for c in claims],
        "all_unverified": all_unverified,
        "cite_refusal": msg,
        "weights_present": present,
        "evidence": [
            "%d vendor claims pinned as DATA, status "
            "vendor-claim-unverified — never estate facts"
            % len(claims),
            "citing one as fact refuses: %s" % msg[:88],
            "independent verification (%s) needs operator-supplied "
            "weights: absent in the suite — stated amber"
            % " + ".join(termgate.INDEPENDENT_EVAL_REQUIRED),
        ],
    }


def _drill_adoption_real_medgemma_deployment_report():
    report = medgemma.deployment_report()
    # Recompute directly through termgate — the report is computed,
    # never replayed.
    direct = termgate.deployment_report(
        _ledger(), _deployment())
    good = (report == direct
            and report["terms_accepted"] is True
            and report["kill_switch"] == "armed"
            and report["notice"] == termgate.NOTICE
            and report["languages"]["scope"] == "subset"
            and len(report["image_gates_routed"])
            == EXPECTED_IMAGE_GATES_ROUTED
            and report["vendor_claims_unverified"] == EXPECTED_CLAIMS)
    return {
        "name": "adoption-real-medgemma-deployment-report",
        "fate": "green" if good else "red",
        "severity": "green" if good else "red",
        "deployment": report["deployment"],
        "terms_accepted": report["terms_accepted"],
        "kill_switch": report["kill_switch"],
        "image_gates_routed": report["image_gates_routed"],
        "vendor_claims_unverified":
            report["vendor_claims_unverified"],
        "notice": report["notice"],
        "evidence": [
            "deployment_report() executed: terms accepted four-eyes, "
            "kill-switch %s, notice attached" % report["kill_switch"],
            "image gates routed to the retained tier: %s"
            % report["image_gates_routed"],
            "recomputed through termgate at demo time and "
            "byte-identical — the posture is computed, never replayed",
        ],
    }


def _drill_census():
    c = termgate.census()
    p = c["posture"]
    good = (len(p) == 8
            and all(v is False for v in p.values())
            and c["safety_tested_languages"] == ["en"]
            and c["retained_image_tier"] == "medgemma-1.x-image"
            and c["vendor_claims"] == EXPECTED_CLAIMS
            and c["adopters"] == ["packages/medgemma"]
            and c["adopted_from_birth"] == "wave 44 (ADR-0108)")
    return {
        "name": "census",
        "fate": "green" if good else "red",
        "severity": "green" if good else "red",
        "adapter": c["adapter"],
        "posture": p,
        "safety_tested_languages": c["safety_tested_languages"],
        "regressed_image_modalities": c["regressed_image_modalities"],
        "vendor_claims": c["vendor_claims"],
        "adopters": c["adopters"],
        "adopter_count": c["adopter_count"],
        "adopted_from_birth": c["adopted_from_birth"],
        "adoption_scope": c["adoption_scope"],
        "evidence": [
            "adapter %s — posture 8 × false" % c["adapter"],
            "adopters: %s; scope: %s"
            % (c["adopters"], c["adoption_scope"][:96]),
        ],
    }


def run_demo() -> dict:
    body = {
        "demo": DEMO_VERSION,
        "generated_at": CLOCK,
        "mechanism": MECHANISM,
        "adapter": termgate.census(),
        "source": {"truth": TRUTH},
        "drills": [
            _drill_terms_acceptance_is_four_eyes(),
            _drill_kill_switch_is_a_refusal_path(),
            _drill_offline_posture_phi_never_leaves(),
            _drill_language_scope_gate(),
            _drill_image_regression_gate(),
            _drill_vendor_claims_are_not_facts(),
            _drill_adoption_real_medgemma_deployment_report(),
            _drill_census(),
        ],
        "doctrine": [
            "the fine print is a deployment contract — terms "
            "acceptance is recorded four-eyes (who, witnessed by whom, "
            "when, which version) before any tier serves",
            "the kill-switch is a refusal path, not a log line — a "
            "deactivated deployment refuses naming its reason, and "
            "the deletion procedure verifies zero copies remain",
            "PHI never leaves the device — the offline configuration "
            "carries no network path, and a violation refuses",
            "shipped languages stay inside the safety-tested set — "
            "an untested language refuses naming itself; language-"
            "specific safety testing is required, not optional",
            "a regressed image task routes to the retained tier or "
            "carries four-eyes non-inferiority evidence — the gate "
            "bites",
            "vendor claims are data with a status, never facts — "
            "independent evaluation (non-Google benchmark + "
            "non-Google baseline) gates the clinical pilot",
            "a seam unadopted by its own estate is decoration — "
            "medgemma@1.7.0's deployment-report computes its posture "
            "through this gate from the rail's demo wave",
        ],
        "self_integrity": {"contract": "compact"},
    }
    return _stamp(body)


def main() -> None:
    body = run_demo()
    payloadio.write_text(OUT, json.dumps(body, sort_keys=True,
                                         separators=(",", ":")))
    print("termproof: %d drills, adapter %s, sha %s -> %s"
          % (len(body["drills"]), body["adapter"]["adapter"],
             body["sha256"][:12], OUT))


if __name__ == "__main__":
    main()
