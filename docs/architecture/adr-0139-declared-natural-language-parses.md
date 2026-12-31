# ADR-0139: Natural-language cohort queries parse to declared typed ASTs through a ratified glossary — free text never becomes a predicate

## Status

Accepted — wave 70 (PJI T16/T17 closure).

## Context

The Patient Journey Intelligence spec asks for natural-language
cohort query (T16/T17): a researcher types a sentence and gets a
reproducible cohort. The obvious implementations all violate the
doctrine: an LLM maps text to predicates opaquely (infers
predicates), fuzzy matchers guess at near-miss phrases, and
unparsed fragments are silently dropped. A cohort you cannot
trace from sentence to typed clause is an anecdote.

## Decision

`nlqgate@1.0.0` — the natural-language cohort query rail:

- **The glossary is closed four-eyes data.** Each entry maps one
  normalised phrase to a typed clause contribution (inclusion,
  exclusion, anchor). A phrase ratified by one person refuses —
  four eyes, not two. An unknown phrase refuses, naming the
  candidates.
- **The parser never infers.** Longest-match-first over sorted
  glossary keys, left-to-right, pure function of (text,
  registry). Case and whitespace change nothing — the AST digest
  is byte-identical across runs. Anything left over is an
  uncovered span and refuses NAMED; nothing is silently dropped
  or fuzzy-matched.
- **A parse is DRAFT data with zero commits.** Compilation
  happens THROUGH cohortgate: the k-floor, replay and
  concept-set-version rules ride the composition. Free text
  never becomes a predicate directly.
- **Posture, stated:** `infers_predicates`,
  `fuzzy_guessing`, `free_text_predicates`,
  `silent_dropped_phrases`, `non_deterministic_parse`,
  `unratified_glossary`, `overridden_counts` — all False.
- **Adopted from birth** by trialmatch's nlq-cohort-report,
  which parses and replays its fixture query through nlqgate and
  cohortgate.

## Consequences

Natural-language cohort query is on the rail: every sentence
either parses to a traceable typed AST or refuses with the span
named. Live NLU-model parity is stated unverified (amber drill),
never claimed. The residual T17 conversational-refinement loop
remains P2 and is stated, not built.
