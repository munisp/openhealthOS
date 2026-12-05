# ADR-0102: GroundCite — a citation-verification rail; "shows its sources" made checkable

- Status: accepted
- Date: 2026-12-06
- Wave: 38 (README row 243)

## Context

MedGemma 2 (released 2026-12-03 under HAI-DEF, built on Gemma 4)
headlines **grounding and citing clinical sources**: answers anchor in
supplied references — institutional guidelines, biomedical literature —
and cite passages so clinicians can verify. The announcement invites
the obvious question: **can you trust it?** A generated citation that
merely *looks* like a reference is worse than none — it launders
unsupported claims into apparently-grounded ones. Trust that cannot be
recomputed is decoration.

The estate's answer is a rail, not a score: make every citation a
proof obligation that any clinician (or test suite) can recompute
against the pinned source bytes. The estate already pins this doctrine
elsewhere: the checksum is the contract (ADR-0014 lineage), absence is
not a value, stated refusals never silent gaps, and a seam unadopted
by its own estate is decoration (ADR-0101).

## Decision

1. **A citation is a proof obligation, not a decoration.**
   groundcite@1.0.0 (stdlib-only, ADAPTER="stdlib-exact") defines a
   citation as {claim_id, source_id, start, end, excerpt_sha256}.
   `verify_citation` recomputes the span bytes from the pinned source
   and compares digests. Verification is string surgery plus sha256 —
   there is no seed because there is no randomness.
2. **Unsupported is a coverage statistic; fabricated is a forgery.**
   An uncited claim is NAMED in `ungrounded` and counted in an honest
   coverage fraction like "2/3" — a statistic, never an error. A
   citation whose excerpt digest does not match the span bytes REFUSES,
   naming the source and span — the checksum is the contract. A
   fabricated citation anywhere refuses the whole answer verification:
   fail-closed.
3. **References are supplied, never fetched.** The rail has no network
   seam: FETCHES_REFERENCES=False and `fetch_references()` is a stated
   refusal naming the flag. Sources are pinned data (title, publisher,
   byte-length, sha256) assembled into reference sets with a computed
   `set_digest`.
4. **The cited passage is byte-exact, never a paraphrase.**
   EVIDENCE_PARAPHRASED=False; `paraphrase_passage()` is a stated
   refusal. Verification returns the source's actual span bytes so the
   clinician reads what the source says, not what the model says it
   says.
5. **Coverage is honest; no trust score is minted.**
   GENERATES_CONFIDENCE=False; `trust_score()` is a stated refusal.
   APPROXIMATE_GROUNDING=False: verification is exact or refused —
   there is no fuzzy middle.
6. **Absence is not a value.** An empty reference set refuses (an
   answer cannot be grounded in nothing); a duplicate source_id
   refuses; a zero-length span refuses (absence is not a passage);
   out-of-bounds and bool bounds refuse; an answer with no claims
   states empty=True with verdict "stated-empty".
7. **The checksum is the contract, at the door.** Excerpt digests are
   validated as canonical lowercase sha256 hex before any lookup; a
   malformed digest refuses. A citation naming an absent source refuses
   and names the candidate ids.
8. **Adopted from birth.** medgemma@1.1.0's new
   `grounded-guideline-qa` task (min_tier mobile-4b — the MedGemma 2
   E4B on-device tier, draft-only) is the first adopter: its canned
   executor builds the pinned ministry guideline reference set, emits a
   three-claim answer (one claim deliberately uncited), and verifies
   the citations THROUGH groundcite at execution time, returning the
   computed report — coverage "2/3", ungrounded ["claim-3"] — rather
   than replaying a canned verdict. An unknown reference set refuses
   naming candidates (the mjepa corpus-refusal pattern). The live
   manifest gains MedGemma 2 entries (E4B and 26B MoE, both
   operator-supplied under HAI-DEF). mjepa is stated as not a
   candidate: it emits ranked matches, not citable claims.

## Consequences

- packages/groundcite/ ships groundcite.py, demo_groundcite.py
  (groundproof-demo@1.0.0, 8 drills, sev [g×6, amber, g] — the amber is
  live-grounding-unverified: MedGemma 2 weights are operator-supplied
  and absent in the suite), test_groundcite.py (27 tests),
  test_demo_groundcite.py (13 tests).
- apps/pwa/groundproof.json + groundproof.html board; registered in the
  proof index (48 payloads: compact ×40, spaced-utf8 ×8), the refresh
  rail (41 recipes: 36 file-kind, 5 hash-kind covering 12 payloads),
  and the meta gate (41 exporters).
- packages/medgemma/ bumps to medgemma@1.1.0 / medproof-demo@1.1.0:
  REGISTRY +grounded-guideline-qa, CANNED_GUIDELINE_SETS pins three
  ministry guideline texts, a GROUNDING block names the engine,
  pattern, and reference set; census() gains a grounding section. The
  canned artifact moves to version 1.1.0 with its digest recomputed
  from the data.
- vectorport is untouched — retrieval and grounding are distinct rails;
  its adoption census stays at one site and states its scope.
- vhc-shell-v37 caches the new board and payload.
