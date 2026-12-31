# ADR-0146: Latency budgets with injected clock — a miss is named, never averaged away

## Status

Accepted — wave 72 (PJI N04 closure).

## Context

The Patient Journey Intelligence spec asks for throughput
budgets (N04): cohort replay, payload writes, and vector scans
must meet declared ceilings. The failure modes are the usual
ones: benchmarks read ambient time (non-replayable), sample
counts drift, or a miss is averaged away. A benchmark is a
deterministic function, not a stopwatch.

## Decision

`benchgate@1.0.0` — the latency-budget rail:

- **Budgets are closed four-eyes data** (cohort-replay-5
  50ms, payload-write 100ms, vector-scan-1k 250ms; 5 samples
  each). Unknown, unratified, and malformed budgets refuse,
  naming candidates.
- **fn and clock are injected callables.** Non-callable clock
  refuses — ambient time is never read; every sample is
  replayable.
- **p99 is the worst declared sample.** Exactly the declared
  sample count is taken; the tail is data, not an anecdote.
- **A miss escalates NAMED.** Operation, budget, and observed
  p99 are all in the escalation — never averaged away. A clean
  run reports `within_budget: true` with no escalation.
- **Posture, stated:** `infers_budgets`, `hides_regressions`,
  `undeclared_samples`, `auto_graduates`,
  `non_deterministic_clock`, `unratified_operations`,
  `overridden_counts` — all False.
- **Adopted from birth** by vectorport's bench-report.

## Consequences

Vector-scan latency is measured against a ratified budget with
an injected clock — replayable, with named misses. Live
hardware variance in low-resource deployments is stated
unverified (amber drill).
