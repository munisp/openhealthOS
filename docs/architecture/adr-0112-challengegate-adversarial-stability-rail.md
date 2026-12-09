# ADR-0112: ChallengeGate — the adversarial-stability rail (wave 48, row 253)

## Status
Accepted (wave 48, 2026-12-06). Operationalizes the adversarial-validation
insight from the MedGemma ecosystem review (CXR-Sentinel pattern).

## Context
ReviewGate (ADR-0111) made the unreviewable refuse. ChallengeGate attacks
every draft BEFORE it ships: the gate perturbs each draft with a closed
vocabulary of adversarial attacks, recomputes the verdict per variant, and
measures stability. A draft that collapses under attack is not silently
served — it escalates to a human naming the attack that broke it.

## Decisions
1. challengegate@1.0.0 ships stdlib-exact, adopted from birth by
   medgemma@2.1.0 — a seam unadopted by its own estate is decoration.
2. PERTURBATIONS is a closed vocabulary of exactly 3: entity-removal,
   confounder-injection, severity-flip. Unknown attacks refuse, naming
   candidates.
3. Every variant carries a boolean `changed` verdict — data, never prose.
4. STABILITY_FLOOR = 0.5 is data, never hardcoded into a verdict: zero,
   one, boolean, and prose floors refuse. Exact-floor stability approves —
   the floor bites only below, never at.
5. Below-floor drafts escalate to a human naming their attackers —
   instability is never served silently.
6. The escalation rate is reported as data: a gate that never escalates
   is decoration. An empty draft set states a null rate, never crashes.
7. medgemma@2.1.0 computes challenge_report() THROUGH challengegate; its
   census gains a challenge block (inserted before review);
   medproof-demo@2.1.0 pins the adoption.

## Refused alternatives
- Open vocabulary of attacks: refused — an open set cannot refuse the
  unknown by name.
- Adversarial testing at development time only: refused — every production
  draft is attacked, not just dev fixtures.
- Silent downgrade on instability: refused — instability escalates, never
  serves quietly.
- Live adversary fetched during the gate: refused — posture flag
  live_adversary_fetched stays False; stability binds variants, never
  network truth.

## Consequences
- Suite pins 4,283 (+44: 26 unit + 18 demo) with 6 expected freshness
  reds pre-commit.
- challengeproof-demo@1.0.0: 8 drills [g×5, amber(live-attack-unverified),
  g×2]; board sha 3baec00b0b86; node suite 148/148.
- Cascade: proofindex 58 (compact×50/spaced×8); refreshproof 51 recipes
  (46 file-kind); meta-gate exporters 51; adrchain 112; ledgergate 253
  rows (250 parent comment); payloadio 59 scans / 52 writers; sw
  vhc-shell-v47; README row 253.
- Adopter pins bumped same wave: termgate, devicegate, disclosuregate,
  reviewgate medgemma 2.0.0→2.1.0.
