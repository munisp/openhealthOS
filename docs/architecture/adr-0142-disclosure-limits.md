# ADR-0142: Disclosure limits as ratified field-class allowances — minimum necessary is a gate

## Status

Accepted — wave 72 (PJI T24 closure).

## Context

The Patient Journey Intelligence spec asks for disclosure
limits (T24): every release must respect minimum-necessary.
The failure modes are the usual ones: an over-disclosed field
is quietly dropped instead of refused, a purpose without an
allowance is implied to be permitted, or the audit is
non-deterministic. Absence is not permission.

## Decision

`limitgate@1.0.0` — the disclosure-limit rail:

- **Allowances are closed four-eyes data**: treatment-
  continuity, registry-submission, research-extract,
  payer-audit — each with ratified field classes. Unknown and
  unratified purposes refuse, naming candidates ("absence is
  not permission").
- **Over-disclosure refuses NAMED.** A manifest of
  `{field, field_class}` is checked field by field; any field
  outside the allowance flips the verdict to REFUSED, naming
  the field, its class, and the purpose — never quietly
  dropped.
- **A fail-closed variant raises.** `require_within_allowance`
  refuses LOUDLY for release rails that must not proceed past
  a named refusal.
- **A clean manifest passes.** WITHIN-ALLOWANCE with exact
  granted/refused counts — the gate distinguishes, it does not
  blanket-refuse.
- **Posture, stated:** `implies_allowance`,
  `silent_over_disclosure`, `field_flattening`, `auto_approves`,
  `non_deterministic_audit`, `unratified_purposes`,
  `overridden_counts` — all False.
- **Adopted from birth** by xrelease's
  disclosure-limit-report.

## Consequences

Every release manifest is checked against ratified allowances
before it leaves; over-disclosure names its field. Live
release-manifest fidelity against production data is stated
unverified (amber drill).
