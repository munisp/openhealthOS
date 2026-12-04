# ADR-0091: MedGemma as an external inference artifact behind inferlock

- Status: accepted
- Date: 2026-12-05
- Wave: 27 (README row 232)
- Refuses: vendoring or redistributing HAI-DEF-licensed model weights; silent fallback from live inference to canned replay in production runs; agentic encounters on the 4B tier; any commit of a MedGemma output without writegate and a named human reviewer
- References: ADR-0005 (stdlib-only packages), ADR-0062 (writegate), ADR-0071 (inferlock), aigov licence classes

## Context

MedGemma (Google Health) is the strongest open-weight health model family
evaluated for this platform: 4B multimodal, 27B multimodal, 27B text-only,
and the MedSigLIP 400M encoder. Reported capability is material for the
Nigeria/offline thesis — MedQA 86.2 on the 27B text model (best open model
at release besides a 671B comparator), 81% of CXR reports rated
same/superior in clinical decision-making, RadGraph F1 30.3 SOTA after RL
fine-tuning, evaluation on AfriMed-QA (a pan-African benchmark), and the
4B model running on a single GPU with mobile-class adaptability. Two
constraints shape the integration:

1. **Licence.** Model weights ship under the Health AI Developer
   Foundations (HAI-DEF) licence — a custom licence with a use policy,
   NOT Apache-2.0. The weights can therefore never be vendored into this
   repository, never redistributed by it, and never embedded in any
   artifact we produce. The operator downloads the weights and accepts
   the use policy; the sha256 is pinned in the artifact registry at that
   point.
2. **Determinism doctrine.** Every inference on this platform must run
   behind inferlock with a sha256-pinned artifact and a pinned contract,
   with drift named by layer and sampling a stated amber verdict. Every
   output must be DRAFT-only — writegate and a named human reviewer gate
   every commit (ADR-0062). AgentClinic evidence shows the 4B model is
   poorly suited to agentic tasks, so tier policy is a stated refusal,
   not a suggestion.

## Decision

1. **External artifact, never vendored.** MedGemma weights are an
   external runtime artifact. The port (packages/medgemma) is stdlib-only
   Python (ADR-0005) and contains no HAI-DEF material. LICENCE posture is
   stated data: `vendored: false`, `redistribute: false`,
   `acceptance: operator-download`. The live manifest declares the four
   expected artifacts (4B multimodal, 27B multimodal, 27B text,
   MedSigLIP 400M) with inferlock formats and compose-only licence class;
   the operator pins sha256 at download time. This port never fabricates
   digests for weights it does not hold.

2. **Two declared adapters, no silent fallback.** `medgemma-live` is the
   production adapter: an injected external runtime (never embedded — the
   port is stdlib-only). Weights absent is a stated refusal naming the
   HAI-DEF posture; runtime absent is a stated refusal naming ADR-0005;
   a digest mismatch is a stated refusal — the checksum is the contract.
   `stdlib-canned` is the deterministic suite/demo adapter: a pinned
   fixture of canned outputs replayed through inferlock, registered as a
   sha256-pinned artifact in the closed `ruleset` format class. A
   production run NEVER silently falls back to canned replay — the
   refusal is stated instead.

3. **Tier policy as ranked data.** Tiers are ranked entries, not code
   branches: siglip-400m (encoder: zero-shot classification and
   similar-case retrieval), mobile-4b (offline facility tier — single
   GPU / mobile-class, the Nigeria offline fit), hub-27b-text, hub-27b
   (ministry hub tier; EHR data appears only in the 27B multimodal
   mixture). Every registry entry names its minimum tier and the reason.
   Agentic encounters require the hub tier — the refusal names the
   AgentClinic evidence that 4B is poorly suited to agentic tasks.

4. **DRAFT-only through writegate.** Every registry entry is
   `draft_only: true`. `run_task(commit=True)` refuses and names
   writegate, ADR-0062, and the named human reviewer. All canned outputs
   are stamped `draft: true`. This matches Google's own disclaimer that
   MedGemma outputs are not for direct clinical use without review.

5. **inferlock is the only rail.** All runs delegate to `inferlock.run`
   with the canned fixture artifact (or an operator-pinned live artifact)
   and a pinned `InferenceContract` (seed 20261205, temperature 0.0).
   `verify_rerun` names drift by layer — artifact / config / input /
   runtime — and a temperature>0 pair that matches twice is a stated
   amber `sampling-config` verdict, never green. aigov's licence classes
   carry compose-only for all MedGemma artifacts; research-only stays
   shadow-mode per existing aigov policy.

6. **The demo proves the posture, not the model.** medproof pins seven
   drills: canned-replay determinism, draft-only-never-commits, tier
   policy enforced (hub-only refusals name the evidence), weights absent
   stated amber, artifact registry pinning (malformed digests and unknown
   formats refused at the door), drift named + sampling stated, and a
   computed census. The demo makes no claim about clinical accuracy —
   that evidence lives in the external evaluations (MedQA, CXR
   same/superior ratings, AfriMed-QA), not in this fixture.

## Consequences

- The platform gains a doctrine-clean executor-class adapter for the
  strongest open health model family, with the Nigeria offline fit (4B
  single-GPU / mobile-class) preserved as a first-class tier.
- Weights can be deployed by an operator who accepts HAI-DEF; the
  repository remains Apache-2.0-clean and redistributable.
- Every output reaches clinicians as a draft behind writegate; nothing
  commits without a named human reviewer.
- Stated refusals (weights absent, tier violation, agentic-on-4B) are
  auditable payload facts, not logs.
- The adapter does not replace the proof rail, FHIR posture, or
  determinism doctrine — it runs on top of them.
