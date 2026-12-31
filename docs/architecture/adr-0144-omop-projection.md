# ADR-0144: OMOP CDM projection with pinned vocabulary — an unmapped code is named, never absorbed

## Status

Accepted — wave 72 (PJI T08 closure).

## Context

The Patient Journey Intelligence spec asks for OMOP CDM
projection (T08): source codes project into CDM tables through
declared concept mappings. The failure modes are the usual
ones: unmapped codes are dropped or guessed, the vocabulary
version floats ("latest"), or row order leaks into the
digest. A projection you cannot replay is not
interoperability, it is hope.

## Decision

`omopgate@1.0.0` — the OMOP projection rail:

- **Domains are closed four-eyes data** (condition, drug,
  measurement, observation, procedure, visit → CDM tables).
  Unknown and unratified domains refuse, naming candidates.
- **The vocabulary version is pinned** (`20261231`, positive
  int). Prose like "latest" refuses — a changed vocabulary is
  a NEW VERSION, named.
- **Unmapped source codes refuse NAMED.** A projection never
  absorbs what it cannot map; every offender is listed.
- **The projection is deterministic.** Rows sort by (table,
  person_ref, source_code); reversed input yields a
  byte-identical projection digest — the checksum is the
  contract.
- **Posture, stated:** `infers_concepts`, `absorbs_unmapped`,
  `vocabulary_drift`, `auto_projects`, `non_deterministic_rows`,
  `unratified_domains`, `overridden_counts` — all False.
- **Adopted from birth** by datasetforge's
  omop-projection-report.

## Consequences

Dataset exports become replayable: pinned vocabulary, named
refusals, canonical rows. Live fidelity against a production
Athena/OMOP vocabulary release is stated unverified (amber
drill); deeper OMOP-concept mapping stays P2, stated not
built.
