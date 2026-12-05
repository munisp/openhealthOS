# ADR-0101: VectorPort — a clean-room embedding index, exact scan as the whole engine

- Status: accepted
- Date: 2026-12-06
- Wave: 37 (README row 242)

## Context

Wave 36 (MJEPAPort, ADR-0100) pinned a `ministry-av-retrieval` task in
the MJEPA registry whose canned matches were replayed from an inline
list — a registry entry with no engine underneath. The estate doctrine
is explicit: **a seam unadopted by its own estate is decoration.** The
estate needed an embedding index that honors the same rails as every
other port: stdlib-only (ADR-0005), deterministic, every absence
stated, privacy as data.

The obvious open-source answers are hnswlib (Apache-2.0) and faiss
(MIT): approximate nearest neighbour libraries with compiled C++
extensions. Both licences permit vendoring. The refusal is **dependency
purity, not licence** — compiled extensions invert the ADR-0005
stdlib-only posture, the same reasoning that refused
datasketches-postgresql in ADR-0090.

## Decision

1. **Exact scan is the whole engine.** vectorport@1.0.0 is stdlib-only:
   O(n) scan stated, ranking total, no graph, no quantization, no
   sampling. There is no seed because there is no randomness.
   APPROXIMATE_NN=False is pinned as data with a named refusal.
2. **The index is data, not a process.** The same insertion log
   rebuilds a byte-identical index; `rebuild_digest` proves it.
   Durability is a stated refusal (PERSISTS_VECTORS=False): the
   insertion log is the truth, the index is derived.
3. **Declared, never sniffed.** Dims are declared at index creation; a
   mismatched vector refuses naming declared vs observed. The metric
   comes from a closed vocabulary (cosine, l2, dot) with score
   semantics pinned as data; an unknown metric refuses naming the
   candidates.
4. **Absence is not a value.** An empty index answers zero matches with
   `empty=True` stated; deleting an absent id refuses; k larger than
   the population returns the population with `truncated=True` stated;
   a duplicate id refuses unless upsert was declared at creation;
   NaN/Inf and bool components refuse; a zero-norm vector under cosine
   refuses — absence is not a direction.
5. **The checksum is the contract.** Stored digests are validated as
   canonical lowercase sha256 hex at the door; a malformed digest
   refuses.
6. **Privacy as data.** Raw media never enters the index
   (EXTRACTS_MEDIA=False) — ids, digests, and vectors only. Audio and
   video embeddings derive from biometric PHI; k-floor rules apply
   (ADR-0083) and raw media stays at the facility tier (ADR-0100).
7. **Adopted from birth.** mjepa@1.1.0's `ministry-av-retrieval` is the
   first adopter: the canned executor derives the query embedding
   deterministically (sha256-seeded fixture derivation, not a trained
   encoder), ranks a pinned canned corpus through vectorport exact
   scan, and returns computed matches instead of a replayed list. The
   census pins ADOPTERS=("packages/mjepa",) and states the remainder
   (two candidate indexes — howudey-voice-embeddings,
   kgraph-concept-embeddings) amber.
8. **Deterministic ties.** Ranking ties break by score desc then id
   asc — stated as data (TIE_BREAK), never insertion luck.

## Consequences

- packages/vectorport/ ships vectorport.py, demo_vectorport.py
  (vectorproof-demo@1.0.0, 8 drills, sev [g×5, amber, g×2]),
  test_vectorport.py (27 tests), test_demo_vectorport.py (19 tests).
- apps/pwa/vectorproof.json + vectorproof.html board; registered in the
  proof index (47 payloads: compact ×39, spaced-utf8 ×8), the refresh
  rail (40 recipes: 35 file-kind), and the meta gate (40 exporters).
- packages/mjepa/ bumps to mjepa@1.1.0 / mjepaproof-demo@1.1.0: the
  retrieval canned output becomes metadata plus a `retrieval_via`
  pointer; matches are computed through the index at execution time.
  The canned artifact moves to version 1.1.0 with its digest recomputed
  from the data.
- csvpath is untouched — the port emits ranked matches, not rows; the
  adoption census stays at ten sites and states its scope.
- vhc-shell-v36 caches the new board and payload.
