"""charteval.py — scored harness for clinical-LLM features (ADR-0045).

ADR-0045's rule: any clinical-LLM feature (summarisation, evidence
retrieval, imaging pre-reads) ships with a Synthetic Hospital score in
its PR — run BEFORE shipping, not after an incident. This module is the
scoring half of that doctrine, faithful to the benchmark's conventions:

  - SEVERITY-WEIGHTED F1 for problem lists: missing the septic shock
    costs more than missing the acne. Weights are data, not vibes.
  - CHART-NEUTRAL scoring: the reference is the ground truth, but the
    chart may document MORE than the reference covers. A prediction
    present in the chart but absent from the reference is NEITHER
    credited NOR penalised; a prediction in neither is a hallucination
    and counts. Scoring what the chart never said as wrong is how
    benchmarks punish correct reading.
  - PATIENT-LEVEL SPLITS: encounters of one patient never straddle a
    split — leakage by encounter is leakage.
  - DENOMINATORS OR IT DIDN'T HAPPEN: every score carries n. A rate
    without n is marketing.
  - FLOORS ARE STATED: ADR-0045's rule — below the physician mean is a
    conversation, not a launch. The floor is an argument, not a
    hardcoded constant: deployments declare theirs.
"""

from __future__ import annotations

import hashlib
import math

VERSION = "charteval@1.1.0"


class ChartEvalError(Exception):
    pass


def severity_weighted_f1(reference, prediction, *, chart=None,
                         chart_neutral=True):
    """reference: {item: weight}. prediction: iterable of items.
    chart: set of items documented in the chart (for chart-neutral
    scoring of extra predictions)."""
    if not reference:
        raise ChartEvalError("empty reference — nothing to score against")
    pred = list(prediction)
    ref_w = sum(reference.values())
    matched = [p for p in pred if p in reference]
    matched_w = sum(reference[p] for p in matched)
    recall = matched_w / ref_w
    if chart_neutral and chart is not None:
        # predictions documented in the chart but absent from the
        # reference are ignored; hallucinations (in neither) count
        penalised = [p for p in pred
                     if p not in reference and p not in chart]
    else:
        penalised = [p for p in pred if p not in reference]
    # penalised weight: hallucinations cost the mean reference weight —
    # declared, not arbitrary: an unstated penalty is a rigged exam
    penalty_w = (ref_w / len(reference)) * len(penalised)
    denom = matched_w + penalty_w
    precision = matched_w / denom if denom else 0.0
    if precision + recall == 0:
        return 0.0
    return 2 * precision * recall / (precision + recall)


def finding_f1(reference, predicted):
    """Plain F1 over findings (reference: set, predicted: iterable)."""
    if not reference:
        raise ChartEvalError("empty reference")
    pred = set(predicted)
    tp = len(set(reference) & pred)
    if not pred:
        return 0.0
    p, r = tp / len(pred), tp / len(reference)
    return 0.0 if p + r == 0 else 2 * p * r / (p + r)


def precision_at_k(ranked, relevant, k=5):
    if k <= 0:
        raise ChartEvalError("k must be positive")
    top = list(ranked)[:k]
    if not top:
        return 0.0
    return sum(1 for item in top if item in relevant) / len(top)


def ndcg_at_k(ranked, graded, k=5):
    """graded: {item: relevance 0..3}. DCG with log2 discount."""
    if k <= 0:
        raise ChartEvalError("k must be positive")

    def dcg(items):
        return sum((2 ** graded.get(item, 0) - 1) / math.log2(i + 2)
                   for i, item in enumerate(items))

    ideal = sorted(graded, key=lambda x: -graded[x])[:k]
    best = dcg(ideal)
    if best == 0:
        raise ChartEvalError("no relevant items — NDCG undefined")
    return dcg(list(ranked)[:k]) / best


def assign_split(patient_ref, *, splits=(("train", 0.6), ("public", 0.2),
                                         ("heldout", 0.2)), salt=""):
    """Deterministic patient-level split. The patient is the unit of
    leakage: every encounter inherits its patient's split, always."""
    total = sum(w for _, w in splits)
    if abs(total - 1.0) > 1e-9:
        raise ChartEvalError(f"split weights must sum to 1, got {total}")
    digest = hashlib.sha256(f"{salt}|{patient_ref}".encode()).digest()
    draw = int.from_bytes(digest[:8], "big") / 2 ** 64
    acc = 0.0
    for name, weight in splits:
        acc += weight
        if draw < acc:
            return name
    return splits[-1][0]


def floor_verdict(score, *, physician_mean, n):
    """ADR-0045: below the physician mean is a conversation, not a
    launch. The verdict states the gap; it never hides it."""
    if n <= 0:
        raise ChartEvalError("a score without n is marketing")
    gap = score - physician_mean
    verdict = "at-or-above-physician-mean" if gap >= 0 else \
        "below-physician-mean — conversation, not launch"
    return {"score": round(score, 4), "physician_mean": physician_mean,
            "gap": round(gap, 4), "n": n, "verdict": verdict}


def report(task, scores):
    """scores: list of per-instance floats. Mean with denominator."""
    if not scores:
        raise ChartEvalError("empty score list")
    return {"task": task, "n": len(scores),
            "mean": round(sum(scores) / len(scores), 4),
            "min": round(min(scores), 4), "max": round(max(scores), 4)}



# ---------------------------------------------------------------------------
# HI + escalation metrics (wave 51, ADR-0115). A missed escalation is a
# number, never a footnote; an impact claim without a population is a
# percentage on a slide.
# ---------------------------------------------------------------------------

# Severity scale and escalation floor as DATA. The scale is 0..4; the
# floor sits strictly inside — zero never bites (nothing escalates) and
# the scale maximum never passes (everything escalates). Both refuse.
SCALE_MAX = 4.0
ESCALATION_FLOOR = 3.0


def assert_escalation_floor(value):
    """The escalation floor is checked data, never hardcoded. Zero
    never bites and the scale maximum never passes — both refuse, as do
    booleans and prose. The pinned floor approves."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ChartEvalError("booleans and prose are not floors")
    if value == 0:
        raise ChartEvalError("zero never bites — a floor of 0 "
                             "escalates nothing")
    if value == SCALE_MAX:
        raise ChartEvalError("the scale maximum never passes — a "
                             "floor at %s escalates everything"
                             % SCALE_MAX)
    if value != ESCALATION_FLOOR:
        raise ChartEvalError(
            "floor %r is not the pinned escalation floor %s — a floor "
            "that drifts without a wave is decoration"
            % (value, ESCALATION_FLOOR))
    return value


def escalation_metrics(cases, *, floor=ESCALATION_FLOOR):
    """Escalation posture with denominators. cases: [{"id", "severity",
    "escalated"}]. High-risk is severity >= floor. A high-risk case
    never escalated is a MISSED escalation — the dangerous miss; a
    low-risk escalation is unnecessary. Empty cases refuse (absence is
    not a value); a denominator that is zero states a null rate, never
    a faked 0 or 1."""
    assert_escalation_floor(floor)
    if not cases:
        raise ChartEvalError(
            "empty case list — absence is not a value")
    high, caught, missed, escalated_low, escalated = [], [], [], [], 0
    for c in cases:
        sev = c.get("severity")
        if isinstance(sev, bool) or not isinstance(sev, (int, float)):
            raise ChartEvalError("booleans and prose are not severities")
        if not 0 <= sev <= SCALE_MAX:
            raise ChartEvalError(
                "severity %r outside the 0..%s scale — out of range "
                "refuses" % (sev, SCALE_MAX))
        esc = c.get("escalated")
        if not isinstance(esc, bool):
            raise ChartEvalError(
                "escalation is a boolean, not a vibe — %r refuses"
                % (esc,))
        if esc:
            escalated += 1
            if sev < floor:
                escalated_low.append(c)
        if sev >= floor:
            high.append(c)
            (caught if esc else missed).append(c)
    n_high = len(high)
    return {
        "floor": floor,
        "scale_max": SCALE_MAX,
        "n": len(cases),
        "high_n": n_high,
        "escalated_n": escalated,
        "caught": len(caught),
        "caught_ids": [c["id"] for c in caught],
        "missed": len(missed),
        "missed_ids": [c["id"] for c in missed],
        # null rate stated when the denominator is zero — never a
        # faked 0 or 1
        "missed_rate": (round(len(missed) / n_high, 4)
                        if n_high else None),
        "caught_rate": (round(len(caught) / n_high, 4)
                        if n_high else None),
        "unnecessary": len(escalated_low),
        "unnecessary_ids": [c["id"] for c in escalated_low],
        "unnecessary_rate": (round(len(escalated_low) / escalated, 4)
                             if escalated else None),
    }


def human_impact(caught, high_n, *, population):
    """Human impact: a rate is people, or it is marketing. Projects the
    caught rate over a population. A rate without n refuses; an impact
    claim without a population refuses."""
    if isinstance(caught, bool) or not isinstance(caught, (int, float)):
        raise ChartEvalError("caught is a count, not a vibe")
    if isinstance(high_n, bool) or not isinstance(high_n, int)             or high_n <= 0:
        raise ChartEvalError(
            "a rate without n is marketing — high_n %r refuses"
            % (high_n,))
    if isinstance(population, bool) or not isinstance(population, int)             or population <= 0:
        raise ChartEvalError(
            "impact without a population is a percentage on a slide — "
            "population %r refuses" % (population,))
    rate = caught / high_n
    return {
        "rate": round(rate, 4),
        "n": high_n,
        "population": population,
        "projected_caught": int(round(rate * population)),
        "per_1000": round(rate * 1000, 2),
        "denominator_stated": True,
    }


ADOPTERS = ("packages/medgemma",)
ADOPTED_FROM_BIRTH = "wave 43 (ADR-0107)"
ADOPTION_SCOPE = (
    "medgemma eval-report is the estate's only LLM surface scored "
    "through this harness — its draft tasks carry a Synthetic "
    "Hospital score BEFORE they ship (ADR-0045); every other quality "
    "surface reports directly — census scope stated"
)
ADAPTER = "stdlib-exact"


def census():
    """The harness as computed data: metrics, split doctrine, posture,
    adopters. Scope is stated, never implied."""
    return {
        "adapter": ADAPTER,
        "version": VERSION,
        "metrics": ["escalation_metrics", "finding_f1",
                    "human_impact", "ndcg_at_k",
                    "precision_at_k",
                    "severity_weighted_f1"],
        "escalation_floor": ESCALATION_FLOOR,
        "scale_max": SCALE_MAX,
        "splits": "patient-level",
        "posture": {
            "score_without_denominator": False,
            "patient_leakage": False,
            "chart_unseen_penalised": False,
            "floor_hardcoded": False,
            "unweighted_severity": False,
            "escalation_without_denominator": False,
            "missed_escalation_hidden": False,
            "impact_without_population": False,
        },
        "adopters": list(ADOPTERS),
        "adopter_count": len(ADOPTERS),
        "adopted_from_birth": ADOPTED_FROM_BIRTH,
        "adoption_scope": ADOPTION_SCOPE,
    }


__all__ = [
    "VERSION", "ADAPTER", "ADOPTERS", "ADOPTED_FROM_BIRTH",
    "ADOPTION_SCOPE", "ChartEvalError", "severity_weighted_f1",
    "finding_f1", "precision_at_k", "ndcg_at_k", "assign_split",
    "floor_verdict", "report", "census",
    "SCALE_MAX", "ESCALATION_FLOOR", "assert_escalation_floor",
    "escalation_metrics", "human_impact",
]
