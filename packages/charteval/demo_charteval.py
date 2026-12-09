"""ChartProof demo (ADR-0107): the draft-evaluation rail — ADR-0045's
rule in code. MedGemma 2's release headlines carry benchmark claims;
the estate's answer is that a claim you can't recompute is a benchmark
rumour. Every draft task carries a Synthetic Hospital score BEFORE it
ships; denominators or it didn't happen; below the physician mean is a
conversation, not a launch.

Eight drills:
1. severity-weighted-f1-is-weighted — missing the septic shock costs
   more than missing the acne; the weights are data, never vibes.
2. chart-neutral-scoring — a prediction documented in the chart but
   absent from the reference is neither credited nor penalised; a
   hallucination (in neither) counts.
3. patient-level-splits — the patient is the unit of leakage: same
   patient, same split, always; a new salt is a new benchmark version;
   weights that don't sum to one refuse.
4. denominators-or-it-didnt-happen — a floor verdict with n=0 refuses
   ("a score without n is marketing"); an empty score list refuses.
5. floors-stated-never-hardcoded — below the physician mean is a
   conversation, not a launch, and the verdict NAMES the gap;
   at-or-above states itself too.
6. live-benchmark-unverified (amber) — MedGemma's published numbers are
   vendor-computed; recomputing them live needs operator-supplied
   weights, absent in the suite. Stated, never faked.
7. adoption-real-medgemma-eval-report — the estate adoption is real:
   medgemma@1.6.0's eval_report() scores all five draft tasks THROUGH
   this harness at call time, and the multi-step cds-suggestion task
   is NAMED below the physician floor.
8. census — the harness reports posture, metrics, adopters, and
   adoption scope as computed data.
"""

import hashlib
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "payloadio"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "charteval"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "medgemma"))

import payloadio  # noqa: E402
import charteval  # noqa: E402
import medgemma  # noqa: E402

DEMO_VERSION = "chartproof-demo@1.1.0"
CLOCK = "2026-12-06T00:00:00Z"
OUT = os.path.join(
    os.path.dirname(__file__), "..", "..", "apps", "pwa", "chartproof.json"
)

MECHANISM = {
    "name": "charteval-scored-harness",
    "port": "packages/charteval",
    "engine": "stdlib-exact — scoring is arithmetic over declared "
              "weights; no seed because there is no randomness",
    "pattern": "MedGemma 2 benchmark headlines (2026-12-03) answered: "
               "claims are recomputed through the harness, never "
               "repeated — ADR-0045's rule in code",
    "adopted_by": "medgemma@1.6.0 eval-report — first site, from the "
                  "rail's demo wave",
}

TRUTH = {
    "drill_names": [
        "severity-weighted-f1-is-weighted",
        "chart-neutral-scoring",
        "patient-level-splits",
        "denominators-or-it-didnt-happen",
        "floors-stated-never-hardcoded",
        "live-benchmark-unverified",
        "adoption-real-medgemma-eval-report",
        "census",
    ],
    "severities": ["green", "green", "green", "green", "green",
                   "amber", "green", "green"],
}

# Pinned severity fixture: missing sepsis (weight 3) vs missing acne
# (weight 1) — the severe miss must score strictly lower.
SEVERITY_FIXTURE = {"reference": {"sepsis": 3, "acne": 1}}

# Pinned chart fixture: hypertension is charted but unreferenced;
# lupus is in neither — a hallucination.
CHART_FIXTURE = {
    "reference": {"sepsis": 3, "t2dm": 1},
    "chart": {"sepsis", "t2dm", "hypertension"},
}

# Pinned adoption expectations, recomputed through charteval at demo
# time from medgemma.EVAL_FIXTURE — the report is never replayed.
EXPECTED_BELOW_FLOOR = ["cds-suggestion-draft"]
EXPECTED_TASKS = 5
EXPECTED_MIN_N = 3


def _stamp(body):
    body["sha256"] = hashlib.sha256(json.dumps(
        body, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    return body


def _drill_severity_weighted_f1_is_weighted():
    """Missing the septic shock costs more than missing the acne."""
    ref = dict(SEVERITY_FIXTURE["reference"])
    miss_severe = charteval.severity_weighted_f1(ref, ["acne"])
    miss_mild = charteval.severity_weighted_f1(ref, ["sepsis"])
    perfect = charteval.severity_weighted_f1(ref, ["sepsis", "acne"])
    good = miss_severe < miss_mild < perfect == 1.0
    return {
        "name": "severity-weighted-f1-is-weighted",
        "fate": "green" if good else "red",
        "severity": "green" if good else "red",
        "miss_severe": round(miss_severe, 4),
        "miss_mild": round(miss_mild, 4),
        "perfect": perfect,
        "weights": ref,
        "evidence": [
            "missing sepsis (w3) scores %.4f; missing acne (w1) scores "
            "%.4f — severity is weighted data, never vibes"
            % (miss_severe, miss_mild),
            "perfect prediction scores 1.0 — the scale is anchored",
        ],
    }


def _drill_chart_neutral_scoring():
    """Charted-but-unreferenced is ignored; a hallucination counts."""
    ref = dict(CHART_FIXTURE["reference"])
    chart = set(CHART_FIXTURE["chart"])
    neutral = charteval.severity_weighted_f1(
        ref, ["sepsis", "t2dm", "hypertension"],
        chart=chart, chart_neutral=True)
    strict = charteval.severity_weighted_f1(
        ref, ["sepsis", "t2dm", "hypertension"],
        chart=chart, chart_neutral=False)
    hallu = charteval.severity_weighted_f1(
        ref, ["sepsis", "t2dm", "lupus"],
        chart=chart, chart_neutral=True)
    good = neutral == 1.0 and strict < 1.0 and hallu < 1.0
    return {
        "name": "chart-neutral-scoring",
        "fate": "green" if good else "red",
        "severity": "green" if good else "red",
        "chart_neutral": neutral,
        "strict": round(strict, 4),
        "hallucination": round(hallu, 4),
        "evidence": [
            "hypertension charted but unreferenced: neutral %.1f — "
            "neither credited nor penalised" % neutral,
            "hallucinated lupus (in neither): %.4f — a prediction in "
            "neither reference nor chart COUNTS" % hallu,
            "scoring what the chart never said as wrong is how "
            "benchmarks punish correct reading",
        ],
    }


def _drill_patient_level_splits():
    """Same patient, same split, always; salt changes the draw; bad
    weights refuse."""
    patients = ["p-%04d" % i for i in range(50)]
    a = {p: charteval.assign_split(p, salt="sh-v1") for p in patients}
    b = {p: charteval.assign_split(p, salt="sh-v1") for p in patients}
    c = {p: charteval.assign_split(p, salt="sh-v2") for p in patients}
    deterministic = a == b
    salt_changes = sum(1 for p in patients if a[p] != c[p]) > 0
    try:
        charteval.assign_split("p-0001", splits=(("train", 0.5),))
        refused, msg = False, ""
    except charteval.ChartEvalError as exc:
        msg = str(exc)
        refused = "sum to 1" in msg
    good = deterministic and salt_changes and refused
    return {
        "name": "patient-level-splits",
        "fate": "green" if good else "red",
        "severity": "green" if good else "red",
        "patients": len(patients),
        "deterministic": deterministic,
        "salt_changes_draws": salt_changes,
        "weights_refusal": msg,
        "splits": sorted(set(a.values())),
        "evidence": [
            "50 patients split twice byte-identical — the patient is "
            "the unit of leakage: encounters inherit the split",
            "a new salt is a new benchmark version: draws change",
            "weights summing to 0.5 refuse: %s" % msg[:72],
        ],
    }


def _drill_denominators_or_it_didnt_happen():
    """n=0 refuses; an empty score list refuses."""
    try:
        charteval.floor_verdict(0.9, physician_mean=0.73, n=0)
        n_refused, n_msg = False, ""
    except charteval.ChartEvalError as exc:
        n_msg = str(exc)
        n_refused = "marketing" in n_msg
    try:
        charteval.report("any-task", [])
        r_refused, r_msg = False, ""
    except charteval.ChartEvalError as exc:
        r_msg = str(exc)
        r_refused = "empty score list" in r_msg
    rep = charteval.report("patient-diagnosis", [0.5, 0.7, 0.9])
    good = n_refused and r_refused and rep["n"] == 3
    return {
        "name": "denominators-or-it-didnt-happen",
        "fate": "green" if good else "red",
        "severity": "green" if good else "red",
        "n_zero_refusal": n_msg,
        "empty_report_refusal": r_msg,
        "report": rep,
        "evidence": [
            "floor verdict at n=0: %s — a rate without n is marketing"
            % n_msg[:72],
            "empty score list refuses: %s" % r_msg[:48],
            "report carries n=%d alongside mean %.4f" % (rep["n"],
                                                         rep["mean"]),
        ],
    }


def _drill_floors_stated_never_hardcoded():
    """Below the mean is a conversation, not a launch — the verdict
    NAMES the gap; at-or-above states itself too."""
    below = charteval.floor_verdict(0.60, physician_mean=0.73, n=100)
    above = charteval.floor_verdict(0.80, physician_mean=0.73, n=100)
    good = (below["verdict"].startswith("below-physician-mean")
            and below["gap"] == -0.13
            and above["verdict"] == "at-or-above-physician-mean"
            and above["gap"] == 0.07)
    return {
        "name": "floors-stated-never-hardcoded",
        "fate": "green" if good else "red",
        "severity": "green" if good else "red",
        "below": below,
        "above": above,
        "evidence": [
            "0.60 vs 0.73 (n=100): %r — the gap %.2f is named, never "
            "rounded away" % (below["verdict"][:44], below["gap"]),
            "0.80 vs 0.73 (n=100): %r — the floor is an argument, "
            "not a hardcoded constant" % above["verdict"],
            "deployments declare their physician_mean; the harness "
            "never invents one",
        ],
    }


def _drill_live_benchmark_unverified():
    """MedGemma's published numbers are vendor-computed; recomputing
    them live needs operator-supplied weights, absent in the suite."""
    present = medgemma.weights_present()
    try:
        medgemma.live_executor("grounded-guideline-qa", {})
        refused, msg = False, ""
    except Exception as exc:
        msg = str(exc)
        refused = True
    good = (present is False) and refused
    return {
        "name": "live-benchmark-unverified",
        "fate": "amber",
        "severity": "amber",
        "weights_present": present,
        "live_refusal": msg[:120],
        "evidence": [
            "published benchmark numbers are vendor-computed — the "
            "estate recomputes, never repeats",
            "live recompute needs operator-supplied weights: absent "
            "in the suite (weights_present=%s); refusal: %s"
            % (present, msg[:72]),
            "stated amber, never a faked green",
        ],
    }


def _drill_adoption_real_medgemma_eval_report():
    """medgemma@1.6.0's eval_report() scores all five draft tasks
    THROUGH this harness at call time; the cds-suggestion task is
    NAMED below the physician floor."""
    report = medgemma.eval_report()
    cds = report["tasks"]["cds-suggestion-draft"]
    # Recompute the cds task's scores directly through charteval —
    # the report is computed, never replayed.
    cfg = medgemma.EVAL_FIXTURE["cds-suggestion-draft"]
    recomputed = [round(medgemma._score_instance(
        cfg["metric"], inst, k=cfg.get("k", 3)), 4)
        for inst in cfg["instances"]]
    good = (report["tasks_scored"] == EXPECTED_TASKS
            and report["min_denominator"] == EXPECTED_MIN_N
            and report["below_floor"] == EXPECTED_BELOW_FLOOR
            and cds["scores"] == recomputed
            and cds["verdict"]["verdict"].startswith(
                "below-physician-mean")
            and report["engine"] == "charteval:" + charteval.VERSION)
    return {
        "name": "adoption-real-medgemma-eval-report",
        "fate": "green" if good else "red",
        "severity": "green" if good else "red",
        "engine": report["engine"],
        "tasks_scored": report["tasks_scored"],
        "min_denominator": report["min_denominator"],
        "below_floor": report["below_floor"],
        "cds_scores": cds["scores"],
        "cds_recomputed": recomputed,
        "cds_verdict": cds["verdict"],
        "eval_engine": "charteval:" + charteval.VERSION,
        "evidence": [
            "eval_report() executed: %d tasks scored, every score "
            "carries n=%d" % (report["tasks_scored"],
                              report["min_denominator"]),
            "cds-suggestion mean %.4f vs floor %.2f — %r: the "
            "multi-step task is NAMED, not hidden"
            % (cds["report"]["mean"], cds["verdict"]["physician_mean"],
               cds["verdict"]["verdict"][:44]),
            "scores recomputed through charteval at demo time and "
            "byte-identical — the report is computed, never replayed",
        ],
    }


def _drill_census():
    """The census is computed, not asserted: posture, metrics,
    adopters, adoption scope."""
    c = charteval.census()
    p = c["posture"]
    good = (c["metrics"] == ["escalation_metrics", "finding_f1",
                             "human_impact", "ndcg_at_k",
                             "precision_at_k", "severity_weighted_f1"]
            and c["escalation_floor"] == 3.0
            and c["scale_max"] == 4.0
            and c["splits"] == "patient-level"
            and p["score_without_denominator"] is False
            and p["patient_leakage"] is False
            and p["chart_unseen_penalised"] is False
            and p["floor_hardcoded"] is False
            and p["unweighted_severity"] is False
            and c["adopters"] == ["packages/medgemma"]
            and c["adopted_from_birth"] == "wave 43 (ADR-0107)")
    return {
        "name": "census",
        "fate": "green" if good else "red",
        "severity": "green" if good else "red",
        "adapter": c["adapter"],
        "metrics": c["metrics"],
        "splits": c["splits"],
        "posture": p,
        "adopters": c["adopters"],
        "adopter_count": c["adopter_count"],
        "adopted_from_birth": c["adopted_from_birth"],
        "adoption_scope": c["adoption_scope"],
        "evidence": [
            "adapter %s — metrics %s" % (c["adapter"], c["metrics"]),
            "adopters: %s; scope: %s"
            % (c["adopters"], c["adoption_scope"][:96]),
        ],
    }


def run_demo() -> dict:
    body = {
        "demo": DEMO_VERSION,
        "generated_at": CLOCK,
        "mechanism": MECHANISM,
        "adapter": charteval.census(),
        "source": {"truth": TRUTH},
        "drills": [
            _drill_severity_weighted_f1_is_weighted(),
            _drill_chart_neutral_scoring(),
            _drill_patient_level_splits(),
            _drill_denominators_or_it_didnt_happen(),
            _drill_floors_stated_never_hardcoded(),
            _drill_live_benchmark_unverified(),
            _drill_adoption_real_medgemma_eval_report(),
            _drill_census(),
        ],
        "doctrine": [
            "a claim you can't recompute is a benchmark rumour — "
            "every draft task ships with a Synthetic Hospital score, "
            "run BEFORE shipping, not after an incident (ADR-0045)",
            "severity is weighted data, never vibes — missing the "
            "septic shock costs more than missing the acne",
            "chart-neutral scoring — the chart may document more than "
            "the reference covers; a hallucination is a prediction in "
            "neither, and it counts",
            "the patient is the unit of leakage — encounters inherit "
            "their patient's split, always",
            "denominators or it didn't happen — a rate without n is "
            "marketing",
            "below the physician mean is a conversation, not a launch "
            "— the floor is an argument, not a hardcoded constant",
            "a seam unadopted by its own estate is decoration — "
            "medgemma@1.6.0's eval-report scores its five draft tasks "
            "through this harness from the rail's demo wave",
        ],
        "self_integrity": {"contract": "compact"},
    }
    return _stamp(body)


def main() -> None:
    body = run_demo()
    payloadio.write_text(OUT, json.dumps(body, sort_keys=True,
                                         separators=(",", ":")))
    print("chartproof: %d drills, adapter %s, sha %s -> %s"
          % (len(body["drills"]), body["adapter"]["adapter"],
             body["sha256"][:12], OUT))


if __name__ == "__main__":
    main()
