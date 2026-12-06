# ADR-0111: ReviewGate — the human-in-the-loop provenance rail (wave 47, row 252)

## Status
Accepted (wave 47, 2026-12-06). Operationalizes requirement R4.6.

## Context
R4.6: trust the model like a smart intern who ALWAYS SHOWS THEIR WORK. An output a
clinician cannot review is not trusted — it is refused. DisclosureGate (ADR-0110) made
the unverifiable say so; ReviewGate makes the unreviewable refuse outright.

## Decisions
1. reviewgate@1.0.0 ships stdlib-exact, adopted from birth by medgemma@2.0.0 — a seam
   unadopted by its own estate is decoration.
2. REVIEWABLE_KINDS is a closed vocabulary of exactly 3: citation-span, computation,
   retrieval-binding. Unknown kinds refuse, naming the candidates.
3. KIND_REQUIRED_FIELDS is data, not convention: citation-span requires
   claim_id/source_id/excerpt_sha256; computation requires code/inputs; retrieval-binding
   requires record_id/record_sha256. A missing field refuses, naming it.
4. source_id "memory" refuses as ungrounded — an answer from memory is not reviewable (R4.6).
5. assert_computation_provenance refuses a score without code, and a score without inputs.
6. record_review enforces four-eyes: author never reviews own output; unnamed outputs or
   hands refuse.
7. medgemma@2.0.0 computes review_report() THROUGH reviewgate; its census gains a review
   block (inserted before disclosure); medproof-demo@2.0.0 pins the adoption.

## Refused alternatives
- Open vocabulary of kinds: refused — an open set cannot refuse the unknown by name.
- Provenance as free-text "notes": refused — unverifiable structure is no provenance.
- Self-review allowed: refused — four-eyes is the doctrine; author never reviews own.
- Live source fetch during review: refused — posture flag live_source_fetched stays False;
  review binds digests, never network truth.

## Consequences
- Suite pins 4,239 (+40: 26 unit + 14 demo) with 6 expected freshness reds pre-commit.
- reviewproof-demo@1.0.0: 8 drills [g×5, amber(live-review-unverified), g×2]; board sha
  e979bf630a98; node suite 148/148.
- Cascade: proofindex 57 (compact×49/spaced×8); refreshproof 50 recipes (45 file-kind);
  meta-gate exporters 50; adrchain 111; ledgergate 252 rows (249 parent comment);
  payloadio 58 scans / 51 writers; sw vhc-shell-v46; README row 252.
- Adopter pins bumped same wave: termgate, devicegate, disclosuregate medgemma 1.9.0→2.0.0.
