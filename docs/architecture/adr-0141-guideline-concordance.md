# ADR-0141: Guideline concordance as verbatim-cited DRAFT recommendations — paraphrase is not evidence

## Status

Accepted — wave 72 (PJI T20/T21 closure).

## Context

The Patient Journey Intelligence spec asks for guideline
concordance (T20/T21): CDS recommendations must trace to a
ratified guideline section, and a record's care must be scored
against the guideline. The failure modes are the usual ones: a
recommender paraphrases the guideline (provenance lost), infers
concordance from vibes, or silently absorbs deviance. A
recommendation you cannot quote is an opinion.

## Decision

`guidegate@1.0.0` — the guideline-concordance rail:

- **Guidelines are closed four-eyes data** (who-anc-2026,
  who-tb-2026), each section carrying its verbatim text. Unknown
  and unratified guidelines refuse, naming candidates.
- **A recommendation is DRAFT and cites verbatim.** The quote
  must equal the section text; paraphrase refuses naming the
  section ("paraphrase is not evidence"). A DRAFT commits
  nothing.
- **Concordance is computed, never inferred.** The record's
  performed sections are a declared list; deviance is NAMED by
  section, absence of action is a value (unknown), and a
  performed section outside the ratified guideline refuses
  NAMED.
- **Verification is four eyes.** Self-audit refuses; distinct
  reporter/auditor verify with `overridden: False`.
- **Posture, stated:** `infers_concordance`,
  `paraphrased_citations`, `silent_deviance`, `auto_applies`,
  `non_deterministic_score`, `unratified_guidelines`,
  `overridden_counts` — all False.
- **Adopted from birth** by cdshooks'
  guideline-concordance-report.

## Consequences

CDS cards become traceable: every concordance verdict is a
computed set difference against ratified sections. Live
guideline-text fidelity against the published WHO documents is
stated unverified (amber drill).
