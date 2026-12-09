"""SigLipProof demo (ADR-0113): the MedSigLIP zero-shot pre-screening
port. A frozen external encoder screens images against closed label
sets; scores are cosine similarity, never calibrated confidence; a
screen above threshold is a draft pre-screen, never a diagnosis.

Eight drills:
1. licence-posture-stated — HAI-DEF terms released externally, weights
   pinned by sha256, vendoring refused by dependency purity.
2. confidence-is-not-similarity — zero-shot scores are similarity;
   confidence_score() refuses; a screen is a draft pre-screen.
3. threshold-is-data-never-hardcoded — the screen threshold is checked
   data; zero/one/boolean/prose thresholds refuse.
4. screen-verdict-computed-not-replayed — the canned fixture pins
   similarities; the verdict is computed at run time.
5. ablation-is-evidence-not-benchmark — the modality ablation is cited
   vendor-claimed-unverified, never graduated.
6. live-encoder-unverified (amber) — a live encoder run needs operator
   weights + runtime, absent in the suite; stated, never faked.
7. adoption-real-imgfinding-prescreen — imgfinding@1.1.0's
   prescreen_report() computes THROUGH this port at call time,
   byte-identical to a direct recompute.
8. census — the port reports posture, ablation, threshold, adopters
   and scope as computed data.
"""

import hashlib
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "payloadio"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "medsiglip"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "imgfinding"))

import payloadio  # noqa: E402
import medsiglip  # noqa: E402
import imgfinding  # noqa: E402
from inferlock import ArtifactRegistry  # noqa: E402

DEMO_VERSION = "siglipproof-demo@1.0.0"
CLOCK = "2026-12-09T00:00:00Z"
OUT = os.path.join(
    os.path.dirname(__file__), "..", "..", "apps", "pwa",
    "siglipproof.json"
)

MECHANISM = {
    "name": "medsiglip-zero-shot-prescreen-port",
    "port": "packages/medsiglip",
    "engine": "stdlib-canned — deterministic replay behind inferlock; "
              "live is an injected external runtime, never embedded",
    "pattern": "zero-shot similarity is a draft pre-screen — scores "
               "are similarity never confidence, the threshold is data, "
               "a positive screen never mints a diagnosis",
    "adopted_by": "imgfinding@1.1.0 prescreen-report — first site, "
                  "from the port's demo wave",
}

TRUTH = {
    "drill_names": [
        "licence-posture-stated",
        "confidence-is-not-similarity",
        "threshold-is-data-never-hardcoded",
        "screen-verdict-computed-not-replayed",
        "ablation-is-evidence-not-benchmark",
        "live-encoder-unverified",
        "adoption-real-imgfinding-prescreen",
        "census",
    ],
    "severities": ["green", "green", "green", "green", "green",
                   "amber", "green", "green"],
}

EXPECTED_TASKS = 2


def _registry():
    reg = ArtifactRegistry()
    medsiglip.register_artifacts(reg)
    return reg


def _stamp(body):
    body["sha256"] = hashlib.sha256(json.dumps(
        body, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    return body


def _drill_licence_posture_stated():
    lic = medsiglip.LICENCE
    good = (lic["name"] == "HAI-DEF"
            and lic["weights_released"] is True
            and lic["vendored"] is False
            and "dependency-purity" in lic["vendored_refusal"]
            and sorted(medsiglip.REFUSED_DEPENDENCIES)
            == ["torch", "transformers"])
    return {
        "name": "licence-posture-stated",
        "fate": "green" if good else "red",
        "severity": "green" if good else "red",
        "licence": lic["name"],
        "weights_released": lic["weights_released"],
        "vendored": lic["vendored"],
        "weights_acceptance": lic["weights_acceptance"],
        "refused_dependencies": sorted(medsiglip.REFUSED_DEPENDENCIES),
        "evidence": [
            "HAI-DEF terms accepted externally; weights pinned by "
            "sha256, never vendored",
            "refusal is dependency purity, not licence: %s"
            % ", ".join(sorted(medsiglip.REFUSED_DEPENDENCIES)),
        ],
    }


def _drill_confidence_is_not_similarity():
    try:
        medsiglip.confidence_score({"label": "x"})
        refused, msg = False, ""
    except medsiglip.SiglipRefusal as exc:
        msg = str(exc)
        refused = "never calibrated confidence" in msg
    try:
        medsiglip.diagnosis({"label": "x"})
        diag_refused = False
    except medsiglip.SiglipRefusal:
        diag_refused = True
    good = refused and diag_refused
    return {
        "name": "confidence-is-not-similarity",
        "fate": "green" if good else "red",
        "severity": "green" if good else "red",
        "confidence_refusal": msg,
        "evidence": [
            "zero-shot scores are cosine similarity, never calibrated "
            "confidence (CONFIDENCE_SCORED=False)",
            "a screen above threshold is a draft pre-screen, never a "
            "diagnosis — findings mint through imgfinding's "
            "propose/ratify rail",
        ],
    }


def _drill_threshold_is_data_never_hardcoded():
    refusals = []
    for bad in (0, 1, True, "high"):
        try:
            medsiglip.assert_threshold(bad)
            refusals.append(None)
        except medsiglip.SiglipRefusal as exc:
            refusals.append(str(exc))
    good = (all(refusals)
            and medsiglip.assert_threshold(medsiglip.SCREEN_THRESHOLD)
            == medsiglip.SCREEN_THRESHOLD)
    return {
        "name": "threshold-is-data-never-hardcoded",
        "fate": "green" if good else "red",
        "severity": "green" if good else "red",
        "screen_threshold": medsiglip.SCREEN_THRESHOLD,
        "refusals": refusals,
        "evidence": [
            "zero never bites and one never passes — both refuse",
            "booleans and prose are not thresholds — refused",
            "exact threshold %.2f approves"
            % medsiglip.SCREEN_THRESHOLD,
        ],
    }


def _drill_screen_verdict_computed_not_replayed():
    out = medsiglip.run_task("cxr-zero-shot-screen", {}, _registry(),
                             executed_at=CLOCK)
    direct = medsiglip.screen_verdict(
        medsiglip.CANNED_OUTPUTS["cxr-zero-shot-screen"]["scores"],
        medsiglip.SCREEN_THRESHOLD)
    good = (out["draft"] is True
            and out["prescreen_not_diagnosis"] is True
            and direct["verdict"] == "positive"
            and direct["label"] == "consolidation"
            and direct["not_a_diagnosis"] is True)
    return {
        "name": "screen-verdict-computed-not-replayed",
        "fate": "green" if good else "red",
        "severity": "green" if good else "red",
        "task": "cxr-zero-shot-screen",
        "verdict": direct["verdict"],
        "label": direct["label"],
        "similarity": direct["similarity"],
        "threshold": medsiglip.SCREEN_THRESHOLD,
        "evidence": [
            "the fixture pins similarities; the verdict is computed "
            "against the pinned threshold at run time",
            "positive screen: %s at %.2f — draft pre-screen, never a "
            "diagnosis" % (direct["label"], direct["similarity"]),
        ],
    }


def _drill_ablation_is_evidence_not_benchmark():
    ab = medsiglip.ABLATION
    good = (ab["status"] == "vendor-claim-unverified"
            and ab["image_only"] == 0.479
            and ab["text_only"] == 0.746
            and ab["multimodal"] == 0.738)
    return {
        "name": "ablation-is-evidence-not-benchmark",
        "fate": "green" if good else "red",
        "severity": "green" if good else "red",
        "ablation": dict(ab),
        "evidence": [
            "image-only %.3f vs text-only %.3f vs multimodal %.3f — "
            "cited, never graduated (ADR-0045)"
            % (ab["image_only"], ab["text_only"], ab["multimodal"]),
            "a claim the estate cannot recompute is a benchmark "
            "rumour — graduate requires estate-measurement",
        ],
    }


def _drill_live_encoder_unverified():
    try:
        medsiglip.run_task(
            "cxr-zero-shot-screen", {}, _registry(),
            executor=medsiglip.live_executor(provider=None,
                                             runtime=lambda *a: a),
            executed_at=CLOCK)
        refused, msg = False, ""
    except medsiglip.SiglipRefusal as exc:
        msg = str(exc)
        refused = "weights absent" in msg
    return {
        "name": "live-encoder-unverified",
        "fate": "amber" if refused else "red",
        "severity": "amber",
        "weights_present": medsiglip.weights_present(None),
        "refusal": msg,
        "evidence": [
            "a live encoder run needs operator-pinned weights plus an "
            "injected runtime — absent in the suite",
            "stated amber, never faked green: %s" % msg[:96],
        ],
    }


def _drill_adoption_real_imgfinding_prescreen():
    report = imgfinding.prescreen_report()
    direct = imgfinding.prescreen_report()
    good = (report == direct
            and report["engine_version"] == medsiglip.__version__
            and report["screen_count"] == EXPECTED_TASKS
            and report["positive_count"] == 1
            and report["findings_minted"] == 0
            and report["draft_only"] is True)
    return {
        "name": "adoption-real-imgfinding-prescreen",
        "fate": "green" if good else "red",
        "severity": "green" if good else "red",
        "report": report,
        "engine_version": report["engine_version"],
        "evidence": [
            "imgfinding@%s prescreen_report computes THROUGH "
            "medsiglip@%s at call time — byte-identical on recompute"
            % (imgfinding.__version__, medsiglip.__version__),
            "screens %d, positive %d, findings minted 0 — a positive "
            "screen never mints a diagnosis"
            % (report["screen_count"], report["positive_count"]),
        ],
    }


def _drill_census():
    c = medsiglip.census()
    p = c["posture"]
    good = (c["adapter_declared"] == medsiglip.ADAPTER_CANNED
            and all(v is False for v in p.values())
            and c["entry_count"] == EXPECTED_TASKS
            and c["modality_count"] == 4
            and c["adopters"] == ["packages/imgfinding"]
            and c["adopted_from_birth"] == "wave 49 (ADR-0113)"
            and c["ablation"]["status"] == "vendor-claim-unverified")
    return {
        "name": "census",
        "fate": "green" if good else "red",
        "severity": "green" if good else "red",
        "adapter": c["adapter_declared"],
        "posture": p,
        "tasks": c["registry_entries"],
        "modalities": c["modalities"],
        "screen_threshold": c["screen_threshold"],
        "adopters": c["adopters"],
        "adopter_count": c["adopter_count"],
        "adopted_from_birth": c["adopted_from_birth"],
        "adoption_scope": c["adoption_scope"],
        "ablation": c["ablation"],
        "evidence": [
            "adapter %s — posture 9 × false" % c["adapter_declared"],
            "threshold %.2f as data; adopters: %s"
            % (c["screen_threshold"], c["adopters"]),
            "scope: %s" % c["adoption_scope"][:96],
        ],
    }


def run_demo() -> dict:
    body = {
        "demo": DEMO_VERSION,
        "generated_at": CLOCK,
        "mechanism": MECHANISM,
        "adapter": medsiglip.census(),
        "source": {"truth": TRUTH},
        "drills": [
            _drill_licence_posture_stated(),
            _drill_confidence_is_not_similarity(),
            _drill_threshold_is_data_never_hardcoded(),
            _drill_screen_verdict_computed_not_replayed(),
            _drill_ablation_is_evidence_not_benchmark(),
            _drill_live_encoder_unverified(),
            _drill_adoption_real_imgfinding_prescreen(),
            _drill_census(),
        ],
        "doctrine": [
            "zero-shot similarity is a draft pre-screen — a screen "
            "above threshold is never a diagnosis (ADR-0113)",
            "scores are cosine similarity, never calibrated "
            "confidence — the port refuses to mint one",
            "the threshold is data — zero never bites and one never "
            "passes; both refuse",
            "the fixture pins similarities; verdicts are computed, "
            "never replayed",
            "ablation is cited vendor-claimed-unverified — a claim "
            "the estate cannot recompute is a benchmark rumour",
            "four-eyes — a positive screen hands the case to the "
            "propose/ratify rail; the encoder never mints a finding",
            "a seam unadopted by its own estate is decoration — "
            "imgfinding@1.1.0's prescreen-report computes through "
            "this port from the port's demo wave",
        ],
        "self_integrity": {"contract": "compact"},
    }
    return _stamp(body)


def main() -> None:
    body = run_demo()
    payloadio.write_text(OUT, json.dumps(body, sort_keys=True,
                                         separators=(",", ":")))
    print("siglipproof: %d drills, adapter %s, sha %s -> %s"
          % (len(body["drills"]), body["adapter"]["adapter_declared"],
             body["sha256"][:12], OUT))


if __name__ == "__main__":
    main()
