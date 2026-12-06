# ADR-0110: DisclosureGate — the error-rate disclosure rail

- Status: accepted
- Date: 2026-12-06
- Wave: 46 (README row 251)

## Context

Wave 44 (ADR-0108) operationalized the terms; wave 45 (ADR-0109) the
device floor. The requirements specification's remaining gate is
R4.3 — error-rate disclosure. The vendor itself publishes a factual
error rate (~15% on the prior generation, Nature Medicine), and the
spec's demand is that deployments DISCLOSE the error posture, not
bury it. Before this wave, nothing in the estate refused an
undisclosed draft: an output that omits the disclosure would have
looked like cleaner output, and a paraphrased disclosure would have
been a quiet strip.

## Decision

1. **The disclosure travels with the draft.** `assert_disclosed`
   demands the verbatim `DISCLOSURE_TEXT` on every draft; an
   undisclosed draft refuses citing R4.3, and a paraphrased
   disclosure refuses as a strip. Omitting it is not cleaner output —
   it is the violation the gate names.
2. **Zero is never quoted.** `assert_rate_never_zero` refuses a zero
   or negative rate (no generative system is infallible), a missing
   rate (absence is not a value), booleans-as-numbers, and any value
   ≥ 1.
3. **Rates are data with a status.** `ERROR_DISCLOSURES` pins the
   factual-error rate (0.15, nature-medicine-vendor-stated) and the
   ASR WER (0.10, vendor-model-card), both
   `vendor-stated-unverified`. Unknown disclosure ids refuse naming
   candidates.
4. **Graduation is four-eyes.** A vendor-stated rate becomes
   `estate-measured` only through named proposer and approver;
   self-ratified, unnamed, and evidence-free graduations refuse.
5. **Honesty is structural, not arithmetic.** The gate never
   computes a safety score — the disclosure exists whether or not
   the measurement has run.
6. **Adoption from the demo wave.** medgemma@1.9.0
   `disclosure_report()` computes the posture THROUGH disclosuregate
   at call time against two pinned synthetic-hospital drafts — first
   adopter, from birth.
7. **stdlib-exact.** ADR-0005 holds: no compliance SDK, no document
   library. The posture is checked data; no seed because there is no
   randomness.

## Alternatives refused

- **A computed safety score** — honesty is structural, not
  arithmetic; a score would be a second, unratified disclosure.
  Refused.
- **Warning banners instead of refusals** — a banner is a posture
  that hopes; a refusal is a posture that holds. Refused.
- **Allowing paraphrased disclosures** — a paraphrase is a strip
  with better manners; verbatim or refused. Refused.
- **Vendor rates as estate facts** — vendor-stated is a status, not
  a measurement; graduation only through four-eyes estate evidence.

## Consequences

- New package `packages/disclosuregate` (engine + 26 unit tests +
  demo + 14 demo tests); suite 4,159 → 4,199 (+40).
- medgemma@1.9.0: `DISCLOSURE` block, `DISCLOSURE_FIXTURE`,
  `disclosure_report()`, census `+disclosure`; medproof-demo@1.9.0.
  Adopter version pins in termgate/devicegate demo tests bumped same
  wave (wave-45 gotcha, applied).
- `disclosureproof-demo@1.0.0`: 8 drills, severities
  `[g×5, amber(live-measurement-unverified), g×2]`; board
  `apps/pwa/disclosureproof.html` screenshot-verified.
- Cascade pins: proofindex 55→56 (compact×48), refresh recipes 48→49
  (44 file-kind), adrchain 109→110, ledgergate 250→251 (248 parent),
  payloadio 56→57 scans / 49→50 writers (scans constant bumped same
  wave), sw vhc-shell-v44→v45, README row 251.
