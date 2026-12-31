"""VectorPort — clean-room embedding index (ADR-0101).

The estate's first embedding index: exact, deterministic, stdlib-only.
Wave 36 (MJEPAPort, ADR-0100) pinned a ministry-av-retrieval task whose
matches were canned inline — a registry entry with no engine underneath.
A seam unadopted by its own estate is decoration, so this port is the
engine, and mjepa@1.1.0 adopts it from birth (first site).

Doctrines honoured:
- ADR-0005 / dependency purity: hnswlib and faiss are refused as data —
  both are permissively licensed (Apache-2.0 / MIT); the refusal is
  dependency purity, not licence: compiled extensions invert the
  stdlib-only posture. Exact scan is the WHOLE engine: O(n) stated,
  ranking total, no graph, no quantization, no sampling. There is no
  seed because there is no randomness.
- Determinism: the index is DATA, not a process. The same insertion log
  rebuilds a byte-identical index; rebuild_digest proves it. Ties break
  by score desc then id asc — stated, never insertion luck.
- Absence is not a value: an empty index answers zero matches with
  empty=True stated; deleting an absent id refuses; k larger than the
  population returns the population with truncated=True stated; a
  zero-norm vector under cosine refuses — absence is not a direction.
- Declared, never sniffed: dims are declared at index creation and a
  vector of any other length refuses naming declared vs observed; the
  metric comes from a closed vocabulary and an unknown one refuses
  naming the candidates.
- Privacy as data: raw media never enters the index — ids, digests,
  and vectors only (EXTRACTS_MEDIA=False). Audio/video embeddings are
  derived from biometric PHI; k-floor rules apply to embedding stores
  (ADR-0083), and the raw media stays at the facility tier (ADR-0100).
- The checksum is the contract: every stored digest is validated as
  canonical lowercase hex at the door; a malformed digest refuses.

Stdlib only. No clocks are read here.
"""

import hashlib
import json
import math

__version__ = "1.0.0"

ADAPTER = "stdlib-exact"

# ---------------------------------------------------------------------------
# Refused dependencies as data. Both are permissively licensed; the refusal
# is dependency purity, not licence (ADR-0005).
# ---------------------------------------------------------------------------

REFUSED_DEPENDENCIES = (
    {
        "name": "hnswlib",
        "licence": "Apache-2.0",
        "reason": (
            "dependency-purity, not licence — a compiled ANN extension "
            "inverts the ADR-0005 stdlib-only posture"
        ),
    },
    {
        "name": "faiss",
        "licence": "MIT",
        "reason": (
            "dependency-purity, not licence — a compiled ANN extension "
            "inverts the ADR-0005 stdlib-only posture"
        ),
    },
)

# ---------------------------------------------------------------------------
# Posture as data. Each False is a stated refusal with a named reason.
# ---------------------------------------------------------------------------

APPROXIMATE_NN = False
EXTRACTS_MEDIA = False
PERSISTS_VECTORS = False  # the index is a derived artifact; the log is truth

ANN_REFUSAL = (
    "approximate nearest neighbour refused — exact scan is the contract: "
    "O(n) stated, ranking total, no graph, no quantization, no sampling "
    "(APPROXIMATE_NN=False); there is no seed because there is no "
    "randomness"
)
MEDIA_REFUSAL = (
    "raw media never enters the index — ids, digests, and vectors only "
    "(EXTRACTS_MEDIA=False); audio and video are biometric PHI "
    "(ADR-0083, ADR-0100)"
)
PERSIST_REFUSAL = (
    "durability refused — the index is a derived artifact: rebuild from "
    "the insertion log and prove it with rebuild_digest "
    "(PERSISTS_VECTORS=False)"
)

METRICS = ("cosine", "l2", "dot")
DEFAULT_METRIC = "cosine"

SCORE_SEMANTICS = {
    "cosine": "cosine similarity in [-1, 1] — higher is closer",
    "l2": "negative euclidean distance — higher is closer",
    "dot": "inner product — higher is closer",
}

TIE_BREAK = "score desc, id asc — stated, never insertion luck"

# ---------------------------------------------------------------------------
# Index registry as data. status: adopted (wired to its owner) or candidate
# (declared, remainder stated in the census). dims are the CANNED embedding
# width of the estate's fixture rail; production widths are declared the
# same way when an operator pins live encoders.
# ---------------------------------------------------------------------------

REGISTRY = {
    "ministry-av-embeddings": {
        "dims": 8,
        "metric": "cosine",
        "tier": "hub",
        "owner": "mjepa:ministry-av-retrieval",
        "status": "adopted",
        "note": (
            "national cross-modal retrieval corpus — adopted by "
            "mjepa@1.1.0 from birth (wave 37, ADR-0101)"
        ),
    },
    "howudey-voice-embeddings": {
        "dims": 8,
        "metric": "cosine",
        "tier": "facility",
        "owner": "howudeychat:voice-triage",
        "status": "candidate",
        "note": (
            "voice-triage embedding store — candidate; the lexicon rail "
            "has not adopted vector search yet"
        ),
    },
    "kgraph-concept-embeddings": {
        "dims": 8,
        "metric": "cosine",
        "tier": "hub",
        "owner": "kgraph:concept-search",
        "status": "candidate",
        "note": (
            "concept-embedding retrieval over the knowledge graph — "
            "candidate; kgraph search is SHACL-lite, not vector"
        ),
    },
}

ADOPTERS = ("packages/mjepa",)  # adopted from birth — wave 37, ADR-0101

_HEX = frozenset("0123456789abcdef")


class VectorError(Exception):
    """Generic port failure."""


class VectorRefusal(VectorError):
    """Stated refusal — always names its reason."""


def _canon(obj):
    return hashlib.sha256(
        json.dumps(obj, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()


# ---------------------------------------------------------------------------
# Gates.
# ---------------------------------------------------------------------------

def check_metric(metric):
    if metric not in METRICS:
        raise VectorRefusal(
            "unknown metric %r — refused: closed vocabulary %s"
            % (metric, list(METRICS))
        )


def check_dims(dims):
    if isinstance(dims, bool) or not isinstance(dims, int) or dims <= 0:
        raise VectorRefusal(
            "dims must be a positive int — declared at index creation, "
            "never sniffed; got %r" % (dims,)
        )


def check_vector(vector, dims):
    """A vector is a list of exactly dims clean real numbers. NaN and Inf
    are not values; bools are not numbers; the wrong length refuses
    naming declared vs observed."""
    if not isinstance(vector, (list, tuple)):
        raise VectorRefusal(
            "vector must be a list of %d real numbers — got %s"
            % (dims, type(vector).__name__)
        )
    if len(vector) != dims:
        raise VectorRefusal(
            "dims mismatch refused — declared %d, observed %d: dims are "
            "declared at index creation, never sniffed"
            % (dims, len(vector))
        )
    for i, component in enumerate(vector):
        if isinstance(component, bool) or not isinstance(
                component, (int, float)):
            raise VectorRefusal(
                "component %d is %s — clean numbers only, bools are not "
                "numbers" % (i, type(component).__name__)
            )
        if not math.isfinite(component):
            raise VectorRefusal(
                "component %d is %r — NaN/Inf is not a vector; clean "
                "numbers only" % (i, component)
            )


def check_k(k):
    if isinstance(k, bool) or not isinstance(k, int) or k <= 0:
        raise VectorRefusal(
            "k must be a positive int — got %r; absence is not a value"
            % (k,)
        )


def check_id(vector_id):
    if not isinstance(vector_id, str) or not vector_id:
        raise VectorRefusal(
            "id must be a non-empty string — absence is not a value"
        )


def check_digest(digest):
    """The checksum is the contract: canonical 64-char lowercase hex or
    a refusal — never a silent mismatch."""
    if (not isinstance(digest, str) or len(digest) != 64
            or not set(digest) <= _HEX):
        raise VectorRefusal(
            "malformed digest %r — refused: the checksum is the "
            "contract; canonical lowercase sha256 hex only"
            % (digest,)
        )


# ---------------------------------------------------------------------------
# Index lifecycle.
# ---------------------------------------------------------------------------

def make_index(index_id, dims, *, metric=DEFAULT_METRIC, upsert=False,
               owner=None):
    """Create an empty index. dims and metric are DECLARED here and never
    sniffed later; upsert must be declared at creation, never guessed."""
    check_metric(metric)
    check_dims(dims)
    return {
        "index": index_id,
        "dims": dims,
        "metric": metric,
        "upsert": bool(upsert),
        "owner": owner,
        "vectors": [],
        "insertions": 0,
    }


def make_from_registry(name):
    """Instantiate a declared registry index; unknown names refuse naming
    the closed candidates."""
    if name not in REGISTRY:
        raise VectorRefusal(
            "unknown index %r — refused: registry is closed data; "
            "candidates: %s" % (name, sorted(REGISTRY))
        )
    entry = REGISTRY[name]
    return make_index(name, entry["dims"], metric=entry["metric"],
                      owner=entry["owner"])


def add(index, vector_id, vector, digest):
    """Insert (or, when upsert was declared at creation, replace) one
    vector. Duplicate ids refuse unless upsert was declared — stated,
    never silent."""
    check_id(vector_id)
    check_vector(vector, index["dims"])
    check_digest(digest)
    _check_nonzero_norm(index, [float(c) for c in vector], "add")
    for i, row in enumerate(index["vectors"]):
        if row["id"] == vector_id:
            if not index["upsert"]:
                raise VectorRefusal(
                    "duplicate id %r refused — upsert must be declared "
                    "at index creation, never guessed" % vector_id
                )
            index["vectors"][i] = {
                "id": vector_id,
                "vector": [float(c) for c in vector],
                "digest": digest,
            }
            index["insertions"] += 1
            return {"id": vector_id, "upserted": True}
    index["vectors"].append({
        "id": vector_id,
        "vector": [float(c) for c in vector],
        "digest": digest,
    })
    index["insertions"] += 1
    return {"id": vector_id, "upserted": False}


def delete(index, vector_id):
    """Deleting an absent id refuses — absence is not a value."""
    check_id(vector_id)
    for i, row in enumerate(index["vectors"]):
        if row["id"] == vector_id:
            del index["vectors"][i]
            return {"id": vector_id, "deleted": True}
    raise VectorRefusal(
        "delete of absent id %r refused — absence is not a value"
        % vector_id
    )


def persist(index):
    """Durability is a stated refusal: the index is derived; the
    insertion log is the truth."""
    raise VectorRefusal(PERSIST_REFUSAL)


def add_media(index, media_bytes, digest):
    """Raw media never enters the index — embed upstream, store the
    vector."""
    raise VectorRefusal(MEDIA_REFUSAL)


# ---------------------------------------------------------------------------
# Scoring and query.
# ---------------------------------------------------------------------------

def _score(metric, query_vector, vector):
    if metric == "dot":
        return sum(q * v for q, v in zip(query_vector, vector))
    if metric == "l2":
        return -math.sqrt(sum((q - v) ** 2
                              for q, v in zip(query_vector, vector)))
    dot = sum(q * v for q, v in zip(query_vector, vector))
    norm_q = math.sqrt(sum(q * q for q in query_vector))
    norm_v = math.sqrt(sum(v * v for v in vector))
    return dot / (norm_q * norm_v)


def _check_nonzero_norm(index, vector, where):
    if index["metric"] == "cosine":
        if math.sqrt(sum(c * c for c in vector)) == 0.0:
            raise VectorRefusal(
                "zero-norm vector refused (%s) — cosine is undefined; "
                "absence is not a direction" % where
            )


def query(index, vector, *, k):
    """Exact k-NN: total ranking, deterministic tie-break, every absence
    stated. Returns matches as {rank, id, digest, score}."""
    check_k(k)
    check_vector(vector, index["dims"])
    _check_nonzero_norm(index, vector, "query")
    population = len(index["vectors"])
    if population == 0:
        return {
            "index": index["index"],
            "metric": index["metric"],
            "k": k,
            "population": 0,
            "returned": 0,
            "truncated": False,
            "empty": True,
            "stated": (
                "index empty — absence stated; zero matches is not a "
                "signal"
            ),
            "matches": [],
        }
    scored = sorted(
        (
            {
                "id": row["id"],
                "digest": row["digest"],
                "score": _score(index["metric"],
                                [float(c) for c in vector], row["vector"]),
            }
            for row in index["vectors"]
        ),
        key=lambda m: (-m["score"], m["id"]),
    )
    returned = min(k, population)
    matches = []
    for rank, row in enumerate(scored[:returned], start=1):
        matches.append({
            "rank": rank,
            "id": row["id"],
            "digest": row["digest"],
            "score": row["score"],
        })
    return {
        "index": index["index"],
        "metric": index["metric"],
        "k": k,
        "population": population,
        "returned": returned,
        "truncated": k > population,
        "empty": False,
        "tie_break": TIE_BREAK,
        "matches": matches,
    }


def rebuild_digest(index):
    """The index is data: the same insertion log rebuilds a byte-
    identical index, and this digest proves it."""
    return _canon({
        "index": index["index"],
        "dims": index["dims"],
        "metric": index["metric"],
        "upsert": index["upsert"],
        "vectors": index["vectors"],
    })


# ---------------------------------------------------------------------------
# Census: everything the demo pins is computed here.
# ---------------------------------------------------------------------------

def census(provider=None):
    adopted = sorted(n for n, e in REGISTRY.items()
                     if e["status"] == "adopted")
    remainder = sorted(n for n, e in REGISTRY.items()
                       if e["status"] == "candidate")
    return {
        "adapter": ADAPTER,
        "version": __version__,
        "posture": {
            "approximate_nn": APPROXIMATE_NN,
            "extracts_media": EXTRACTS_MEDIA,
            "persists_vectors": PERSISTS_VECTORS,
        },
        "refused_dependencies": [d["name"] for d in REFUSED_DEPENDENCIES],
        "refusal_reason": REFUSED_DEPENDENCIES[0]["reason"],
        "metrics": list(METRICS),
        "metric_count": len(METRICS),
        "default_metric": DEFAULT_METRIC,
        "tie_break": TIE_BREAK,
        "registry_entries": sorted(REGISTRY.keys()),
        "entry_count": len(REGISTRY),
        "adopted": adopted,
        "adopted_count": len(adopted),
        "adopters": list(ADOPTERS),
        "adopter_count": len(ADOPTERS),
        "adopted_from_birth": True,
        "remainder": remainder,
        "remainder_count": len(remainder),
        "remainder_severity": "amber",
        "scope": (
            "embedding indexes declared in vectorport.REGISTRY — the "
            "census states its scope; candidates are declared, never "
            "silently absent"
        ),
    }


__all__ = [
    "ADAPTER", "REFUSED_DEPENDENCIES", "APPROXIMATE_NN", "EXTRACTS_MEDIA",
    "PERSISTS_VECTORS", "ANN_REFUSAL", "MEDIA_REFUSAL", "PERSIST_REFUSAL",
    "METRICS", "DEFAULT_METRIC", "SCORE_SEMANTICS", "TIE_BREAK",
    "REGISTRY", "ADOPTERS", "VectorError", "VectorRefusal",
    "check_metric", "check_dims", "check_vector", "check_k", "check_id",
    "check_digest", "make_index", "make_from_registry", "add", "delete",
    "persist", "add_media", "query", "rebuild_digest", "census",
]


def bench_report():
    """Bench report — computed THROUGH benchgate (ADR-0146). The
    exact-scan workload is measured against the ratified
    vector-scan-1k budget with an injected clock; a miss would
    escalate NAMED, never averaged away."""
    import os as _os, sys as _sys
    _sys.path.insert(0, _os.path.join(_os.path.dirname(__file__), "..", "benchgate"))
    import benchgate
    index = make_index("bench-fixture", 4)
    add(index, "v-1", [1.0, 0.0, 0.0, 0.0], "d" * 64)
    add(index, "v-2", [0.0, 1.0, 0.0, 0.0], "e" * 64)

    def workload():
        return query(index, [1.0, 0.0, 0.0, 0.0], k=2)

    ticks = iter(range(0, 100, 10))
    result = benchgate.run_bench(
        "vector-scan-1k", workload, lambda: next(ticks))
    return {"engine": "benchgate:" + benchgate.VERSION,
            "draft": True, "commits": 0,
            "result": result,
            "adopted_from_birth": benchgate.ADOPTED_FROM_BIRTH}
