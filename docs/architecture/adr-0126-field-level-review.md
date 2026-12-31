# ADR-0126: fieldreview field-level HITL review rail

Status: accepted (wave 62)
Date: 2026-12-31

## Context

PJI 2.6.0 moved registry review from whole-case returns to per-field
comments with an explicit Mark reviewed and an unreviewed counter.
The estate's reviewgate proved four-eyes review of artifacts, but a
case review that cannot say WHICH field is unreviewed is a shrug.

## Decisions

1. **Field sets are four-eyes closed data** (naaccr-tumor-core,
   ips-summary-core, discharge-core); unratified sets refuse;
   unknown sets refuse naming candidates.
2. **Review is EXPLICIT.** Opening a case marks nothing; a review
   without a named reviewer is gossip (auto_marks_reviewed=False).
3. **Reviewed is a ratchet.** A repeat mark is a stated no-op; a
   failed rerun never moves a case backwards
   (resets_reviewed_status=False).
4. **Comments are hash-chained** to the case history; a rewritten
   comment refuses naming the first broken link — the checksum is
   the contract; comments are never deleted.
5. **Provenance never mixes.** Every field value carries a STATED
   source (ai-suggested or human-typed); an ai-or-human hybrid
   refuses (mixes_ai_human_provenance=False).
6. **The unreviewed count is data.** review_census returns
   reviewed/total numbers and names the unreviewed fields — never
   inferred, never hidden.
7. **Verification is four-eyes**; self-review refuses; overridden is
   always False. Live case feeds stated unverified.
8. **Adopted from birth.** reviewgate's field_review_report computes
   THROUGH fieldreview at call time.

## Refused alternatives

- **Whole-case approve/return only** — refused: a reviewer who can
  only reject everything fixes nothing.
- **Implicit review-on-open** — refused: reading is not reviewing.
- **Editable comment threads** — refused: history is appended,
  never edited.

## Consequences

- fieldreview@1.0.0 ships the rail; reviewgate adopts it
  (field_review_report, DRAFT, commits=0).
- fieldproof demo (8 drills, amber = live-case-feed-unverified);
  board fieldproof.html; README row 267.
