# ADR-0127: pseudgate stable-pseudonym table de-identification rail

Status: accepted (wave 63)
Date: 2026-12-31

## Context

PJI 2.6.0 cleans database tables before load with consistent fake
IDs and date shifts across re-runs. A pseudonym that reshuffles
between runs is a join key with amnesia: longitudinal records
shatter and re-identification joins multiply.

## Decisions

1. **Table policies are four-eyes closed data** (clarity-patient,
   clarity-visit, omop-measurement): id columns, date columns, and
   the over-90 rule as data; unratified policies refuse.
2. **The salt is four-eyes pinned.** SALTS is a closed registry; a
   runtime-invented salt is a breach, not a convenience.
3. **Stability IS the contract.** fake = sha256(salt|real_id);
   the same real ID under the same salt yields the same fake ID on
   every run (reshuffles_per_run=False); the real ID never appears
   in output (reuses_real_ids=False).
4. **Shifts preserve intervals exactly.** The per-patient shift is
   derived deterministically; every date moves by the same shift;
   rewrites of intervals refuse.
5. **Over-90 emptying is a STATED rule** — birth_year empties to
   null, stated in output, never silent (drops_over_90_silently=
   False).
6. **Unmapped columns are NAMED** in the plan's unmapped_columns —
   a column is never silently passed through
   (hides_unmapped_columns=False).
7. **Verification is four-eyes**; self-audit refuses; overridden is
   always False. Live source databases stated unverified.
8. **Adopted from birth.** lakehouse's pseudonym_report computes
   THROUGH pseudgate at call time.

## Refused alternatives

- **Per-run random pseudonyms** — refused: longitudinal care dies
  when the join key has amnesia.
- **Silent column passthrough** — refused: an unnamed passthrough
  is an unaudited leak path.
- **Over-90 imputation** — refused: inventing data is worse than
  stating absence.

## Consequences

- pseudgate@1.0.0 ships the rail; lakehouse adopts it
  (pseudonym_report, DRAFT, commits=0).
- pseudproof demo (8 drills, amber = live-source-db-unverified);
  board pseudproof.html; README row 268.
