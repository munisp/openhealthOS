# ADR-0108: TermGate — the terms-compliance and deployment-posture rail

- Status: accepted
- Date: 2026-12-06
- Wave: 44 (README row 249)

## Context

Waves 38–43 answered MedGemma 2's capability and benchmark headlines.
The remaining surface is the fine print, supplied this wave as a
requirements specification traced to the release video and the HAI-DEF
terms: the licence lets the licensor restrict use "remotely or
otherwise" and terminate if a build could position the licensor as a
medical-device maker (R2.5, R4.5); the vendor's safety testing was
mostly English (R4.4); the small model REGRESSED on chest-xray,
histopathology, and dermatology, and the vendor itself recommends
retaining the older version for some image work (R4.2); and every
published benchmark number is vendor-computed with no external-model
comparison (R4.1). A deployment that cannot refuse is a deployment
that cannot comply.

## Decision

1. **Terms are data, acceptance is four-eyes.** The HAI-DEF posture
   (remote_restrictable=True, termination trigger, deletion-on-
   termination) is pinned as data. Acceptance is recorded in an
   injected ledger — who, witnessed by whom, when, which version;
   self-witnessed, wrong-version, duplicate, and empty-field
   acceptances refuse. Unrecorded terms refuse serving.
2. **The kill-switch is a refusal path, not a log line.** A
   deactivated deployment refuses to serve NAMING its reason and the
   hand; the deletion procedure enumerates copies and ends with
   verify-zero-remain.
3. **Offline posture is a gate.** PHI leaving the device refuses; a
   network call in the offline configuration refuses; an undeclared
   offline posture refuses. Live listening refuses — recordings only.
4. **Language scope is a subset gate.** Shipped languages must be a
   subset of safety-tested languages; an untested language refuses
   NAMING itself. Empty scope refuses — absence is not a language.
5. **The image regression gate bites.** A regressed modality on the
   small tier refuses without four-eyes non-inferiority evidence; the
   retained older tier (`medgemma-1.x-image`) is the stated route,
   declared per-deployment.
6. **Vendor claims are data with a status, never facts.** Four claims
   are pinned with status `vendor-claim-unverified`; citing one as
   fact refuses. The independent-evaluation gate (non-Google
   benchmark + non-Google baseline) stands before any clinical pilot.
7. **Adopted from the demo wave.** medgemma@1.7.0's
   `deployment_report()` computes the estate's LLM deployment posture
   THROUGH termgate at call time; the adoption scope is stated —
   medgemma is the estate's only LLM deployment posture computed
   through this gate.

## Alternatives refused

- **An AST-whitelist sandbox for model-written clinical code** (the
  pattern in the reference demo): refused — the estate's stronger
  answer already shipped (ADR-0103): generated code never executes;
  the ratified derive registry computes.
- **A terms SDK or licence-management library**: refused for
  dependency purity (ADR-0005) — the gate is checked data, stdlib-only.
- **Warnings instead of refusals**: refused — a compliance rail that
  logs and proceeds is decoration.
- **Treating vendor-published numbers as estate facts**: refused — a
  claim you can't recompute is a benchmark rumour (ADR-0107); claims
  carry a status and the independent gate is stated.

## Consequences

- New package `packages/termgate` (gate + census + demo + tests),
  medgemma@1.7.0 (deployment-report + census block), the termproof
  board, and the full cascade: proofindex 54 payloads (compact ×46,
  spaced-utf8 ×8), refresh 47 recipes (42 file-kind), meta 47
  exporters, adrchain 108, ledgergate 249 (246 parent), payloadio
  55 scans / 48 writers, sw vhc-shell-v43.
- Suite 4,067 → 4,112 passed (+45), 6 expected freshness reds
  pre-commit, green post-commit — 24th confirmation of the doctrine.
