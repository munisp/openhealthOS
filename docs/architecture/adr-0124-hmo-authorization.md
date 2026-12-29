# ADR-0124: hmogate HMO authorization rail

Status: accepted (wave 60)
Date: 2026-12-10

## Context

HMO/B2B revenue runs on authorizations. A claim without an
authorization is a hope, not a receivable: unlinked claims get paid
and clawed back, denials hide in inboxes, and auto-approval logic
becomes the fraud surface. The rail names the desks and never
decides.

## Decisions

1. **Desks are four-eyes closed data.** AUTH_DESKS is closed (3
   desks); every entry carries two named ratifiers; unknown desks
   refuse naming candidates; unratified desks refuse; propose
   returns a DRAFT that never applies; self-ratification refuses.
2. **The rail NEVER auto-approves.** request_authorization returns a
   DRAFT plan with decision PENDING and a deterministic auth_code; a
   decision is a human act with a name (record_decision); a maybe
   refuses; an anonymous decision refuses.
3. **A denial names its reason.** record_decision DENIED without a
   reason refuses — a hidden denial is fraud against the member; a
   claim against a DENIED plan refuses naming the reason — a denial
   is never rewritten.
4. **An unlinked claim refuses naming the gap.** link_claim requires
   the claim's auth_code to match the plan; a mismatch refuses naming
   both identifiers; a claim against a PENDING plan refuses naming
   PENDING.
5. **Verification is four-eyes.** verify_authorization names reporter
   and auditor; self-audit refuses; overridden is always False.
6. **Live HMO switching is stated unverified.** Posture 7 false as
   data — auto_approves, pays_unlinked_claims, fabricates_tariffs,
   rewrites_denials, sells_member_data,
   verifies_without_four_eyes, hides_denial_rates.
7. **Adopted from birth.** packages/nhia's hmo_report computes
   THROUGH hmogate at call time.

## Refused alternatives

- **Auto-adjudication against tariff tables** — refused:
  auto_approves = False; the rail drafts, humans decide.
- **Silent claim-to-auth bridging** — refused: the gap is named,
  never bridged.
- **Denial without reasons** — refused: a hidden denial is fraud.

## Consequences

- hmogate@1.0.0 ships the rail; nhia adopts it (hmo_report, DRAFT,
  commits=0).
- hmoproof demo (8 drills, amber = live-switch-unverified) is the
  demo surface; board hmoproof.html; README row 265.
