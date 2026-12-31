# ADR-0140: Trial criteria import as declared candidates with verbatim spans — paraphrase is not evidence

## Status

Accepted — wave 71 (PJI T18/T19 closure).

## Context

The Patient Journey Intelligence spec asks for trial-criteria
import (T18/T19): a protocol document becomes ratified,
version-pinned matching criteria. The failure modes are the
usual ones: an extractor paraphrases the source (provenance
lost), skips sections silently, or bulk-approves its own
output. A criterion you cannot quote is a rumor.

## Decision

`protogate@1.0.0` — the trial-criteria import rail:

- **Section kinds are closed four-eyes data** (inclusion,
  exclusion, endpoint, schedule). Unknown and singly-ratified
  kinds refuse, naming candidates.
- **A candidate is DRAFT data with a verbatim quote.** The
  quote must appear at the declared span in the source document;
  paraphrase refuses ("paraphrase is not evidence"), an
  out-of-bounds span refuses, an unsupported op refuses naming
  the ratified ops. Absence is not a value.
- **Extraction is deterministic.** The same document yields the
  same candidate digest — a pure function, or the drift is
  named.
- **Import is a human ceremony.** Approval is per-criterion by
  a NAMED reviewer; import REFUSES while any candidate is
  unapproved, naming every index. Approved criteria become
  register-ready typed data and register THROUGH trialmatch —
  the engine never evals code, the protocol version rides every
  verdict.
- **Posture, stated:** `infers_criteria`, `paraphrased_quotes`,
  `silent_skips`, `auto_approval`, `non_deterministic_extract`,
  `unratified_kinds`, `overridden_counts` — all False.
- **Adopted from birth** by trialmatch's
  protocol-import-report.

## Consequences

Trial criteria arrive traceable: every imported rule quotes its
source span and names its approvers. Live protocol-document
(PDF) fidelity is stated unverified (amber drill). The residual
T19 mapping of imported criteria to OMOP concepts remains P2,
stated not built.
