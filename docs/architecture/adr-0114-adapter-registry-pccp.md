# ADR-0114: AI adapter registry + PCCP gate (adaptgate)

Status: accepted (wave 50)
Date: 2026-12-10

## Context

The estate now runs three live-adapter AI packages — medgemma@2.1.0
(foundation model), mjepa@1.1.0 and medsiglip@1.0.0 (encoders) — each
pinning its own version, licence posture, refused dependencies and
draft-only registry. Nothing answered, as data, two questions an
auditor will ask first: *which AI adapters exist at which pinned
versions?* and *what changes to them are pre-authorised under what
evidence?* FDA-style AI/ML SaMD governance calls the second answer a
Pre-determined Change Control Plan (PCCP): change classes declared in
advance with their verification protocol, so a change is a known
process, never an improvisation.

## Decisions

1. **Registry as closed data, verified against the estate.** The
   registry pins each adapter's version, adapter names, licence
   posture, refused dependencies and posture flags — and
   `verify_registry()` imports each module through the estate's
   sys.path seam and compares every pin. A drifted pin names the
   drift; the gate never probes a network and never guesses.

2. **Scope is stated, never implied.** The census covers the
   live-adapter AI packages (medgemma, mjepa, medsiglip). Integration
   adapters under `packages/adapters` (dhis2, openmrs, psp, …) are
   transport clients, not AI adapters, and are OUT of scope — the
   scope string says so.

3. **PCCP as data.** Six allowed change classes (weights-refresh,
   threshold-change, label-set-add, modality-add, tier-add,
   version-bump), each carrying its verification protocol. Four are
   wave-bound: label sets, modalities, tiers and version bumps land
   only through a wave + ADR with cascade pins.

4. **Prohibited classes refuse with named refusals.** Seven
   prohibited classes — confidence emission, diagnosis output,
   findings minting, generation/training surfaces, weight vendoring,
   version unpinning — each refuse stating why. Unknown change classes
   refuse as absence (absence is not a value).

5. **A change is a draft that never auto-applies.** `propose_change`
   returns status `draft-never-applies` and demands four-eyes (two
   distinct approvers), a rationale and evidence. `apply_change()` is
   a stated refusal entry point: a change lands through a wave with an
   ADR and a green deterministic suite, never through the gate at run
   time.

6. **stdlib-exact (ADR-0005).** The gate is stdlib-only Python;
   registry verification imports adapter modules through the estate
   seam. Nothing is installed, nothing is probed.

7. **Adopted from birth (a seam unadopted by its own estate is
   decoration).** aigov@1.1.0 adopts the gate for adapter change
   control: `pccp_gate` computes through adaptgate at call time and
   `pccp_governed_adapters` returns the registry, never a shadow copy.

## Refused alternatives

- **Runtime auto-apply of PCCP changes** — refused; a draft never
  auto-applies; changes land through waves.
- **Network probing of adapter versions** — refused; pins are verified
  against the estate seam only.
- **Including transport adapters in the AI registry** — refused;
  scope is stated, and dhis2/openmrs/psp clients are not AI adapters.
- **Scoring adapters or minting a compliance percentage** — refused;
  the gate reports match/mismatch and refusal strings, never a trust
  score.
- **Open change vocabulary** — refused; the PCCP is closed data and
  unknown classes refuse as absence.
