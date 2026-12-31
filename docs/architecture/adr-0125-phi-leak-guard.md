# ADR-0125: phiguard post-de-identification leak-scoring rail

Status: accepted (wave 61)
Date: 2026-12-31

## Context

De-identification pipelines claim clean output; almost none RE-CHECK
it. PJI 2.6.0's PHI Guard pattern — a small model scoring de-
identified runs for leftover identifiers, with a release calculator
gating on confidence — is the missing second reader. A de-identified
document nobody re-checks is a hope, not a release.

## Decisions

1. **The guard never trusts the producing pipeline.** It is a second
   reader with its own registry; trusts_producing_pipeline=False.
2. **Identifier classes are four-eyes closed data.** Five classes
   (person-names, dates-of-service, record-numbers, contact-points,
   small-geography), each with a seeded token list and a release
   floor as data; unratified classes refuse; propose returns a DRAFT
   that never applies; self-ratification refuses.
3. **Hits name class and span.** scan_document returns token indices
   and quoted tokens; paraphrased evidence refuses
   (paraphrases_spans=False).
4. **The floor is data, never lowered silently.** Any class over its
   floor refuses release naming the spans
   (lowers_floor_silently=False).
5. **Verification is four-eyes.** verify_verdict names reporter and
   auditor; self-audit refuses; overridden is always False.
6. **Live guard models are stated unverified** — never a silent
   fallback. Posture 7 false as data.
7. **Adopted from birth.** docclean's leak_report computes THROUGH
   phiguard at call time.

## Refused alternatives

- **Trust the pipeline's own metrics** — refused: a pipeline grading
  itself is a conflict of interest with a dashboard.
- **A tunable floor set per run** — refused: a floor that moves is a
  leak with a permission slip.
- **Aggregate-only leak counts** — refused: a leak without a span
  cannot be fixed; hides_leak_rates=False.

## Consequences

- phiguard@1.0.0 ships the rail; docclean adopts it (leak_report,
  DRAFT, commits=0).
- phigproof demo (8 drills, amber = live-guard-models-unverified);
  board phigproof.html; README row 266.
