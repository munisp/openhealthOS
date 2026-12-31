# ADR-0136: A cohort you cannot replay is an anecdote

**Status:** accepted · **Wave:** 69 · **Rail:** cohortgate@1.0.0

cohortgate compiles cohort definitions as DECLARED typed data
— inclusions, exclusions, an index event and a window — pinned
to a concept-set version. Replay on the same snapshot returns
a byte-identical membership digest; a changed concept set is a
NEW VERSION, named. Unknown birth dates are counted as their
own bucket, never inferred; a result below the k-floor of 5 is
a stated refusal, never a quiet cell.

Posture (all False): infers_birth_dates,
non_deterministic_order, silent_exclusion, version_drift,
unbounded_reads, k_floor_bypass, overridden_counts. Adopted
from birth by trialmatch cohort-replay-report.
