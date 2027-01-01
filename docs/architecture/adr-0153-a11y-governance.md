# ADR-0153: accessibility governance (A11yProof)

## Status
Accepted — wave 74.

## Context
The UI/UX estate grew to 200+ pages without governance rails for
accessibility, design tokens, channel parity, shell bundles,
navigation, and worst-case states.

## Decision
WCAG criteria as closed four-eyes data; surface coverage computed; contrast a computed ratio against a pinned 4.5 AA floor; a failing pair refuses NAMED with ratio and floor; live assistive-technology behavior stated unverified; adopted from birth by shipgate a11y-report.

## Posture (all False)
- `asserts_accessibility`: False
- `unratified_criteria`: False
- `waived_criteria`: False
- `declared_contrast`: False
- `non_deterministic_audit`: False
- `silent_gaps`: False
- `overridden_counts`: False

## Consequences
A world-class claim is now evidence: every surface carries computed
coverage, and every gap is NAMED rather than averaged.
