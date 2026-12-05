# ADR-0106: CDSProof — generated reasoning proposes; the ratified registry serves

- Status: accepted
- Date: 2026-12-06
- Wave: 42 (README row 247)

## Context

Waves 38–41 answered MedGemma 2's grounded-QA, MedCalc, multimodal
imaging, and native tool calling headlines with verification,
computation, evidence, and gating rails. The last headline in the
2026-12-03 release is the **26B MoE's multi-step clinical reasoning** —
the hub-tier capability that turns patient context into a reasoned
recommendation. That capability raises the question every clinical
decision support system raises: **what makes a recommendation safe to
show a clinician?** A generated recommendation is a string — it carries
no evidence grading, no source, no approval trail, and no guarantee
about the completeness of the record it was computed from. A
recommendation computed from half a record is a wrong recommendation
wearing a confident summary.

The estate already owns the answer: the cdshooks clean-room CDS Hooks
2.0 service layer (ADR-0060) — declared hooks, four-eyes ratified
services, prefetch contracts, hash-chained audit. But cdshooks predates
the demo-surface doctrine: no stamped payload, no board, no proofindex
registration, no census. **A seam unadopted by its own estate is
decoration** — and an unobserved rail is a rail nobody can verify.

## Decision

1. **Generated reasoning PROPOSES; the ratified registry SERVES.** The
   estate adopts MedGemma 2's multi-step clinical reasoning as a DRAFT
   task (hub-27b only — AgentClinic evidence: 4B is poorly suited to
   multi-step reasoning) whose CDS suggestions are SERVED through the
   cdshooks registry at execution time — never emitted by the model's
   own runtime. UNKNOWN_HOOK_SERVED=False, UNRATIFIED_SERVED=False,
   PREFETCH_IMPROVISED=False, AUTO_EXECUTES=False are pinned as census
   data.
2. **A card is an evidence-bearing proposal, never an order.** Cards
   carry summary, indicator, and source — a card without a summary is
   not a card, and a card without a source is an opinion. No card
   auto-executes; suggestions defer to the ordering clinician through
   writegate (ADR-0062's law).
3. **Four-eyes is enforced, not documented.** Services are proposed
   and ratified by different hands; an unratified service refuses to
   run, naming its status — decision support nobody approved is
   decision support nobody owns.
4. **Prefetch is a contract.** A service declares what it needs; a
   call missing a prefetch key refuses with the missing keys named —
   a card computed from half a record is a wrong card wearing a
   confident summary.
5. **Hook names are declared data.** patient-view, order-select,
   order-sign, encounter-discharge — an unknown hook is refused,
   never defaulted.
6. **Absence is not a value.** An unrated renal rule returns a stated
   hand — "unrated is not clearance" — never silence; adapters never
   fabricate: if the underlying package raises, the call fails with
   the reason, never an invented card.
7. **Adopted from the demo wave.** medgemma@1.5.0's
   cds-suggestion-draft task (min_tier hub-27b, draft-only) is the
   registry's FIRST LLM adopter: the canned executor builds the
   four-eyes ratified registry (dr-amina proposes, dr-bello ratifies),
   serves the pinned ICU vitals through news2-early-warning
   (NEWS2 14 — high risk, single-parameter 3 on AVPU=V, escalation
   criteria met, indicator critical), and returns cards with source
   labels at execution time. The adoption scope is stated: medgemma is
   the estate's only LLM task emitting CDS suggestions; charting,
   earlywarn, and drugkb serve through the registry directly.

## Alternatives refused

- **A CDS Hooks client library** — refused for dependency purity, not
  licence (ADR-0005): the estate IS the EHR, so it doesn't buy a
  gateway; the clean-room service layer is the exposure, stdlib only.
- **Auto-executing suggestions** — refused: CDS Hooks suggestion
  semantics are proposals; auto-execution is writegate's law broken.
- **Best-effort prefetch** — refused: a missing prefetch key is a
  refusal, not a degraded card; degraded evidence graded as confident
  is the classic CDS failure mode.

## Consequences

- packages/cdshooks gains census() (adapter, version, hooks,
  indicators, services count, posture, adopters, adoption scope as
  data) — behaviour of the registry itself is unchanged.
- cdsproof-demo@1.0.0 ships eight deterministic drills (severities
  green ×5, amber live-reasoning-unverified, green ×2) →
  apps/pwa/cdsproof.json → apps/pwa/cdsproof.html, registered in the
  proof index (52 payloads: compact ×44, spaced-utf8 ×8), the refresh
  rail (45 recipes: 40 file-kind), and the meta gate (45 exporters).
- medgemma@1.5.0 gains the cds-suggestion-draft task, the REASONING
  block, the canned NEWS2 fixture, and the census reasoning block;
  medproof-demo@1.5.0.
- Suite: 4,037 → 4,052 passed; the six freshness reds pre-commit are
  the wave-internal disk-vs-HEAD semantics (twenty-second
  confirmation); post-commit green.
