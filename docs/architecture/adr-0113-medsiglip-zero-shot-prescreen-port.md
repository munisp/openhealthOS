# ADR-0113: MedSigLIP — the zero-shot pre-screen port (wave 49, row 254)

## Status
Accepted (wave 49, 2026-12-09). Ports the MedSigLIP insight from the
MedGemma ecosystem review: a zero-shot image-text encoder used as a
pre-screen, never as a diagnoser.

## Context
imgfinding mints findings; mjepa encodes audio/video. A gap sat between
them: no estate capability to cheaply pre-screen an image against a
closed label set BEFORE a finding is drafted. MedSigLIP fills it —
zero-shot similarity scores against a closed label vocabulary, draft-only
output, adopted from birth by imgfinding@1.1.0's prescreen_report.

## Decisions
1. medsiglip@1.0.0 ships stdlib-exact (ADR-0005). REFUSED_DEPENDENCIES
   = {torch, transformers} — refused for dependency purity, not licence.
2. LICENCE is stated as data: HAI-DEF, weights released, never vendored,
   acceptance external. Weights absent refuse; a live encoder is never
   fetched implicitly (live_encoder_fetched stays False).
3. Similarity is never confidence: confidence_scored stays False;
   confidence_score() and diagnosis() are refusal entry points.
4. SCREEN_THRESHOLD = 0.5 is data, never hardcoded into a verdict:
   zero never bites, one never passes, booleans and prose refuse —
   "booleans and prose are not thresholds".
5. screen_verdict is computed, never replayed: an empty score list
   refuses ("absence is not a value"); non-number scores refuse; the
   no-finding label never screens positive; positives are draft-only
   with not_a_diagnosis flags.
6. ABLATION is evidence, not a benchmark: image 0.479 / text 0.746 /
   multimodal 0.738 ship vendor-claim-unverified; graduation requires
   estate measurement.
7. REGISTRY is closed data: 2 zero-shot-screen tasks, 4 modalities,
   1 tier (siglip-400m); unknown tasks/modalities/operations refuse,
   naming candidates. run_task(commit=True) refuses — prescreens never
   commit.
8. Adopted from birth: imgfinding@1.1.0 prescreen_report computes two
   screens THROUGH medsiglip; its census gains a prescreen block;
   findings_minted stays 0. A seam unadopted by its own estate is
   decoration.

## Refused alternatives
- Confidence calibration on zero-shot scores: refused — similarity is
  not confidence; calibration would pretend otherwise.
- Positive screen auto-mints a finding: refused — prescreens draft,
  imgfinding mints; the rail never skips its own four-eyes.
- Vendoring the weights for offline use: refused — HAI-DEF redistribution
  is external-acceptance; vendored stays False, egress stays closed.
- Open label vocabulary: refused — an open set cannot refuse the
  unknown by name; LABEL_SETS is closed.
- Generation/training/fine-tuning surface: refused — the port encodes;
  generates/trains_models/fine_tunes all stay False.

## Consequences
- packages/medsiglip (medsiglip.py + test_medsiglip.py 39 tests +
  demo_medsiglip.py + test_demo_medsiglip.py) is the port.
- packages/imgfinding@1.1.0 gains PRESCREEN/PRESCREEN_FIXTURE/
  prescreen_report; test_demo_imgfinding pins evidence_engine
  "imgfinding:1.1.0".
- apps/pwa/siglipproof.{json,html} is the deterministic demo surface;
  medproof rail pins (termgate, devicegate, disclosuregate, reviewgate)
  stay at medgemma 2.1.0 — medgemma computes imgfinding pins
  dynamically, no cascade bump required.
- Full suite + node + freshness gate run in-wave; proofindex registers
  siglipproof; README gains row 254.
