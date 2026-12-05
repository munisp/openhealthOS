# ADR-0103: DeriveProof — generated code proposes; the ratified registry computes

- Status: accepted
- Date: 2026-12-06
- Wave: 39 (README row 244)

## Context

Wave 38 (ADR-0102) answered MedGemma 2's "shows its sources" headline
with the GroundCite verification rail. MedGemma 2's other headline
capability is **generating Python code to compute clinical scores**
(MedCalc-Bench-verified, +10%/+56% relative over Gemma 4). A generated
snippet that computes a SOFA score is exactly the failure mode the
estate's derive registry was built against in the v1m era: M4Bench
(arXiv:2610.37459) measured agents improvising derivation choices and
found errors concentrate in output grain and missingness conventions —
public concept code silently defaults missing SOFA organs to zero.

The derive package (ratified registry, four-eyes, refuse-missingness,
validate_output) is the estate's existing answer, but it predates the
demo-surface doctrine: no stamped payload, no board, no proofindex
registration, no census. **A seam unadopted by its own estate is
decoration** — and an unobserved rail is a rail nobody can verify.

## Decision

1. **Generated code proposes; the ratified registry computes.** The
   estate adopts MedGemma 2's MedCalc-style capability as a DRAFT task
   whose score is COMPUTED through the derive registry at execution
   time — never emitted by a generated snippet. GENERATED_CODE_COMPUTES
   =False is pinned as data in the derive census.
2. **A derivation is declared, versioned data.** Source items, window,
   missingness rule, output grain, value range, reference — proposed
   and ratified four-eyes. The hand that proposes never ratifies; an
   unratified spec refuses compute naming its status (a template score
   is a placeholder, not a number). UNRATIFIED_COMPUTES=False.
3. **Absence is not a value.** Missing inputs follow the spec's
   missingness rule and the default rule is refuse (SILENT_DEFAULTS
   =False): SOFA missing components refuses rather than zeroing organs;
   KDIGO without a baseline creatinine refuses — an invented baseline
   is the classic AKI misderivation; a suspected-infection pair with
   one timestamp refuses.
4. **Output is checked, not trusted.** validate_output names duplicate
   keys, null keys, coverage gaps, extra keys, and out-of-range values
   (OUTPUT_TRUSTED_UNCHECKED=False) — the checks M4Bench found agents
   failing even when their values were close.
5. **Grain is declared, never assumed.** Every result carries its
   spec's output grain and fingerprint; per-stay-per-day is not
   per-stay. A score without a grain is a number without a unit.
6. **A starter subset is stated amber.** The built-in Charlson ICD-10
   map is a STARTER SUBSET; unmapped codes are absent, not
   zero-weight-by-fiat; a full deployment map is operator-supplied.
7. **Adopted from the demo wave.** medgemma@1.2.0's
   clinical-score-draft task (min_tier mobile-4b, draft-only) is
   derive's FIRST adopter: the canned executor builds the ratified
   registry four-eyes (dr-amina proposes, dr-bello ratifies), computes
   the pinned ICU fixture's SOFA (=10) at execution time, and returns
   the spec fingerprint, per-organ components, and declared grain with
   the number. The adoption scope is stated: medgemma is the estate's
   only LLM task emitting a clinical score; every other consumer
   computes through the registry directly.

## Consequences

- packages/derive/ gains census() (posture as data, adopters, stated
  scope), demo_derive.py (deriveproof-demo@1.0.0, 8 drills, sev
  [g×5, amber(charlson-starter-subset), g×2]), test_demo_derive.py
  (13 tests). Existing port tests (11) unchanged and green.
- apps/pwa/deriveproof.json + deriveproof.html board; registered in the
  proof index (49 payloads: compact ×41, spaced-utf8 ×8), the refresh
  rail (42 recipes: 37 file-kind, 5 hash-kind covering 12 payloads),
  and the meta gate (42 exporters).
- packages/medgemma/ bumps to medgemma@1.2.0 / medproof-demo@1.2.0:
  REGISTRY +clinical-score-draft, a DERIVATION block names the engine,
  pattern, and score; census() gains a derivation section. The canned
  artifact moves to version 1.2.0 with its digest recomputed from the
  data (CANNED_OUTPUTS gained the pointer entry).
- groundcite is untouched — grounding and derivation are distinct
  rails; its adoption census stays at one site and states its scope.
- vhc-shell-v38 caches the new board and payload.
