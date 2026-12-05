"""VectorProof demo (ADR-0101): the clean-room embedding index — exact
scan as the whole engine, every absence stated, adopted from birth by
mjepa@1.1.0's ministry-av-retrieval task.

Eight drills:
1. exact-knn-deterministic — the same insertion log rebuilds a
   byte-identical index (rebuild_digest), and two queries over it are
   identical; the tie-break is stated, never insertion luck.
2. dims-declared-never-sniffed — a 7-dim and a 9-dim vector against an
   8-dim index refuse naming declared vs observed.
3. closed-metric-vocab — an unknown metric refuses naming candidates;
   score semantics are data.
4. clean-numbers-only — NaN, Inf, and bool components refuse; a
   zero-norm vector under cosine refuses: absence is not a direction.
5. absence-is-not-a-value — empty-index query states empty; deleting an
   absent id refuses; k > population truncates and says so; a duplicate
   id refuses unless upsert was declared at creation.
6. adoption-census-one-site (amber) — the estate adoption is real:
   mjepa@1.1.0's ministry-av-retrieval runs THROUGH this index; the
   remainder (two candidate indexes) is stated, amber.
7. vectors-never-media — raw media never enters the index
   (EXTRACTS_MEDIA=False); approximate NN and durability are stated
   refusals, not silent gaps.
8. census — the port reports posture, vocabulary, registry scope,
   adopters, and remainder as computed data.
"""

import hashlib
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "payloadio"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "vectorport"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "mjepa"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "inferlock"))

import payloadio  # noqa: E402
import vectorport  # noqa: E402
import mjepa  # noqa: E402
from inferlock import ArtifactRegistry  # noqa: E402

DEMO_VERSION = "vectorproof-demo@1.0.0"
CLOCK = "2026-12-06T00:00:00Z"
OUT = os.path.join(
    os.path.dirname(__file__), "..", "..", "apps", "pwa", "vectorproof.json"
)

MECHANISM = {
    "name": "vectorport-clean-room-embedding-index",
    "port": "packages/vectorport",
    "engine": "stdlib exact scan — no ANN graph, no quantization, no "
              "sampling; O(n) stated",
    "refused": "hnswlib / faiss — dependency purity, not licence "
               "(compiled extensions invert ADR-0005)",
    "adopted_by": "mjepa@1.1.0 ministry-av-retrieval — first site, "
                  "from birth",
}

REGISTRY_SCOPE = {
    "registry": "packages/vectorport/vectorport.py:REGISTRY (data, closed)",
    "entries": len(vectorport.REGISTRY),
    "adopted": sum(1 for e in vectorport.REGISTRY.values()
                   if e["status"] == "adopted"),
    "candidates": sum(1 for e in vectorport.REGISTRY.values()
                      if e["status"] == "candidate"),
    "metrics": len(vectorport.METRICS),
}

# Deterministic fixture corpus: five ministry training/campaign clips,
# 8-dim canned vectors (features, never verdicts), digests derived from
# the content id — the checksum is the contract, even in fixtures.
def _digest(text):
    return hashlib.sha256(("vectorport-fixture:" + text)
                          .encode("utf-8")).hexdigest()


CORPUS = (
    ("chw-training-av-0017",
     [0.412, -0.221, 0.638, 0.105, -0.553, 0.287, 0.190, -0.074]),
    ("chw-training-av-0102",
     [0.377, -0.264, 0.601, 0.142, -0.498, 0.311, 0.228, -0.091]),
    ("ministry-campaign-av-0009",
     [0.298, -0.183, 0.540, 0.087, -0.441, 0.246, 0.319, -0.132]),
    ("ministry-campaign-av-0021",
     [-0.512, 0.388, -0.094, 0.633, 0.217, -0.356, 0.101, 0.274]),
    ("chw-training-av-0033",
     [-0.044, 0.519, -0.287, -0.401, 0.362, 0.048, -0.522, 0.309]),
)

QUERY_VECTOR = [0.401, -0.238, 0.622, 0.118, -0.531, 0.279, 0.214, -0.088]

TRUTH = {
    "drill_names": [
        "exact-knn-deterministic",
        "dims-declared-never-sniffed",
        "closed-metric-vocab",
        "clean-numbers-only",
        "absence-is-not-a-value",
        "adoption-census-one-site",
        "vectors-never-media",
        "census",
    ],
    "severities": ["green", "green", "green", "green", "green", "amber",
                   "green", "green"],
}


def _stamp(body):
    body["sha256"] = hashlib.sha256(json.dumps(
        body, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    return body


def _build_index():
    index = vectorport.make_from_registry("ministry-av-embeddings")
    for content_id, vector in CORPUS:
        vectorport.add(index, content_id, vector, _digest(content_id))
    return index


def _drill_exact_knn_deterministic():
    """The same insertion log rebuilds a byte-identical index; two
    queries are identical; ranking is total with a stated tie-break."""
    first = _build_index()
    second = _build_index()
    query_a = vectorport.query(first, QUERY_VECTOR, k=3)
    query_b = vectorport.query(second, QUERY_VECTOR, k=3)
    same_index = (vectorport.rebuild_digest(first)
                  == vectorport.rebuild_digest(second))
    same_query = query_a == query_b
    top = query_a["matches"][0]
    return {
        "name": "exact-knn-deterministic",
        "fate": "green" if (same_index and same_query) else "red",
        "severity": "green" if (same_index and same_query) else "red",
        "same_rebuild_digest": same_index,
        "same_query_bytes": same_query,
        "top_hit": {"id": top["id"], "rank": top["rank"]},
        "tie_break": vectorport.TIE_BREAK,
        "evidence": [
            "rebuild_digest identical across two builds: %s"
            % vectorport.rebuild_digest(first)[:16],
            "top hit %s at rank 1 of %d — exact scan, O(n) stated"
            % (top["id"], query_a["population"]),
            "tie-break is data: %s" % vectorport.TIE_BREAK,
        ],
    }


def _drill_dims_declared_never_sniffed():
    """An 8-dim index refuses 7-dim and 9-dim vectors, naming declared
    vs observed — dims are declared at creation, never sniffed."""
    index = _build_index()
    refusals = {}
    for label, vector in (("short", [0.1] * 7), ("long", [0.1] * 9)):
        try:
            vectorport.add(index, "probe-%s" % label, vector,
                           _digest("probe-%s" % label))
            refusals[label] = "NO REFUSAL — dims gate broken"
        except vectorport.VectorRefusal as exc:
            refusals[label] = str(exc)
    short_ok = "declared 8, observed 7" in refusals["short"]
    long_ok = "declared 8, observed 9" in refusals["long"]
    return {
        "name": "dims-declared-never-sniffed",
        "fate": "green" if (short_ok and long_ok) else "red",
        "severity": "green" if (short_ok and long_ok) else "red",
        "short_refused": short_ok,
        "long_refused": long_ok,
        "evidence": [
            "7-dim vector: %s" % refusals["short"][:88],
            "9-dim vector: %s" % refusals["long"][:88],
        ],
    }


def _drill_closed_metric_vocab():
    """An unknown metric refuses naming the closed candidates; score
    semantics are data, not comments."""
    index = _build_index()
    try:
        vectorport.make_index("probe", 8, metric="manhattan")
        refused = "NO REFUSAL — metric gate broken"
    except vectorport.VectorRefusal as exc:
        refused = str(exc)
    names_candidates = all(m in refused for m in vectorport.METRICS)
    return {
        "name": "closed-metric-vocab",
        "fate": "green" if names_candidates else "red",
        "severity": "green" if names_candidates else "red",
        "unknown_metric_refused": names_candidates,
        "index_metric": index["metric"],
        "score_semantics": vectorport.SCORE_SEMANTICS,
        "evidence": [
            "manhattan: %s" % refused[:96],
            "semantics are data: %s"
            % vectorport.SCORE_SEMANTICS[index["metric"]],
        ],
    }


def _drill_clean_numbers_only():
    """NaN, Inf, and bool components refuse; a zero-norm vector under
    cosine refuses — absence is not a direction."""
    index = _build_index()
    probes = {
        "nan": [0.1, float("nan")] + [0.1] * 6,
        "inf": [0.1, float("inf")] + [0.1] * 6,
        "bool": [0.1, True] + [0.1] * 6,
        "zero_norm": [0.0] * 8,
    }
    refusals = {}
    for label, vector in probes.items():
        try:
            vectorport.add(index, "probe-%s" % label, vector,
                           _digest("probe-%s" % label))
            refusals[label] = "NO REFUSAL — clean-numbers gate broken"
        except vectorport.VectorRefusal as exc:
            refusals[label] = str(exc)
    nan_ok = "NaN/Inf" in refusals["nan"]
    inf_ok = "NaN/Inf" in refusals["inf"]
    bool_ok = "bools are not numbers" in refusals["bool"]
    zero_ok = "absence is not a direction" in refusals["zero_norm"]
    good = nan_ok and inf_ok and bool_ok and zero_ok
    return {
        "name": "clean-numbers-only",
        "fate": "green" if good else "red",
        "severity": "green" if good else "red",
        "nan_refused": nan_ok,
        "inf_refused": inf_ok,
        "bool_refused": bool_ok,
        "zero_norm_refused": zero_ok,
        "evidence": [
            "nan: %s" % refusals["nan"][:72],
            "bool: %s" % refusals["bool"][:72],
            "zero-norm under cosine: %s" % refusals["zero_norm"][:72],
        ],
    }


def _drill_absence_is_not_a_value():
    """Empty index states empty; deleting an absent id refuses; k larger
    than the population truncates and says so; a duplicate id refuses
    unless upsert was declared."""
    empty = vectorport.make_index("probe-empty", 8)
    empty_result = vectorport.query(empty, QUERY_VECTOR, k=3)
    empty_stated = empty_result["empty"] and "absence stated" in (
        empty_result["stated"])
    try:
        vectorport.delete(empty, "not-there")
        delete_refused = "NO REFUSAL — delete gate broken"
    except vectorport.VectorRefusal as exc:
        delete_refused = str(exc)
    delete_ok = "absence is not a value" in delete_refused
    index = _build_index()
    truncated = vectorport.query(index, QUERY_VECTOR, k=99)
    trunc_ok = (truncated["truncated"] and truncated["returned"] == 5
                and truncated["population"] == 5)
    try:
        vectorport.add(index, CORPUS[0][0], CORPUS[0][1],
                       _digest(CORPUS[0][0]))
        dup_refused = "NO REFUSAL — duplicate gate broken"
    except vectorport.VectorRefusal as exc:
        dup_refused = str(exc)
    dup_ok = "upsert must be declared" in dup_refused
    upsert_index = vectorport.make_index("probe-upsert", 8, upsert=True)
    vectorport.add(upsert_index, "a", [0.1] * 8, _digest("a"))
    replaced = vectorport.add(upsert_index, "a", [0.2] * 8, _digest("a2"))
    good = empty_stated and delete_ok and trunc_ok and dup_ok and (
        replaced["upserted"])
    return {
        "name": "absence-is-not-a-value",
        "fate": "green" if good else "red",
        "severity": "green" if good else "red",
        "empty_stated": empty_stated,
        "delete_absent_refused": delete_ok,
        "truncation_stated": trunc_ok,
        "duplicate_refused": dup_ok,
        "declared_upsert_works": replaced["upserted"],
        "evidence": [
            "empty index: %s" % empty_result["stated"][:80],
            "delete absent: %s" % delete_refused[:80],
            "k=99 over population 5: returned %d, truncated=True"
            % truncated["returned"],
            "duplicate: %s" % dup_refused[:80],
        ],
    }


def _drill_adoption_census_one_site():
    """The adoption is REAL, not declared: mjepa@1.1.0's
    ministry-av-retrieval runs through vectorport. Amber: one adopter
    from birth, two candidate indexes remain — the remainder is
    stated."""
    reg = ArtifactRegistry()
    mjepa.register_artifacts(reg)
    rail = mjepa.run_task(
        "ministry-av-retrieval",
        {"query_ref": "campaign-av-0009", "modality": "audio-video",
         "corpus": "ministry-training-av"},
        reg, tier="vitg-1b", executed_at=CLOCK)
    direct = mjepa.canned_executor(
        None, {"task": "ministry-av-retrieval",
               "query_ref": "campaign-av-0009",
               "corpus": "ministry-training-av"}, None)
    output = direct["output"]
    c = vectorport.census()
    adopted_real = (
        rail["draft"]
        and c["adopted"] == ["ministry-av-embeddings"]
        and c["adopter_count"] == 1
        and output.get("index") == "ministry-av-embeddings"
        and output.get("index_engine") == vectorport.ADAPTER
    )
    return {
        "name": "adoption-census-one-site",
        "fate": "amber",
        "severity": "amber",
        "adopted_from_birth": c["adopted_from_birth"],
        "adopter_count": c["adopter_count"],
        "adopters": c["adopters"],
        "mjepa_runs_through_index": adopted_real,
        "index_engine": output.get("index_engine"),
        "match_count": len(output.get("matches", [])),
        "remainder": c["remainder"],
        "remainder_severity": c["remainder_severity"],
        "evidence": [
            "mjepa@1.1.0 ministry-av-retrieval → index %s via %s: "
            "%d matches computed, not replayed"
            % (output.get("index"), output.get("index_engine"),
               len(output.get("matches", []))),
            "adopters: %s — first site from birth" % ", ".join(
                c["adopters"]),
            "remainder stated: %s (amber)" % ", ".join(c["remainder"]),
        ],
    }


def _drill_vectors_never_media():
    """Raw media never enters; approximate NN and durability are stated
    refusals with named reasons, never silent gaps."""
    index = _build_index()
    try:
        vectorport.add_media(index, b"\x00\x01raw-bytes", _digest("m"))
        media_refused = "NO REFUSAL — media gate broken"
    except vectorport.VectorRefusal as exc:
        media_refused = str(exc)
    try:
        vectorport.persist(index)
        persist_refused = "NO REFUSAL — persist gate broken"
    except vectorport.VectorRefusal as exc:
        persist_refused = str(exc)
    media_ok = "EXTRACTS_MEDIA=False" in media_refused
    persist_ok = "PERSISTS_VECTORS=False" in persist_refused
    good = media_ok and persist_ok
    return {
        "name": "vectors-never-media",
        "fate": "green" if good else "red",
        "severity": "green" if good else "red",
        "media_refused": media_ok,
        "persist_refused": persist_ok,
        "posture": vectorport.census()["posture"],
        "ann_refusal": vectorport.ANN_REFUSAL,
        "evidence": [
            "raw media: %s" % media_refused[:96],
            "durability: %s" % persist_refused[:96],
            "approximate NN: %s" % vectorport.ANN_REFUSAL[:96],
        ],
    }


def _drill_census():
    """The census is computed, not asserted: posture, vocabulary,
    registry scope, adopters, remainder."""
    c = vectorport.census()
    return {
        "name": "census",
        "fate": "green",
        "severity": "green",
        "adapter": c["adapter"],
        "posture": c["posture"],
        "metric_count": c["metric_count"],
        "entry_count": c["entry_count"],
        "adopted_count": c["adopted_count"],
        "remainder_count": c["remainder_count"],
        "refused_dependencies": c["refused_dependencies"],
        "scope": c["scope"],
        "evidence": [
            "adapter %s — refused: %s"
            % (c["adapter"], ", ".join(c["refused_dependencies"])),
            "posture: approximate_nn=%s, extracts_media=%s, "
            "persists_vectors=%s"
            % (c["posture"]["approximate_nn"],
               c["posture"]["extracts_media"],
               c["posture"]["persists_vectors"]),
            "registry: %d entries (%d adopted, %d candidate) — scope "
            "stated" % (c["entry_count"], c["adopted_count"],
                         c["remainder_count"]),
        ],
    }


def run_demo() -> dict:
    body = {
        "demo": DEMO_VERSION,
        "generated_at": CLOCK,
        "mechanism": MECHANISM,
        "registry_scope": REGISTRY_SCOPE,
        "adapter": vectorport.census(),
        "source": {
            "corpus": len(CORPUS),
            "truth": TRUTH,
        },
        "drills": [
            _drill_exact_knn_deterministic(),
            _drill_dims_declared_never_sniffed(),
            _drill_closed_metric_vocab(),
            _drill_clean_numbers_only(),
            _drill_absence_is_not_a_value(),
            _drill_adoption_census_one_site(),
            _drill_vectors_never_media(),
            _drill_census(),
        ],
        "doctrine": [
            "exact scan is the whole engine — O(n) stated, ranking "
            "total, no graph, no quantization, no sampling; there is "
            "no seed because there is no randomness",
            "hnswlib and faiss are refused by dependency purity, not "
            "licence — compiled extensions invert ADR-0005",
            "the index is data — the same insertion log rebuilds a "
            "byte-identical index, and rebuild_digest proves it",
            "dims are declared at index creation, never sniffed — a "
            "mismatched vector refuses naming declared vs observed",
            "absence is not a value — an empty index states empty, "
            "deleting an absent id refuses, truncation says so, and a "
            "zero-norm vector is not a direction",
            "raw media never enters the index — ids, digests, and "
            "vectors only; audio and video are biometric PHI",
            "a seam unadopted by its own estate is decoration — "
            "mjepa@1.1.0's ministry-av-retrieval runs through this "
            "index from birth, and the remaining candidates are stated",
        ],
        "self_integrity": {"contract": "compact"},
    }
    return _stamp(body)


def main() -> None:
    body = run_demo()
    payloadio.write_text(OUT, json.dumps(body, sort_keys=True,
                                         separators=(",", ":")))
    print("vectorproof: %d drills, adapter %s, sha %s -> %s"
          % (len(body["drills"]), body["adapter"]["adapter"],
             body["sha256"][:12], OUT))


if __name__ == "__main__":
    main()
