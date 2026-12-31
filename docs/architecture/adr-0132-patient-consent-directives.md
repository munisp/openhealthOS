# ADR-0132: Patient-consent directives — a grant proposes, four eyes ratify

**Status:** Accepted — 2026-12-31 · **Wave:** 68 · **Ledger row:** 273

## Context

`appmarket` has gated patient-scoped launches on a consent reference since its first
wave — "absence is not consent." But the reference was an opaque string: nothing in
the estate governed how a consent directive is issued, witnessed, scoped, expired,
or revoked. A consent reference with no directive behind it is a signature with no
hand. In NDPA (Nigeria Data Protection Act) territory and across the continent,
consent is the load-bearing legal basis — and an unauditable one is a liability
dressed as compliance.

The estate already refuses unapproved writes (writegate), unratified redactions
(audiogate), and inferred mappings (schemagate). The consent-issuance seam itself
was the gap.

## Decision

Ship `consentgate@1.0.0` as a stdlib-only rail (ADR-0005) with these invariants:

- **Purposes are four-eyes closed data.** Five ratified purposes — `treatment`,
  `referral-sharing`, `teleconsultation`, `research-cohort`, `ai-training` —
  each with two named ratifiers. Unknown purposes refuse naming candidates;
  unratified purposes refuse ("four eyes, not two").
- **A grant PROPOSES, never applies.** Patient keys are declared pseudonymous
  strings; days are declared integers; `expires_day` strictly after
  `granted_day` — `backdates_grants` is False. The proposal is DRAFT.
- **Ratification is four-eyes.** A named grantor and a DISTINCT witness;
  self-witnessing refuses. `grants_without_witness` is False.
- **Verification never infers.** A wrong purpose is NAMED not consented
  ("never inferred across purposes"); an expired directive names days_over;
  a revoked directive names its revoker; a DRAFT is not consent — absence is
  not consent. A verification day before the grant day refuses: the clock
  never runs backwards.
- **Revocation is a recorded four-eyes act.** A double-revoke refuses —
  `revokes_without_record` is False; the record stands.
- **POSTURE 7 × False:** infers_consent, grants_without_witness,
  backdates_grants, revokes_without_record, expires_silently,
  mixes_patient_and_purpose_provenance, sells_consent.
- Live registry sync is stated unverified (amber), never a silent fallback.

## Adoption

`appmarket.consent_gate_report()` computes THROUGH consentgate from the rail's
demo wave — the launch-gate's consent reference now has a directive behind it.
A seam unadopted by its own estate is decoration.

## Consequences

- `ConsentProof` demo: 8 drills [g×5, amber(live-consent-registry-unverified),
  g×2], sha256-stamped payload at `apps/pwa/consentproof.json`,
  screenshot-verified board.
- Every consent reference in the estate can now resolve to a four-eyes,
  purpose-scoped, expiry-checked, revocation-recorded directive — matching
  the estate's propose-ratify-verify doctrine.
