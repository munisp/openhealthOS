# ADR-0135: Conflicting evidence holds for a named human decision

**Status:** accepted · **Wave:** 69 · **Rail:** evidencegate@1.0.0

A registry stage is a decision, not a scrape. evidencegate
PROPOSES candidates with their supporting passages — a copied
document never earns a second vote — and holds conflicting
candidates PENDING. Decisions (accept/correct/defer/reject)
are four-eyes closed data requiring a recorded reason;
revisions are append-only (the old value is superseded, never
erased); a stale edit refuses naming the current revision so
the second reviewer compares instead of losing the first.

Posture (all False): auto_resolves_conflicts,
silent_overwrite, loses_prior_value, accepts_without_reason,
self_review, counts_copy_as_evidence, overridden_decisions.
Adopted from birth by adjudicator evidence-decision-report.
