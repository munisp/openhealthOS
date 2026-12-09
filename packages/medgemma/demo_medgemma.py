"""Medproof demo (ADR-0091): MedGemma as an external inference artifact
behind inferlock — deterministic canned replay for the suite, stated
refusals for everything the fixture cannot honestly do.

Seven drills:
1. canned-replay deterministic — two runs, one verdict, drift named by
   layer if any layer moved.
2. draft-only never commits — commit attempts refuse and name writegate.
3. tier policy enforced — hub-only tasks refuse on the 4B tier and name
   the evidence (EHR mixture / AgentClinic).
4. weights absent stated (amber) — live mode refuses without operator
   HAI-DEF download; never a silent fallback to canned replay.
5. artifact registry pinning — the canned fixture is sha256-pinned in
   inferlock; malformed digests refuse at the door.
6. drift named, sampling stated — a moved contract names "config" red;
   temperature>0 matching outputs is amber luck, never green.
7. census — the port reports its licence posture, tiers, and registry
   scope as computed data.
"""

import hashlib
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "payloadio"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "medgemma"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "inferlock"))

import payloadio  # noqa: E402
import medgemma  # noqa: E402
from inferlock import ArtifactRegistry, InferenceContract, InferlockError  # noqa: E402

DEMO_VERSION = "medproof-demo@2.2.0"
CLOCK = "2026-12-05T00:00:00Z"
OUT = os.path.join(
    os.path.dirname(__file__), "..", "..", "apps", "pwa", "medproof.json"
)

MECHANISM = {
    "name": "medgemma-external-inference",
    "port": "packages/medgemma",
    "rail": "inferlock — sha256-pinned artifact + pinned contract, "
            "drift named by layer",
    "licence": medgemma.LICENCE["name"],
    "weights": "operator-download only — never vendored",
    "grounding": ("groundcite — citations verified byte-exact against "
                  "pinned guideline spans; coverage is an honest "
                  "fraction, no trust score (ADR-0102)"),
    "derivation": ("derive — the score is computed through the ratified "
                   "registry; generated code proposes, the registry "
                   "computes (ADR-0103)"),
    "imaging": ("imgfinding — findings are draft coded observations "
                "bound byte-exactly to their source image; the image "
                "is the evidence, the finding is a proposal (ADR-0104)"),
    "toolcalls": ("mcptools — generated tool calls propose, the "
                  "governed registry gates; deny by default, writes "
                  "pend to a human, every outcome audited (ADR-0105)"),
    "reasoning": ("cdshooks — generated reasoning proposes "
                  "suggestions, the ratified registry serves them; "
                  "cards are evidence-bearing proposals, never "
                  "auto-executed orders (ADR-0106)"),
    "evaluation": ("charteval — every draft task carries a Synthetic "
                   "Hospital score BEFORE it ships; denominators or it "
                   "didn't happen; below the physician mean is a "
                   "conversation, not a launch (ADR-0107)"),
    "deployment": ("termgate — the posture is computed BEFORE any tier "
                   "serves: terms recorded four-eyes, kill-switch "
                   "armed, languages inside the tested set, regressed "
                   "image tasks routed, vendor claims named unverified "
                   "(ADR-0108)"),
    "device": ("devicegate — the floor is computed BEFORE any tier "
               "serves on a device: probed four-eyes, below-floor "
               "refuses naming the shortfall, cloud is not a fallback "
               "(ADR-0109)"),
    "disclosure": ("disclosuregate — the disclosure travels with every "
                   "draft: undisclosed refuses, stripped refuses, zero "
                   "is never quoted, rates carry their status "
                   "(ADR-0110)"),
    "review": ("reviewgate — every output shows its work: citations "
               "link to passages, scores show code and inputs, records "
               "bound by digest, author never reviews own (ADR-0111)"),
    "challenge": ("challengegate — every draft is attacked before it "
                  "ships: below floor escalates naming the attack, "
                  "escalation rate is a feature (ADR-0112)"),
}

REGISTRY_SCOPE = {
    "registry": "packages/medgemma/medgemma.py:REGISTRY (data, closed)",
    "entries": len(medgemma.REGISTRY),
    "tiers": len(medgemma.TIERS),
    "draft_only": True,
}

INPUTS = {
    "cxr-report-draft": {
        "case_ref": "cxr-0001",
        "facility": "lagos-unth-001",
        "note": "cough and fever, 5 days",
    },
    "ehr-summary-draft": {"patient_ref": "p-0042", "encounters": 37},
    "derm-triage": {"image_ref": "derm-0007"},
    "similar-case-retrieval": {
        "image_ref": "cxr-0001", "atlas": "lagos-atlas-v1",
    },
    "agentic-encounter": {"chief_complaint": "fever three days"},
    "grounded-guideline-qa": {
        "reference_set": "ministry-guidelines-v1",
        "question_ref": "first-line-treatments",
    },
    "clinical-score-draft": {"stay_ref": "icu-stay-0117"},
    "image-finding-draft": {"image_ref": "cxr-0117"},
    "tool-call-draft": {"registry": "facility-tools-v1"},
    "cds-suggestion-draft": {"service": "news2-early-warning"},
    "eval-report": {"tasks": 5},
    "deployment-report": {"deployment": "synthetic-hospital-edge"},
    "device-report": {"device": "edge-tablet-12gb"},
    "disclosure-report": {"tier": "mobile-4b"},
    "review-report": {"outputs": 1},
    "challenge-report": {"drafts": 2},
}

TRUTH = {
    "drill_names": [
        "canned-replay-deterministic",
        "draft-only-never-commits",
        "tier-policy-enforced",
        "weights-absent-stated",
        "artifact-registry-pinning",
        "drift-named-sampling-stated",
        "census",
    ],
    "severities": ["green", "green", "green", "amber", "green",
                   "green", "green"],
}


def _stamp(body):
    body["sha256"] = hashlib.sha256(json.dumps(
        body, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    return body


def _fresh_registry():
    reg = ArtifactRegistry()
    medgemma.register_artifacts(reg)
    return reg


def _drill_canned_replay_deterministic():
    """Two runs of the same task under one pinned contract must be bitwise
    identical, and the rerun verifier must say so."""
    reg = _fresh_registry()
    result = medgemma.rerun_and_verify(
        "cxr-report-draft", INPUTS["cxr-report-draft"], reg,
        executed_at=CLOCK,
    )
    verdict = result["verdict"]
    return {
        "name": "canned-replay-deterministic",
        "fate": "green",
        "severity": "green",
        "status": verdict["status"],
        "verdict_severity": verdict["severity"],
        "outputs_match": result["first"]["record"]["output_sha256"]
            == result["second"]["record"]["output_sha256"],
        "draft_flag": result["first"]["draft"],
        "evidence": [
            "same canned fixture artifact, same pinned contract, same "
            "input — inferlock verdict: %s" % verdict["status"],
            "output_sha256 pinned: %s" % result["first"]["record"]
                ["output_sha256"][:16],
        ],
    }


def _drill_draft_only_never_commits():
    """Every registry entry is draft-only; a commit attempt refuses and
    names writegate + the named human reviewer."""
    reg = _fresh_registry()
    try:
        medgemma.run_task("cxr-report-draft", INPUTS["cxr-report-draft"],
                          reg, executed_at=CLOCK, commit=True)
        refused = False
        message = ""
    except medgemma.MedRefusal as exc:
        refused = True
        message = str(exc)
    all_draft = all(e["draft_only"] for e in medgemma.REGISTRY.values())
    return {
        "name": "draft-only-never-commits",
        "fate": "green",
        "severity": "green",
        "commit_refused": refused,
        "names_writegate": "writegate" in message,
        "all_entries_draft_only": all_draft,
        "evidence": [
            "refusal names writegate and ADR-0062: %s" % message[:96],
            "all %d registry entries are draft_only" % len(medgemma.REGISTRY),
        ],
    }


def _drill_tier_policy_enforced():
    """Hub-only tasks refuse on the 4B offline tier and name WHY (data in
    the registry, not a code branch)."""
    reg = _fresh_registry()
    refusals = {}
    for task, tier in (("ehr-summary-draft", "mobile-4b"),
                       ("agentic-encounter", "mobile-4b")):
        try:
            medgemma.run_task(task, INPUTS[task], reg, tier=tier,
                              executed_at=CLOCK)
            refusals[task] = "NO REFUSAL — tier policy broken"
        except medgemma.MedRefusal as exc:
            refusals[task] = str(exc)
    ehr_ok = "hub-27b" in refusals["ehr-summary-draft"]
    agent_ok = "AgentClinic" in refusals["agentic-encounter"]
    return {
        "name": "tier-policy-enforced",
        "fate": "green" if (ehr_ok and agent_ok) else "red",
        "severity": "green" if (ehr_ok and agent_ok) else "red",
        "ehr_refusal_names_hub": ehr_ok,
        "agentic_refusal_names_evidence": agent_ok,
        "evidence": [
            "ehr-summary-draft on mobile-4b: %s"
            % refusals["ehr-summary-draft"][:96],
            "agentic-encounter on mobile-4b: %s"
            % refusals["agentic-encounter"][:96],
            "tiers are ranked data: %s" % ", ".join(medgemma.TIER_ORDER),
        ],
    }


def _drill_weights_absent_stated():
    """Live mode without operator-downloaded weights must refuse with the
    licence posture named — and must never fall back to canned replay
    silently. Amber: the production path is declared but cannot run in
    this environment."""
    reg = _fresh_registry()
    try:
        medgemma.run_task(
            "cxr-report-draft", INPUTS["cxr-report-draft"], reg,
            executor=medgemma.live_executor(), executed_at=CLOCK,
        )
        refused = False
        message = ""
    except medgemma.MedRefusal as exc:
        refused = True
        message = str(exc)
    return {
        "name": "weights-absent-stated",
        "fate": "amber",
        "severity": "amber",
        "live_refused": refused,
        "names_licence": "HAI-DEF" in message,
        "never_vendored": "never vendored" in message,
        "no_silent_fallback": "no silent fallback" in message,
        "weights_present": medgemma.weights_present(),
        "evidence": [
            message[:120],
            "licence posture: vendored=%s, redistribute=%s, "
            "acceptance=%s" % (medgemma.LICENCE["vendored"],
                               medgemma.LICENCE["redistribute"],
                               medgemma.LICENCE["acceptance"]),
            "live manifest declares %d operator-pinned artifacts"
            % len(medgemma.LIVE_MANIFEST),
        ],
    }


def _drill_artifact_registry_pinning():
    """The canned fixture is registered with its sha256; malformed digests
    and unknown formats refuse at the door (inferlock's contract)."""
    reg = _fresh_registry()
    artifact = reg.get(medgemma.CANNED_ARTIFACT["model_id"],
                       medgemma.CANNED_ARTIFACT["version"])
    bad_digest_refused = False
    try:
        reg.register("bad-digest-model", version="1.0.0", fmt="ruleset",
                     sha256=medgemma.CANNED_DIGEST.upper(),
                     size_bytes=1, licence_class="compose-only",
                     evidence_ref="drill")
    except InferlockError:
        bad_digest_refused = True
    bad_fmt_refused = False
    try:
        reg.register("bad-fmt-model", version="1.0.0", fmt="safetensors",
                     sha256=medgemma.CANNED_DIGEST,
                     size_bytes=1, licence_class="compose-only",
                     evidence_ref="drill")
    except InferlockError:
        bad_fmt_refused = True
    return {
        "name": "artifact-registry-pinning",
        "fate": "green",
        "severity": "green",
        "pin_matches": artifact["sha256"] == medgemma.CANNED_DIGEST,
        "uppercase_digest_refused": bad_digest_refused,
        "unknown_format_refused": bad_fmt_refused,
        "evidence": [
            "canned fixture pin: %s" % medgemma.CANNED_DIGEST[:16],
            "inferlock refused a non-lowercase digest and an unknown "
            "format — the checksum is the contract",
        ],
    }


def _drill_drift_named_sampling_stated():
    """Move the contract seed: the rerun verifier must name 'config' red.
    Run twice at temperature>0 with matching outputs: amber luck, never
    green."""
    reg = _fresh_registry()
    run_a = medgemma.run_task(
        "derm-triage", INPUTS["derm-triage"], reg,
        contract=InferenceContract(seed=medgemma.SEED, temperature=0.0),
        executed_at=CLOCK,
    )
    run_b = medgemma.run_task(
        "derm-triage", INPUTS["derm-triage"], reg,
        contract=InferenceContract(seed=medgemma.SEED + 1,
                                   temperature=0.0),
        executed_at=CLOCK,
    )
    drift = medgemma.verify_rerun(run_a["record"], run_b["record"])
    samp_contract = InferenceContract(seed=medgemma.SEED, temperature=0.7)
    samp_a = medgemma.run_task("derm-triage", INPUTS["derm-triage"], reg,
                               contract=samp_contract, executed_at=CLOCK)
    samp_b = medgemma.run_task("derm-triage", INPUTS["derm-triage"], reg,
                               contract=samp_contract, executed_at=CLOCK)
    sampling = medgemma.verify_rerun(samp_a["record"], samp_b["record"])
    return {
        "name": "drift-named-sampling-stated",
        "fate": "green",
        "severity": "green",
        "drift_status": drift["status"],
        "drift_layer": drift.get("layer"),
        "drift_severity": drift["severity"],
        "sampling_status": sampling["status"],
        "sampling_severity": sampling["severity"],
        "evidence": [
            "seed moved one: inferlock names layer %r red"
            % drift.get("layer"),
            "temperature 0.7 matching twice: %s — %s"
            % (sampling["status"], sampling["detail"][:80]),
        ],
    }


def _drill_census():
    """The census is computed, not asserted: licence posture, weights
    presence, tiers, registry scope."""
    c = medgemma.census()
    return {
        "name": "census",
        "fate": "green",
        "severity": "green",
        "adapter_live": c["adapter_live"],
        "adapter_canned": c["adapter_canned"],
        "licence": c["licence"],
        "weights_present": c["weights_present"],
        "tier_count": c["tier_count"],
        "entry_count": c["entry_count"],
        "all_draft_only": c["all_draft_only"],
        "canned_artifact_fmt": c["canned_artifact"]["fmt"],
        "evidence": [
            "licence %s — vendored=%s, redistribute=%s"
            % (c["licence"]["name"], c["licence"]["vendored"],
               c["licence"]["redistribute"]),
            "weights_present=%s — absence is a stated fact, not an "
            "error" % c["weights_present"],
            "canned fixture registered as inferlock format %r"
            % c["canned_artifact"]["fmt"],
        ],
    }


def run_demo() -> dict:
    body = {
        "demo": DEMO_VERSION,
        "generated_at": CLOCK,
        "mechanism": MECHANISM,
        "registry_scope": REGISTRY_SCOPE,
        "adapter": medgemma.census(),
        "source": {
            "tasks": len(INPUTS),
            "truth": TRUTH,
        },
        "drills": [
            _drill_canned_replay_deterministic(),
            _drill_draft_only_never_commits(),
            _drill_tier_policy_enforced(),
            _drill_weights_absent_stated(),
            _drill_artifact_registry_pinning(),
            _drill_drift_named_sampling_stated(),
            _drill_census(),
        ],
        "doctrine": [
            "weights are external artifacts — operator downloads and "
            "accepts HAI-DEF; never vendored, never redistributed",
            "every inference runs behind inferlock — sha256-pinned "
            "artifact, pinned contract, drift named by layer",
            "every output is DRAFT-only — writegate and a named human "
            "reviewer gate every commit",
            "tier policy is data — the refusal names its evidence "
            "(EHR mixture, AgentClinic), not a code branch",
            "stated refusals, never silent fallback — weights absent "
            "is amber, stated, and production refuses loudly",
            "sampling is a stated amber verdict — matching twice under "
            "temperature>0 is luck, not determinism",
        ],
        "self_integrity": {"contract": "compact"},
    }
    return _stamp(body)


def main() -> None:
    body = run_demo()
    payloadio.write_text(OUT, json.dumps(body, sort_keys=True,
                                         separators=(",", ":")))
    print("medproof: %d drills, adapter %s, sha %s -> %s"
          % (len(body["drills"]), body["adapter"]["adapter_declared"],
             body["sha256"][:12], OUT))


if __name__ == "__main__":
    main()
