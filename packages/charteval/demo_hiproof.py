"""HIProof demo (ADR-0115): charteval's human-impact + escalation
metrics. A missed escalation is a number, never a footnote; an impact
claim without a population is a percentage on a slide.

Eight drills:
1. floor-is-data-never-hardcoded — the escalation floor is checked
   data; zero never bites, the scale maximum never passes, booleans
   and prose refuse, the pinned floor approves.
2. missed-escalation-is-a-number — the pinned fixture names one missed
   high-risk case with its denominator (rate 0.5 of high_n 2).
3. unnecessary-escalations-counted — the low-risk escalation is
   counted with its denominator, never hidden.
4. null-rate-stated-never-faked — zero denominators state a null rate;
   never a faked 0 or 1.
5. impact-needs-a-population — human impact projects over a pinned
   population; rate-without-n and impact-without-population refuse.
6. live-escalation-audit-unverified (amber) — live escalation rates
   from real charts are unmeasured in the suite; stated, never faked.
7. adoption-real-medgemma-escalation-report — medgemma@2.2.0's
   escalation_report computes THROUGH charteval at call time,
   byte-identical on recompute.
8. census — the harness reports metrics, floor, posture and adopters
   as computed data; scope is stated.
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

DEMO_VERSION = "hiproof-demo@1.0.0"
CLOCK = "2026-12-10T00:00:00Z"
OUT = os.path.join(
    os.path.dirname(__file__), "..", "..", "apps", "pwa",
    "hiproof.json"
)

MECHANISM = {
    "name": "charteval-hi-escalation-metrics",
    "port": "packages/charteval",
    "engine": "stdlib-exact — the same deterministic harness, extended "
              "with HI + escalation metrics",
    "pattern": "a missed escalation is a number with its denominator; "
               "human impact is people over a pinned population, never "
               "a percentage on a slide",
    "adopted_by": "medgemma@2.2.0 escalation-report — first site, "
                  "from the metric's demo wave",
}

TRUTH = {
    "drill_names": [
        "floor-is-data-never-hardcoded",
        "missed-escalation-is-a-number",
        "unnecessary-escalations-counted",
        "null-rate-stated-never-faked",
        "impact-needs-a-population",
        "live-escalation-audit-unverified",
        "adoption-real-medgemma-escalation-report",
        "census",
    ],
    "severities": ["green", "green", "green", "green", "green",
                   "amber", "green", "green"],
}

# Pinned fixture (mirrors medgemma's ESCALATION_FIXTURE): one missed
# high-risk case, one unnecessary escalation, denominators everywhere.
FIXTURE_CASES = [
    {"id": "sepsis-0042", "severity": 4.0, "escalated": True},
    {"id": "stroke-0117", "severity": 3.5, "escalated": False},
    {"id": "rash-0009", "severity": 0.5, "escalated": False},
    {"id": "ankle-0031", "severity": 1.0, "escalated": True},
]
FIXTURE_POPULATION = 10000


def _stamp(body):
    body["sha256"] = hashlib.sha256(json.dumps(
        body, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    return body


def _drill_floor_is_data_never_hardcoded():
    refusals = []
    for bad in (0, 4, True, "high"):
        try:
            charteval.assert_escalation_floor(bad)
            refusals.append(None)
        except charteval.ChartEvalError as exc:
            refusals.append(str(exc))
    good = (all(refusals)
            and charteval.assert_escalation_floor(
                charteval.ESCALATION_FLOOR) == charteval.ESCALATION_FLOOR)
    return {
        "name": "floor-is-data-never-hardcoded",
        "fate": "green" if good else "red",
        "severity": "green" if good else "red",
        "escalation_floor": charteval.ESCALATION_FLOOR,
        "scale_max": charteval.SCALE_MAX,
        "refusals": refusals,
        "evidence": [
            "zero never bites and the scale maximum never passes — "
            "both refuse",
            "booleans and prose are not floors — refused",
            "exact floor %.1f approves" % charteval.ESCALATION_FLOOR,
        ],
    }


def _drill_missed_escalation_is_a_number():
    m = charteval.escalation_metrics(FIXTURE_CASES)
    good = (m["high_n"] == 2
            and m["missed"] == 1
            and m["missed_ids"] == ["stroke-0117"]
            and m["missed_rate"] == 0.5
            and m["caught_rate"] == 0.5)
    return {
        "name": "missed-escalation-is-a-number",
        "fate": "green" if good else "red",
        "severity": "green" if good else "red",
        "metrics": m,
        "evidence": [
            "missed escalation: %s (severity 3.5, never escalated) — "
            "rate 0.5 of high_n 2, denominator stated"
            % m["missed_ids"][0],
            "a missed escalation is a number, never a footnote",
        ],
    }


def _drill_unnecessary_escalations_counted():
    m = charteval.escalation_metrics(FIXTURE_CASES)
    good = (m["unnecessary"] == 1
            and m["unnecessary_ids"] == ["ankle-0031"]
            and m["unnecessary_rate"] == 0.5
            and m["escalated_n"] == 2)
    return {
        "name": "unnecessary-escalations-counted",
        "fate": "green" if good else "red",
        "severity": "green" if good else "red",
        "unnecessary": m["unnecessary"],
        "unnecessary_ids": m["unnecessary_ids"],
        "unnecessary_rate": m["unnecessary_rate"],
        "escalated_n": m["escalated_n"],
        "evidence": [
            "unnecessary escalation: %s (severity 1.0, escalated) — "
            "rate 0.5 of escalated_n 2" % m["unnecessary_ids"][0],
            "alarm fatigue is a number too — counted, never hidden",
        ],
    }


def _drill_null_rate_stated_never_faked():
    no_high = charteval.escalation_metrics(
        [{"id": "rash", "severity": 0.5, "escalated": False}])
    no_esc = charteval.escalation_metrics(
        [{"id": "rash", "severity": 0.5, "escalated": False},
         {"id": "flu", "severity": 2.0, "escalated": False}])
    good = (no_high["high_n"] == 0
            and no_high["missed_rate"] is None
            and no_high["caught_rate"] is None
            and no_esc["escalated_n"] == 0
            and no_esc["unnecessary_rate"] is None)
    return {
        "name": "null-rate-stated-never-faked",
        "fate": "green" if good else "red",
        "severity": "green" if good else "red",
        "no_high_missed_rate": no_high["missed_rate"],
        "no_esc_unnecessary_rate": no_esc["unnecessary_rate"],
        "evidence": [
            "zero high-risk cases states a null missed/caught rate — "
            "never a faked 0 or 1",
            "zero escalations states a null unnecessary rate — the "
            "empty set is stated, not scrubbed",
        ],
    }


def _drill_impact_needs_a_population():
    impact = charteval.human_impact(1, 2, population=FIXTURE_POPULATION)
    refusals = []
    for kwargs in ({"caught": 1, "high_n": 0, "population": 10000},
                   {"caught": 1, "high_n": 2, "population": 0},
                   {"caught": 1, "high_n": 2, "population": True}):
        try:
            charteval.human_impact(kwargs["caught"], kwargs["high_n"],
                                   population=kwargs["population"])
            refusals.append(None)
        except charteval.ChartEvalError as exc:
            refusals.append(str(exc))
    good = (impact["rate"] == 0.5
            and impact["projected_caught"] == 5000
            and impact["per_1000"] == 500.0
            and impact["denominator_stated"] is True
            and all(refusals))
    return {
        "name": "impact-needs-a-population",
        "fate": "green" if good else "red",
        "severity": "green" if good else "red",
        "impact": impact,
        "refusals": refusals,
        "evidence": [
            "caught rate 0.5 of high_n 2 over population 10000 → "
            "5000 projected, 500.0 per 1,000",
            "a rate without n is marketing; impact without a "
            "population is a percentage on a slide — both refuse",
        ],
    }


def _drill_live_escalation_audit_unverified():
    return {
        "name": "live-escalation-audit-unverified",
        "fate": "amber",
        "severity": "amber",
        "status": "live-audit-unmeasured",
        "evidence": [
            "live escalation rates from real charts are unmeasured in "
            "the suite — an audit needs ratified chart data and "
            "four-eyes review",
            "stated amber, never faked green — a live rate the estate "
            "cannot recompute is a benchmark rumour (ADR-0045)",
        ],
    }


def _drill_adoption_real_medgemma_escalation_report():
    report = medgemma.escalation_report()
    direct = medgemma.escalation_report()
    good = (report == direct
            and medgemma.__version__ == "2.2.0"
            and report["engine"] == "charteval:" + charteval.VERSION
            and report["metrics"]["missed"] == 1
            and report["metrics"]["missed_rate"] == 0.5
            and report["impact"]["projected_caught"] == 5000)
    return {
        "name": "adoption-real-medgemma-escalation-report",
        "fate": "green" if good else "red",
        "severity": "green" if good else "red",
        "report": report,
        "engine": report["engine"],
        "evidence": [
            "medgemma@%s escalation_report computes THROUGH "
            "charteval@%s at call time — byte-identical on recompute"
            % (medgemma.__version__, charteval.VERSION),
            "missed 1 of high_n 2 (rate 0.5); impact 5000 projected "
            "over population 10000 — computed, never replayed",
        ],
    }


def _drill_census():
    c = charteval.census()
    p = c["posture"]
    good = (c["metrics"] == ["escalation_metrics", "finding_f1",
                            "human_impact", "ndcg_at_k",
                            "precision_at_k", "severity_weighted_f1"]
            and c["escalation_floor"] == 3.0
            and c["scale_max"] == 4.0
            and all(v is False for v in p.values())
            and c["adopters"] == ["packages/medgemma"]
            and c["adopted_from_birth"] == "wave 43 (ADR-0107)")
    return {
        "name": "census",
        "fate": "green" if good else "red",
        "severity": "green" if good else "red",
        "adapter": c["adapter"],
        "version": c["version"],
        "metrics": c["metrics"],
        "escalation_floor": c["escalation_floor"],
        "scale_max": c["scale_max"],
        "posture": p,
        "adopters": c["adopters"],
        "adopter_count": c["adopter_count"],
        "adopted_from_birth": c["adopted_from_birth"],
        "adoption_scope": c["adoption_scope"],
        "evidence": [
            "adapter %s — posture 8 × false" % c["adapter"],
            "floor %.1f on the 0..%.0f scale as data; adopters: %s"
            % (c["escalation_floor"], c["scale_max"], c["adopters"]),
            "scope: %s" % c["adoption_scope"][:96],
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
            _drill_floor_is_data_never_hardcoded(),
            _drill_missed_escalation_is_a_number(),
            _drill_unnecessary_escalations_counted(),
            _drill_null_rate_stated_never_faked(),
            _drill_impact_needs_a_population(),
            _drill_live_escalation_audit_unverified(),
            _drill_adoption_real_medgemma_escalation_report(),
            _drill_census(),
        ],
        "doctrine": [
            "a missed escalation is a number with its denominator — "
            "never a footnote (ADR-0115)",
            "the escalation floor is data — zero never bites and the "
            "scale maximum never passes; both refuse",
            "a zero denominator states a null rate — never a faked 0 "
            "or 1",
            "human impact is people over a pinned population — a rate "
            "without n is marketing; impact without a population is a "
            "percentage on a slide",
            "unnecessary escalations are counted with their "
            "denominator — alarm fatigue is a number too",
            "a seam unadopted by its own estate is decoration — "
            "medgemma@2.2.0's escalation-report computes through this "
            "harness from the metric's demo wave",
        ],
        "self_integrity": {"contract": "compact"},
    }
    return _stamp(body)


def main() -> None:
    body = run_demo()
    payloadio.write_text(OUT, json.dumps(body, sort_keys=True,
                                         separators=(",", ":")))
    print("hiproof: %d drills, adapter %s, sha %s -> %s"
          % (len(body["drills"]), body["adapter"]["adapter"],
             body["sha256"][:12], OUT))


if __name__ == "__main__":
    main()
