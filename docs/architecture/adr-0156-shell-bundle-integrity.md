# ADR-0156: native-shell bundle integrity (HuskProof)

## Status
Accepted — wave 74.

## Context
The UI/UX estate grew to 200+ pages without governance rails for
accessibility, design tokens, channel parity, shell bundles,
navigation, and worst-case states.

## Decision
android/ios shells as closed four-eyes data; bundle digests byte-compared against the PWA digest; drift NAMED by shell, never re-bundled silently; digests are 64 hex never prose; live store binary fidelity stated unverified; adopted from birth by appmarket shell-integrity-report.

## Posture (all False)
- `unverified_bundles`: False
- `silent_rebundle`: False
- `declared_digests`: False
- `unratified_shells`: False
- `non_deterministic_verify`: False
- `prose_absorbed`: False
- `overridden_counts`: False

## Consequences
A world-class claim is now evidence: every surface carries computed
coverage, and every gap is NAMED rather than averaged.
