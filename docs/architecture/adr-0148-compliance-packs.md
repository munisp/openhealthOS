# ADR-0148: Compliance packs as computed coverage — a pack with a hole is not a pack

## Status

Accepted — wave 73 (premiere-platform gap closure, Tier 1).

## Context

"Premiere platform" claims die at the regulator's desk: NDPC
data-protection reviews, MDCN clinical governance, and NHIA
HMO accreditation each demand evidence, not adjectives. The
failure modes are the usual ones: coverage is asserted in a
slide deck, an uncovered requirement is quietly waived, or
the same evidence is recycled under a new requirement name.
A pack with a hole is not a pack.

## Decision

`regpack@1.0.0` — the compliance evidence-pack rail:

- **Frameworks are closed four-eyes data** (ndpc-2023,
  mdcn-governance, nhia-accreditation), each with ratified
  requirements. Unknown frameworks refuse, naming candidates.
- **Coverage is computed.** Every requirement must map to a
  non-empty evidence locator (a proofindex payload path); a
  hole REFUSES NAMED, never waived. Evidence for an
  undeclared requirement refuses NAMED — prose is never
  absorbed.
- **The pack is DRAFT and certifies nothing.** It assembles
  evidence; acceptance belongs to the regulator, stated
  unverified (amber drill).
- **The pack digest is the contract** — byte-identical across
  map order; verification is four eyes with
  `overridden: False`.
- **Posture, stated:** `waives_uncovered`,
  `certifies_anything`, `invents_evidence`, `auto_approves`,
  `non_deterministic_pack`, `unratified_frameworks`,
  `overridden_counts` — all False.
- **Adopted from birth** by proofindex's
  compliance-pack-report.

## Consequences

The NDPC fixture pack maps all four requirements to live
proof payloads (consentproof, limitproof, archeproof) with a
byte-stable digest. MDCN/NHIA packs assemble the same way;
regulator acceptance is external, stated never claimed.
