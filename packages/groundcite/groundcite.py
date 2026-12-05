"""GroundCite — the clean-room grounded-citation rail (ADR-0102).

MedGemma 2 (released 2026-12-03, HAI-DEF) made "shows its sources" the
headline: answers anchor in SUPPLIED references — institutional
guidelines, biomedical literature, hospital protocols — and cite
passages so clinicians can verify. This package is the estate's answer
to the question the release raises: "can you trust it?"

The estate's answer: trust is a verification rail, not a model
confidence score.

Doctrines honoured:
- ADR-0005: stdlib-only Python. Grounding verification is string
  surgery and sha256 — no NLP library is needed to CHECK a citation,
  only to mint one. The model mints; this rail verifies.
- SUPPLIED, NEVER FETCHED (FETCHES_REFERENCES=False): the reference
  set is declared data supplied by the operator (guideline passages,
  pinned by sha256). The rail never browses, never retrieves ad hoc,
  never invents a source. fetch_references() is a stated refusal.
- THE CITATION IS A PROOF OBLIGATION: a citation is
  (source_id, start, end, excerpt_sha256). verify_citation recomputes
  the span bytes from the pinned source and compares digests — a
  fabricated citation (the telltale hallucination) REFUSES and names
  source and span. The checksum is the contract.
- EVIDENCE PARAPHRASED NEVER (EVIDENCE_PARAPHRASED=False): the cited
  passage is a byte-exact span of the pinned source, never a summary.
  paraphrase_passage() is a stated refusal.
- COVERAGE IS AN HONEST FRACTION: verify_answer reports
  claims_supported / claims_total and NAMES the ungrounded claims.
  It never emits a trust score (GENERATES_CONFIDENCE=False) — trust
  is the clinician reading the cited passage, not a number the rail
  mints about itself. trust_score() is a stated refusal.
- ABSENCE IS NOT A VALUE: an empty reference set refuses (an answer
  cannot be grounded in nothing); a zero-length span refuses (absence
  is not a passage); a claim with no citation is not an error — it is
  named ungrounded; an answer with no claims states empty=True.
- DRAFT-ONLY downstream: this rail verifies citations; the answer
  itself remains DRAFT and a named human reviewer through writegate
  gates every commit (ADR-0062).
"""

import hashlib
import json

__version__ = "1.0.0"

# ---------------------------------------------------------------------------
# Adapter declaration. There is nothing to approximate: verification is
# exact byte comparison. No seed because no randomness.
# ---------------------------------------------------------------------------

ADAPTER = "stdlib-exact"

APPROXIMATE_GROUNDING = False
FETCHES_REFERENCES = False
EVIDENCE_PARAPHRASED = False
GENERATES_CONFIDENCE = False

_HEX = frozenset("0123456789abcdef")

# Adoption census as data: the estate's clinical-QA port adopted the
# rail from its birth (wave 38, ADR-0102). Scope stated: mjepa emits
# ranked retrieval matches, not citable clinical claims, so it is not
# a candidate.
ADOPTERS = ("packages/medgemma",)
ADOPTED_FROM_BIRTH = True
ADOPTION_SCOPE = (
    "medgemma grounded-guideline-qa is the estate's only clinical-QA "
    "task emitting citable claims; mjepa emits ranked matches, not "
    "claims — census scope stated"
)


class CiteError(Exception):
    """Generic rail failure."""


class CiteRefusal(CiteError):
    """Stated refusal — always names its reason."""


def _canon(obj):
    return hashlib.sha256(
        json.dumps(obj, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()


def _check_digest(digest, what):
    if (
        not isinstance(digest, str)
        or len(digest) != 64
        or any(c not in _HEX for c in digest)
    ):
        raise CiteRefusal(
            "%s is not a canonical sha256 digest — refused: the checksum "
            "is the contract (64 lowercase hex chars)" % what
        )


# ---------------------------------------------------------------------------
# Sources and reference sets. A source is a pinned passage of text; a
# reference set is a closed, digest-pinned bundle of sources.
# ---------------------------------------------------------------------------

def make_source(source_id, text, *, title, publisher):
    """Declare a reference source. text is pinned by sha256; the digest
    is the identity the citations verify against."""
    if not isinstance(source_id, str) or not source_id:
        raise CiteRefusal("source id absent — refused: absence is not a value")
    if not isinstance(text, str) or not text:
        raise CiteRefusal(
            "source %r has no text — refused: absence is not a value; "
            "an empty passage grounds nothing" % source_id
        )
    return {
        "source_id": source_id,
        "sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(),
        "title": title,
        "publisher": publisher,
        "char_len": len(text),
        "text": text,
    }


def make_reference_set(set_id, sources, *, owner=None):
    """Declare a closed reference set. Empty refuses — an answer cannot
    be grounded in nothing. Duplicate source ids refuse. The set digest
    is over the sorted (source_id, sha256) pairs, so the same declared
    set rebuilds byte-identical."""
    if not sources:
        raise CiteRefusal(
            "reference set %r is empty — refused: absence is not a value; "
            "an answer cannot be grounded in nothing" % set_id
        )
    seen = set()
    ordered = []
    for src in sources:
        sid = src["source_id"]
        if sid in seen:
            raise CiteRefusal(
                "duplicate source %r in reference set %r — refused"
                % (sid, set_id)
            )
        seen.add(sid)
        ordered.append(src)
    ordered.sort(key=lambda s: s["source_id"])
    return {
        "set_id": set_id,
        "owner": owner,
        "count": len(ordered),
        "sources": ordered,
        "set_digest": _canon(
            [(s["source_id"], s["sha256"]) for s in ordered]
        ),
    }


def _find_source(refset, source_id):
    for src in refset["sources"]:
        if src["source_id"] == source_id:
            return src
    raise CiteRefusal(
        "unknown source %r — refused: the reference set is closed "
        "data; candidates: %s"
        % (source_id, sorted(s["source_id"] for s in refset["sources"]))
    )


# ---------------------------------------------------------------------------
# Citations: minting (make_citation) and verification (verify_citation).
# The model mints; the rail verifies. A fabricated citation refuses.
# ---------------------------------------------------------------------------

def make_citation(source, claim_id, start, end):
    """Mint a citation over a byte-exact span of a declared source.
    Zero-length and out-of-bounds spans refuse — absence is not a
    passage."""
    if not isinstance(start, int) or not isinstance(end, int):
        raise CiteRefusal("span bounds must be integers — refused")
    if isinstance(start, bool) or isinstance(end, bool):
        raise CiteRefusal("span bounds must be integers — refused")
    if start < 0 or end > source["char_len"] or start > end:
        raise CiteRefusal(
            "span [%d, %d) outside source %r (char_len %d) — refused"
            % (start, end, source["source_id"], source["char_len"])
        )
    if start == end:
        raise CiteRefusal(
            "zero-length span on source %r — refused: absence is not a "
            "passage" % source["source_id"]
        )
    excerpt = source["text"][start:end]
    return {
        "claim_id": claim_id,
        "source_id": source["source_id"],
        "start": start,
        "end": end,
        "excerpt_sha256": hashlib.sha256(excerpt.encode("utf-8")).hexdigest(),
    }


def verify_citation(refset, citation):
    """Verify one citation against the pinned reference set.

    Fail-closed on lies: an excerpt digest that does not match the
    recomputed span bytes is a FABRICATED citation — the telltale
    hallucination — and refuses, naming source and span. Unsupported
    is a coverage statistic; fabricated is a forgery.
    """
    for key in ("claim_id", "source_id", "start", "end", "excerpt_sha256"):
        if key not in citation:
            raise CiteRefusal(
                "citation missing %r — refused: a citation is a proof "
                "obligation, not a suggestion" % key
            )
    _check_digest(citation["excerpt_sha256"], "citation excerpt digest")
    src = _find_source(refset, citation["source_id"])
    start, end = citation["start"], citation["end"]
    if (
        not isinstance(start, int) or not isinstance(end, int)
        or isinstance(start, bool) or isinstance(end, bool)
        or start < 0 or end > src["char_len"] or start > end
    ):
        raise CiteRefusal(
            "span [%s, %s) outside source %r (char_len %d) — refused"
            % (start, end, src["source_id"], src["char_len"])
        )
    if start == end:
        raise CiteRefusal(
            "zero-length span on source %r — refused: absence is not a "
            "passage" % src["source_id"]
        )
    excerpt = src["text"][start:end]
    recomputed = hashlib.sha256(excerpt.encode("utf-8")).hexdigest()
    if recomputed != citation["excerpt_sha256"]:
        raise CiteRefusal(
            "fabricated citation on source %r span [%d, %d) — refused: "
            "the excerpt digest does not match the pinned source bytes; "
            "the checksum is the contract"
            % (src["source_id"], start, end)
        )
    return {
        "verified": True,
        "claim_id": citation["claim_id"],
        "source_id": src["source_id"],
        "span": [start, end],
        "excerpt": excerpt,
        "source_sha256": src["sha256"],
        "set_digest": refset["set_digest"],
    }


def verify_answer(refset, answer):
    """Verify every claim's citations in an answer.

    Returns an honest coverage report: claims_supported/claims_total,
    the ungrounded claim ids NAMED, and each verified citation with its
    byte-exact excerpt. A claim with no citations is not an error — it
    is ungrounded, stated. An answer with no claims states empty=True.
    A fabricated citation anywhere refuses the whole verification —
    fail-closed.
    """
    claims = answer.get("claims", [])
    if not claims:
        return {
            "empty": True,
            "claims_total": 0,
            "claims_supported": 0,
            "coverage": "0/0",
            "ungrounded": [],
            "citations": [],
            "verdict": "stated-empty",
            "note": "no claims to ground — absence is not a value",
        }
    supported = 0
    ungrounded = []
    verified = []
    for claim in claims:
        cid = claim["id"]
        cites = claim.get("citations", [])
        claim_ok = False
        for citation in cites:
            verdict = verify_citation(refset, citation)
            verified.append(verdict)
            claim_ok = True
        if claim_ok:
            supported += 1
        else:
            ungrounded.append(cid)
    return {
        "empty": False,
        "claims_total": len(claims),
        "claims_supported": supported,
        "coverage": "%d/%d" % (supported, len(claims)),
        "ungrounded": ungrounded,
        "citations": verified,
        "verdict": "verified",
    }


# ---------------------------------------------------------------------------
# Stated refusals. Each names its reason; none silently degrades.
# ---------------------------------------------------------------------------

def fetch_references(query):
    raise CiteRefusal(
        "fetch_references refused — FETCHES_REFERENCES=False: references "
        "are SUPPLIED by the operator as pinned data (institutional "
        "guidelines, literature excerpts); this rail never browses, "
        "never retrieves ad hoc, never invents a source"
    )


def paraphrase_passage(source, start, end):
    raise CiteRefusal(
        "paraphrase_passage refused — EVIDENCE_PARAPHRASED=False: the "
        "cited passage is a byte-exact span of the pinned source; a "
        "paraphrase is a new claim, not evidence"
    )


def trust_score(answer):
    raise CiteRefusal(
        "trust_score refused — GENERATES_CONFIDENCE=False: coverage is "
        "an honest fraction (claims_supported/claims_total, ungrounded "
        "named); trust is the clinician reading the cited passage, not "
        "a number the rail mints about itself (ADR-0102)"
    )


# ---------------------------------------------------------------------------
# Census: everything the demo pins is computed here.
# ---------------------------------------------------------------------------

def census(provider=None):
    return {
        "adapter": ADAPTER,
        "version": __version__,
        "posture": {
            "approximate_grounding": APPROXIMATE_GROUNDING,
            "fetches_references": FETCHES_REFERENCES,
            "evidence_paraphrased": EVIDENCE_PARAPHRASED,
            "generates_confidence": GENERATES_CONFIDENCE,
        },
        "adopters": list(ADOPTERS),
        "adopter_count": len(ADOPTERS),
        "adopted_from_birth": ADOPTED_FROM_BIRTH,
        "adoption_scope": ADOPTION_SCOPE,
    }


__all__ = [
    "ADAPTER",
    "APPROXIMATE_GROUNDING", "FETCHES_REFERENCES", "EVIDENCE_PARAPHRASED",
    "GENERATES_CONFIDENCE",
    "ADOPTERS", "ADOPTED_FROM_BIRTH", "ADOPTION_SCOPE",
    "CiteError", "CiteRefusal",
    "make_source", "make_reference_set",
    "make_citation", "verify_citation", "verify_answer",
    "fetch_references", "paraphrase_passage", "trust_score",
    "census",
]
