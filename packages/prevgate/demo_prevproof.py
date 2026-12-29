"""PrevProof demo (ADR-0122): prevgate's preventive-membership
screening rail. A schedule you cannot enumerate is a wellness
poster — schedules are four-eyes closed data, months are DECLARED
(the clock is never rewritten), an overdue screen escalates naming
months_overdue, overridden is always False. Live membership feeds
are stated unverified.

Eight drills:
1. schedules-are-closed-four-eyes-data
2. propose-never-applies-ratify-four-eyes
3. declared-months-clock-never-rewritten
4. overdue-escalates-naming-months-overdue
5. verify-status-four-eyes-overridden-never
6. live-membership-unverified (amber)
7. adoption-real-panelcare-preventive-report
8. census
"""

import copy
import hashlib
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "payloadio"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "prevgate"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "panelcare"))

import payloadio  # noqa: E402
import prevgate  # noqa: E402
import panelcare  # noqa: E402

DEMO_VERSION = "prevproof-demo@1.0.0"
CLOCK = "2026-12-10T00:00:00Z"
OUT = os.path.join(os.path.dirname(__file__), "..", "..", "apps",
                   "pwa", "prevproof.json")

MECHANISM = {
    "name": "prevgate-preventive-screening",
    "port": "packages/prevgate",
    "engine": "stdlib-exact — deterministic DRAFT statuses; "
              "schedules are four-eyes closed data; months are "
              "declared",
    "pattern": "the rail names WHO is due WHAT WHEN; a gap "
               "escalates naming months_overdue; the clock is "
               "never rewritten",
    "adopted_by": "panelcare preventive-report — first site, "
                  "from the rail's demo wave",
}

TRUTH = {
    "drill_names": [
        "schedules-are-closed-four-eyes-data",
        "propose-never-applies-ratify-four-eyes",
        "declared-months-clock-never-rewritten",
        "overdue-escalates-naming-months-overdue",
        "verify-status-four-eyes-overridden-never",
        "live-membership-unverified",
        "adoption-real-panelcare-preventive-report",
        "census",
    ],
    "severities": ["green", "green", "green", "green", "green",
                   "amber", "green", "green"],
}


def _stamp(body):
    body["sha256"] = hashlib.sha256(json.dumps(
        body, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    return body


def _drill_schedules_closed_four_eyes():
    refusals = []
    try:
        prevgate.get_schedule("ghost-screen")
        refusals.append(None)
    except prevgate.PrevError as exc:
        refusals.append(str(exc))
    ghost = copy.deepcopy(prevgate.SCREENING_SCHEDULES)
    ghost["ghost-screen"] = {"name": "g", "interval_months": 6,
                             "eligible_from_age": 18,
                             "ratified_by": ("one",)}
    try:
        prevgate.get_schedule("ghost-screen", ghost)
        refusals.append(None)
    except prevgate.PrevError as exc:
        refusals.append(str(exc))
    good = (all(refusals)
            and all(len(e["ratified_by"]) >= 2
                    for e in prevgate.SCREENING_SCHEDULES.values()))
    return {"name": "schedules-are-closed-four-eyes-data",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "schedules": sorted(prevgate.SCREENING_SCHEDULES),
            "refusals": refusals,
            "evidence": [
                "an unknown schedule refuses naming candidates — "
                "absence is not a value",
                "an unratified entry refuses; every live entry "
                "carries two named ratifiers"]}


def _drill_propose_never_applies():
    registry = copy.deepcopy(prevgate.SCREENING_SCHEDULES)
    draft = prevgate.propose_schedule(
        "prostate-screen",
        {"name": "Prostate Screen", "interval_months": 24,
         "eligible_from_age": 40},
        proposer="prev-sade", registry=registry)
    applies_never = "prostate-screen" not in registry
    refusals = []
    try:
        prevgate.ratify_schedule(draft, ratifier="prev-sade",
                                 registry=registry)
        refusals.append(None)
    except prevgate.PrevError as exc:
        refusals.append(str(exc))
    good = all(refusals) and applies_never
    return {"name": "propose-never-applies-ratify-four-eyes",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "refusals": refusals,
            "evidence": [
                "propose returns a DRAFT that never applies — "
                "a schedule is a clinical-policy act, not a "
                "computation",
                "self-ratification refuses — four eyes, not two"]}


def _drill_declared_months_clock_never_rewritten():
    refusals = []
    try:
        prevgate.screening_status("bp-screen",
                                  last_screened_month=30,
                                  current_month=10, member_age=40)
        refusals.append(None)
    except prevgate.PrevError as exc:
        refusals.append(str(exc))
    try:
        prevgate.screening_status("bp-screen",
                                  last_screened_month=True,
                                  current_month=10, member_age=40)
        refusals.append(None)
    except prevgate.PrevError as exc:
        refusals.append(str(exc))
    good = all(refusals)
    return {"name": "declared-months-clock-never-rewritten",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "refusals": refusals,
            "evidence": [
                "a backwards clock refuses — the clock is never "
                "rewritten",
                "a bool standing in for a month refuses — months "
                "are declared data, never estimated"]}


def _drill_overdue_escalates_naming_months():
    plan = prevgate.screening_status("bp-screen",
                                     last_screened_month=1,
                                     current_month=20, member_age=45)
    good = (plan["escalated"] is True
            and plan["months_overdue"] == 7)
    return {"name": "overdue-escalates-naming-months-overdue",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "plan": plan,
            "evidence": [
                "month 20 against a month-13 due date escalates "
                "naming months_overdue 7 — a gap is an event "
                "with a number, never averaged away"]}


def _drill_verify_status_four_eyes():
    refusals = []
    try:
        prevgate.verify_status("bp-screen", last_screened_month=1,
                               current_month=20, member_age=45,
                               reporter="prev-sade",
                               auditor="prev-sade")
        refusals.append(None)
    except prevgate.PrevError as exc:
        refusals.append(str(exc))
    v = prevgate.verify_status("bp-screen", last_screened_month=1,
                               current_month=20, member_age=45,
                               reporter="prev-sade",
                               auditor="prev-tunde")
    good = (all(refusals) and v["overridden"] is False
            and v["months_overdue"] == 7)
    return {"name": "verify-status-four-eyes-overridden-never",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "plan": v, "refusals": refusals,
            "evidence": [
                "self-audit refuses — four eyes, not two",
                "overridden is always False — a verification is "
                "an audit, never an edit"]}


def _drill_live_membership_unverified():
    refusals = []
    try:
        prevgate.screening_status("bp-screen",
                                  last_screened_month=1,
                                  current_month="live-feed",
                                  member_age=45)
        refusals.append(None)
    except prevgate.PrevError as exc:
        refusals.append(str(exc))
    live_status = "live-membership-unverified"
    good = all(refusals) and live_status == "live-membership-unverified"
    return {"name": "live-membership-unverified",
            "fate": "amber" if good else "red",
            "severity": "amber" if good else "red",
            "live_status": live_status, "refusals": refusals,
            "evidence": [
                "AMBER: live membership-feed connectivity is "
                "stated unverified until an operator pins it "
                "four-eyes — the rail computes against DECLARED "
                "months and says so; never faked green"]}


def _drill_adoption_real_panelcare_preventive_report():
    rep = panelcare.preventive_report()
    direct = panelcare.preventive_report()
    good = (rep == direct
            and rep["engine"] == "prevgate:" + prevgate.VERSION
            and rep["commits"] == 0
            and len(rep["schedules"]) == 3
            and rep["sample_statuses"]["bp-screen"]["months_overdue"]
            == 7)
    return {"name": "adoption-real-panelcare-preventive-report",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "engine": rep["engine"], "report": rep,
            "evidence": [
                "panelcare preventive_report computes THROUGH "
                "prevgate@%s at call time — byte-identical on "
                "recompute" % prevgate.VERSION,
                "commits stay 0 — the panel matches capability; "
                "the rail names the due dates; computed, never "
                "replayed"]}


def _drill_census():
    c = prevgate.census()
    good = (c["version"] == "1.0.0" and c["schedule_count"] == 3
            and all(v is False for v in c["posture"].values())
            and len(c["posture"]) == 7
            and c["adopters"] == ["packages/panelcare"]
            and c["adopted_from_birth"] == "wave 58 (ADR-0122)")
    return {"name": "census",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "version": c["version"], "schedules": c["schedules"],
            "schedule_count": c["schedule_count"],
            "posture": c["posture"], "adopters": c["adopters"],
            "adopter_count": c["adopter_count"],
            "adopted_from_birth": c["adopted_from_birth"],
            "scope": c["scope"],
            "evidence": [
                "posture 7 × false — fabricates-schedules/"
                "rewrites-due-dates/sells-member-data/auto-enrolls/"
                "verifies-without-four-eyes/hides-overdue/"
                "averages-away-gaps",
                "schedules %d; adopters: %s"
                % (c["schedule_count"], c["adopters"])]}


def run_demo() -> dict:
    body = {
        "demo": DEMO_VERSION,
        "generated_at": CLOCK,
        "mechanism": MECHANISM,
        "adapter": prevgate.census(),
        "source": {"truth": TRUTH},
        "drills": [
            _drill_schedules_closed_four_eyes(),
            _drill_propose_never_applies(),
            _drill_declared_months_clock_never_rewritten(),
            _drill_overdue_escalates_naming_months(),
            _drill_verify_status_four_eyes(),
            _drill_live_membership_unverified(),
            _drill_adoption_real_panelcare_preventive_report(),
            _drill_census(),
        ],
        "doctrine": [
            "a schedule you cannot enumerate is a wellness "
            "poster — schedules are four-eyes closed data "
            "(ADR-0122)",
            "months are DECLARED — the clock is never "
            "rewritten; the rail never estimates time",
            "a gap escalates naming months_overdue — an event "
            "with a number, never averaged away",
            "overridden is always False — verification is an "
            "audit, never an edit",
            "live membership feeds are stated unverified — "
            "never a silent fallback",
            "a seam unadopted by its own estate is decoration — "
            "panelcare's preventive-report computes through this "
            "rail from the rail's demo wave",
        ],
        "self_integrity": {"contract": "compact"},
    }
    return _stamp(body)


def main() -> None:
    body = run_demo()
    payloadio.write_text(OUT, json.dumps(body, sort_keys=True,
                                         separators=(",", ":")))
    print("prevproof: %d drills, adapter %s, sha %s -> %s"
          % (len(body["drills"]), body["adapter"]["package"],
             body["sha256"][:12], OUT))


if __name__ == "__main__":
    main()
