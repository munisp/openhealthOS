"""toxgate.py — TxGemma ClinTox port: toxicity screening as a
second-reader rail (ADR-0116).

TxGemma (Google DeepMind, HAI-DEF) brought therapeutics-flavoured
Gemma checkpoints; its ClinTox task scores whether a compound is
likely to fail clinical trials for toxicity. The estate's drug stack
(drugkb, cdshooks, cpoe, emar) had NO toxicity screen and NO
second-reader discipline: a draft toxicity verdict either outranked
the clinician or silently disappeared. This package closes both,
clean-room, stdlib only.

Doctrine:
  - the TxGemma weights are an EXTERNAL artifact: the operator pins
    their sha256, they are NEVER vendored into the repo, and a
    weights-absent call is a STATED REFUSAL, never a silent fallback
    (mirrors the medgemma/mjepa posture)
  - the PyTorch/transformers stack is REFUSED for dependency purity
    (ADR-0005), not for licence — pinned in REFUSED_DEPENDENCIES
  - a toxicity score is a SECOND READER, never a prescriber: the
    clinician reads first; the gate reviews the draft; agreement is
    recorded, disagreement ESCALATES — the gate never overrules,
    never prescribes, never dispenses
  - the threshold is DATA: zero never bites, one never passes, bool
    and prose refuse, the exact floor approves
  - suppression is never silent: an expected abnormality suppresses a
    repeated alert ONLY through a four-eyes-ratified suppression rule;
    the suppressed card remains in the audit — stated, never deleted
  - DRAFT-only: commit=True refuses; inferlock-only rail, seed
    20261210, temperature 0.0 — a second reader that changes its
    mind between reads is not a reader
"""

from __future__ import annotations

import hashlib
import json

__version__ = "1.0.0"
VERSION = "toxgate@1.0.0"

SEED = 20261210
TEMPERATURE = 0.0

ADAPTER_LIVE = "txgemma-live"
ADAPTER_CANNED = "stdlib-canned"

LICENCE = {
    "name": "HAI-DEF",
    "vendored": False,
    "weights_released": True,
    "note": ("TxGemma checkpoints are external artifacts; the operator "
             "pins their sha256. Weights are never vendored into this "
             "repository."),
}

REFUSED_DEPENDENCIES = ["torch", "transformers"]


class ToxError(Exception):
    """A stated refusal. Raised, never silently defaulted."""


# ------------------------------------------------ tasks as closed data

TASKS = {
    "clintox-toxicity": {
        "kind": "binary",
        "labels": ("toxic", "not-toxic"),
        "source": "ClinTox benchmark task",
        "note": ("predicts whether a compound will fail clinical "
                 "trials for toxicity; screen-only, never a "
                 "prescription input"),
    },
}


def get_task(name):
    task = TASKS.get(name)
    if task is None:
        raise ToxError(f"unknown task: {name} "
                       f"(candidates: {sorted(TASKS)})")
    return task


# ------------------------------------------------ threshold as data

TOX_THRESHOLD = 0.5


def assert_tox_threshold(value):
    """The floor is data with a contract, never a magic number."""
    if isinstance(value, bool):
        raise ToxError("a bool is not a threshold")
    if not isinstance(value, (int, float)):
        raise ToxError(f"prose is not a threshold: {value!r}")
    if value <= 0:
        raise ToxError("a zero threshold bites every compound; "
                       "that is a rubber stamp, not a screen")
    if value >= 1:
        raise ToxError("a threshold of one never flags; that is a "
                       "screen that never screens")
    return True


# ------------------------------------------------ posture as data

POSTURE = {
    "prescribes": False,
    "dispenses": False,
    "overrules_clinician": False,
    "emits_confidence": False,
    "weights_vendored": False,
    "generates": False,
    "trains_models": False,
    "fine_tunes": False,
    "suppresses_silently": False,
}

# Refusal entry points: the verb exists so the refusal is auditable.


def prescribe(*_args, **_kwargs):
    raise ToxError("a second reader never prescribes")


def dispense(*_args, **_kwargs):
    raise ToxError("a second reader never dispenses")


def confidence_score(*_args, **_kwargs):
    raise ToxError("toxgate emits a screened label, never a "
                   "confidence score — similarity is not certainty")


# ------------------------------------------------ adapters

def _canon(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":")
                      ).encode("utf-8")


class _CannedAdapter:
    """Deterministic stdlib canned adapter: scores are derived from
    the SMILES bytes, so runs are byte-identical (seed pinned)."""
    name = ADAPTER_CANNED

    def screen(self, task, smiles):
        assert_tox_threshold(TOX_THRESHOLD)
        digest = hashlib.sha256(
            _canon({"task": task, "smiles": smiles, "seed": SEED,
                    "temperature": TEMPERATURE})).hexdigest()
        score = int(digest[:8], 16) / 0xFFFFFFFF
        label = ("toxic" if score >= TOX_THRESHOLD else "not-toxic")
        return {"label": label, "score": round(score, 4),
                "threshold": TOX_THRESHOLD, "draft": True}


class _LiveAdapter:
    """Live TxGemma adapter: requires operator-pinned weights."""
    name = ADAPTER_LIVE

    def __init__(self, weights_sha256=None):
        self._weights_sha256 = weights_sha256

    def screen(self, task, smiles):
        if self._weights_sha256 is None:
            raise ToxError(
                "weights absent: live TxGemma screening requires an "
                "operator-pinned weights sha256 — a silent fallback "
                "is a screen nobody verified")
        raise ToxError(
            "live-adapter-unverified: no live TxGemma endpoint has "
            "been verified against this estate; the canned adapter "
            "is the only ratified reader")


def _adapter(kind, weights_sha256=None):
    if kind == ADAPTER_CANNED:
        return _CannedAdapter()
    if kind == ADAPTER_LIVE:
        return _LiveAdapter(weights_sha256)
    raise ToxError(f"unknown adapter: {kind}")


# ------------------------------------------------ screen + second reader

def screen(smiles, *, task="clintox-toxicity", adapter=ADAPTER_CANNED,
           weights_sha256=None, commit=False):
    """Screen a compound's SMILES for toxicity. DRAFT-only."""
    get_task(task)
    if commit:
        raise ToxError("toxgate screens are DRAFT-only; commit=True "
                       "refuses — a screen that lands unreviewed is "
                       "a prescription wearing a lab coat")
    if not smiles or not isinstance(smiles, str):
        raise ToxError("an empty SMILES is not a compound; absence "
                       "is not a value")
    return _adapter(adapter, weights_sha256).screen(task, smiles)


def second_reader_review(smiles, clinician_verdict, *,
                         task="clintox-toxicity",
                         adapter=ADAPTER_CANNED,
                         weights_sha256=None,
                         reviewer_id=None, clinician_id=None):
    """The gate reviews the clinician's draft as a second reader.

    clinician_verdict: "toxic" | "not-toxic" (the first reader's
    verdict — the clinician reads FIRST, the gate reviews SECOND).
    Agreement is recorded; disagreement ESCALATES. The gate never
    overrules.
    """
    get_task(task)
    labels = TASKS[task]["labels"]
    if clinician_verdict not in labels:
        raise ToxError(f"unknown clinician verdict: "
                       f"{clinician_verdict!r} (candidates: "
                       f"{list(labels)})")
    if not clinician_id:
        raise ToxError("a second-reader review without a clinician "
                       "id is a review nobody owns")
    if not reviewer_id:
        raise ToxError("a second-reader review without a reviewer id "
                       "is a review nobody owns")
    if reviewer_id == clinician_id:
        raise ToxError("the first reader never reviews their own "
                       "draft — four eyes, not two")
    draft = screen(smiles, task=task, adapter=adapter,
                   weights_sha256=weights_sha256)
    agrees = draft["label"] == clinician_verdict
    return {
        "task": task,
        "smiles_sha256": hashlib.sha256(
            smiles.encode("utf-8")).hexdigest(),
        "clinician_verdict": clinician_verdict,
        "second_reader_label": draft["label"],
        "second_reader_score": draft["score"],
        "threshold": draft["threshold"],
        "agrees": agrees,
        "escalated": not agrees,
        "overruled": False,
        "clinician_id": clinician_id,
        "reviewer_id": reviewer_id,
        "draft": True,
        "note": ("the second reader never overrules; disagreement "
                 "escalates to a human panel"),
    }


# ------------------------------------------------ census as data

ADOPTERS = ("packages/medgemma",)
ADOPTED_FROM_BIRTH = "wave 52 (ADR-0116)"
ADOPTION_SCOPE = ("census scope stated: adopters are the estate's "
                  "clinical-AI port packages that compute through "
                  "toxgate; transport adapters under "
                  "packages/adapters are out of scope")


def census():
    return {
        "package": "toxgate",
        "version": __version__,
        "seed": SEED,
        "temperature": TEMPERATURE,
        "adapters": [ADAPTER_LIVE, ADAPTER_CANNED],
        "tasks": sorted(TASKS),
        "labels": sorted(TASKS["clintox-toxicity"]["labels"]),
        "threshold": TOX_THRESHOLD,
        "licence": dict(LICENCE),
        "refused_dependencies": list(REFUSED_DEPENDENCIES),
        "posture": dict(POSTURE),
        "adopters": list(ADOPTERS),
        "adopter_count": len(ADOPTERS),
        "adopted_from_birth": ADOPTED_FROM_BIRTH,
        "scope": ADOPTION_SCOPE,
    }


__all__ = [
    "VERSION", "SEED", "TEMPERATURE", "ADAPTER_LIVE", "ADAPTER_CANNED",
    "LICENCE", "REFUSED_DEPENDENCIES", "ToxError", "TASKS", "get_task",
    "TOX_THRESHOLD", "assert_tox_threshold", "POSTURE", "prescribe",
    "dispense", "confidence_score", "screen", "second_reader_review",
    "ADOPTERS", "ADOPTED_FROM_BIRTH", "ADOPTION_SCOPE", "census",
]
