"""PseudProof demo (ADR-0127): pseudgate's stable-pseudonym
table de-identification rail. A pseudonym that reshuffles
between runs is a join key with amnesia — policies are four-eyes
closed data, the salt is four-eyes pinned, the same real ID under
the same salt yields the same fake ID on every run, shifts
preserve intervals, over-90 birth dates empty as a STATED rule,
and uncovered columns are NAMED. Live source databases are stated
unverified.

Eight drills:
1. policies-are-closed-four-eyes-data
2. salt-is-four-eyes-pinned-never-a-guess
3. stability-is-the-contract-rerun-identical
4. intervals-preserved-over-90-emptied-stated
5. unmapped-columns-named-never-silent
6. live-source-db-unverified (amber)
7. adoption-real-lakehouse-pseudonym-report
8. census
"""

import copy
import hashlib
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "payloadio"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "pseudgate"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "lakehouse"))

import payloadio  # noqa: E402
import pseudgate  # noqa: E402
import lakehouse  # noqa: E402

DEMO_VERSION = "pseudproof-demo@1.0.0"
CLOCK = "2026-12-31T00:00:00Z"
OUT = os.path.join(os.path.dirname(__file__), "..", "..", "apps",
                   "pwa", "pseudproof.json")

MECHANISM = {
    "name": "pseudgate-stable-pseudonyms",
    "port": "packages/pseudgate",
    "engine": "stdlib-exact — deterministic sha256 pseudonyms; "
              "policies and salts are four-eyes closed data",
    "pattern": "the rail names WHAT is mapped and WHAT is not; "
               "stability is the contract; a column is never "
               "silently passed through",
    "adopted_by": "lakehouse pseudonym-report — first site, "
                  "from the rail's demo wave",
}

TRUTH = {
    "drill_names": [
        "policies-are-closed-four-eyes-data",
        "salt-is-four-eyes-pinned-never-a-guess",
        "stability-is-the-contract-rerun-identical",
        "intervals-preserved-over-90-emptied-stated",
        "unmapped-columns-named-never-silent",
        "live-source-db-unverified",
        "adoption-real-lakehouse-pseudonym-report",
        "census",
    ],
    "severities": ["green", "green", "green", "green", "green",
                   "amber", "green", "green"],
}

ROW = {"patient_id": "PAT-001", "birth_day": 1985,
       "note": "free text"}
VISIT = {"visit_id": "V-1", "patient_id": "PAT-001",
         "admit_day": 100, "discharge_day": 105, "ward": "3W"}


def _stamp(body):
    body["sha256"] = hashlib.sha256(json.dumps(
        body, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    return body


def _drill_policies_closed_four_eyes():
    refusals = []
    try:
        pseudgate.get_policy("ghost-table")
        refusals.append(None)
    except pseudgate.PseudError as exc:
        refusals.append(str(exc))
    ghost = copy.deepcopy(pseudgate.TABLE_POLICIES)
    ghost["ghost-table"] = {"id_cols": ("x",), "date_cols": (),
                            "empty_over_90": False,
                            "ratified_by": ("one",)}
    try:
        pseudgate.get_policy("ghost-table", ghost)
        refusals.append(None)
    except pseudgate.PseudError as exc:
        refusals.append(str(exc))
    good = (all(refusals)
            and all(len(e["ratified_by"]) >= 2
                    for e in pseudgate.TABLE_POLICIES.values()))
    return {"name": "policies-are-closed-four-eyes-data",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "tables": sorted(pseudgate.TABLE_POLICIES),
            "refusals": refusals,
            "evidence": [
                "an unknown table refuses naming candidates — "
                "absence is not a value",
                "an unratified policy refuses; every live "
                "policy carries two named ratifiers"]}


def _drill_salt_four_eyes_pinned():
    refusals = []
    try:
        pseudgate.get_salt("ghost-salt")
        refusals.append(None)
    except pseudgate.PseudError as exc:
        refusals.append(str(exc))
    ghost = {"salt-ghost": {"value": "x", "ratified_by": ("one",)}}
    try:
        pseudgate.get_salt("salt-ghost", ghost)
        refusals.append(None)
    except pseudgate.PseudError as exc:
        refusals.append(str(exc))
    good = all(refusals)
    return {"name": "salt-is-four-eyes-pinned-never-a-guess",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "refusals": refusals,
            "evidence": [
                "an unknown salt refuses — a runtime-invented "
                "salt is a breach, not a convenience",
                "an unratified salt refuses — four eyes, not "
                "two"]}


def _drill_stability_is_the_contract():
    a = pseudgate.pseudonymize_row("clarity-patient", ROW,
                                   salt_id="salt-canned-1",
                                   current_year=2026)
    b = pseudgate.pseudonymize_row("clarity-patient", ROW,
                                   salt_id="salt-canned-1",
                                   current_year=2026)
    good = (a["row"] == b["row"]
            and a["row"]["patient_id"].startswith("PSE-")
            and "PAT-001" not in a["row"]["patient_id"])
    return {"name": "stability-is-the-contract-rerun-identical",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "plan": a,
            "evidence": [
                "the same real ID under the same salt yields "
                "the same fake ID on every run — stability IS "
                "the contract",
                "the real ID never reappears in the output — "
                "reuses_real_ids is False"]}


def _drill_intervals_preserved_over_90_stated():
    visit = pseudgate.pseudonymize_row(
        "clarity-visit", VISIT, salt_id="salt-canned-1",
        current_year=2026)
    v = visit["row"]
    interval_ok = (v["discharge_day"] - v["admit_day"]
                   == VISIT["discharge_day"] - VISIT["admit_day"])
    old = pseudgate.pseudonymize_row(
        "clarity-patient",
        {"patient_id": "PAT-9", "birth_day": 1930, "note": "x"},
        salt_id="salt-canned-1", current_year=2026)
    good = (interval_ok and old["row"]["birth_day"] is None)
    return {"name": "intervals-preserved-over-90-emptied-stated",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "visit": visit, "over_90": old,
            "evidence": [
                "a 5-day admission stays a 5-day admission — "
                "the shift preserves intervals exactly",
                "a birth year over 90 empties to null as a "
                "STATED rule — stated, never silent"]}


def _drill_unmapped_columns_named():
    plan = pseudgate.pseudonymize_row("clarity-patient", ROW,
                                      salt_id="salt-canned-1",
                                      current_year=2026)
    good = (plan["unmapped_columns"] == ["note"]
            and plan["row"]["note"] == "free text")
    return {"name": "unmapped-columns-named-never-silent",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "plan": plan,
            "evidence": [
                "the note column passes through AND is named "
                "in unmapped_columns — a column is never "
                "silently passed through"]}


def _drill_live_source_db_unverified():
    refusals = []
    try:
        pseudgate.pseudonymize_row("clarity-patient",
                                   "live-feed",
                                   salt_id="salt-canned-1",
                                   current_year=2026)
        refusals.append(None)
    except pseudgate.PseudError as exc:
        refusals.append(str(exc))
    live_status = "live-source-db-unverified"
    good = all(refusals) and live_status == "live-source-db-unverified"
    return {"name": "live-source-db-unverified",
            "fate": "amber" if good else "red",
            "severity": "amber" if good else "red",
            "live_status": live_status, "refusals": refusals,
            "evidence": [
                "AMBER: live source-database connectivity is "
                "stated unverified until an operator pins it "
                "four-eyes — the rail computes against "
                "DECLARED rows and says so; never faked green"]}


def _drill_adoption_real_lakehouse_pseudonym_report():
    rep = lakehouse.pseudonym_report()
    direct = lakehouse.pseudonym_report()
    good = (rep == direct
            and rep["engine"] == "pseudgate:" + pseudgate.VERSION
            and rep["commits"] == 0
            and rep["stable"] is True
            and len(rep["tables"]) == 3)
    return {"name": "adoption-real-lakehouse-pseudonym-report",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "engine": rep["engine"], "report": rep,
            "evidence": [
                "lakehouse pseudonym_report computes THROUGH "
                "pseudgate@%s at call time — byte-identical on "
                "recompute" % pseudgate.VERSION,
                "commits stay 0 — the lakehouse matches "
                "capability; the rail names the mapping; "
                "computed, never replayed"]}


def _drill_census():
    c = pseudgate.census()
    good = (c["version"] == "1.0.0" and c["table_count"] == 3
            and c["salt_count"] == 1
            and all(v is False for v in c["posture"].values())
            and len(c["posture"]) == 7
            and c["adopters"] == ["packages/lakehouse"]
            and c["adopted_from_birth"] == "wave 63 (ADR-0127)")
    return {"name": "census",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "version": c["version"], "tables": c["tables"],
            "table_count": c["table_count"],
            "salt_count": c["salt_count"],
            "posture": c["posture"], "adopters": c["adopters"],
            "adopter_count": c["adopter_count"],
            "adopted_from_birth": c["adopted_from_birth"],
            "scope": c["scope"],
            "evidence": [
                "posture 7 × false — reshuffles-per-run/reuses-"
                "real-ids/shifts-intervals/hides-unmapped-"
                "columns/drops-over-90-silently/sells-mapping/"
                "verifies-without-four-eyes",
                "tables %d, salts %d; adopters: %s"
                % (c["table_count"], c["salt_count"],
                   c["adopters"])]}


def run_demo() -> dict:
    body = {
        "demo": DEMO_VERSION,
        "generated_at": CLOCK,
        "mechanism": MECHANISM,
        "adapter": pseudgate.census(),
        "source": {"truth": TRUTH},
        "drills": [
            _drill_policies_closed_four_eyes(),
            _drill_salt_four_eyes_pinned(),
            _drill_stability_is_the_contract(),
            _drill_intervals_preserved_over_90_stated(),
            _drill_unmapped_columns_named(),
            _drill_live_source_db_unverified(),
            _drill_adoption_real_lakehouse_pseudonym_report(),
            _drill_census(),
        ],
        "doctrine": [
            "a pseudonym that reshuffles between runs is a "
            "join key with amnesia (ADR-0127)",
            "stability IS the contract — same real ID, same "
            "salt, same fake ID, every run",
            "the salt is four-eyes pinned — a runtime-invented "
            "salt is a breach",
            "intervals are preserved exactly; over-90 emptying "
            "is a STATED rule",
            "a column outside the policy is named, never "
            "silently passed through",
            "a seam unadopted by its own estate is decoration "
            "— lakehouse's pseudonym-report computes through "
            "this rail from the rail's demo wave",
        ],
        "self_integrity": {"contract": "compact"},
    }
    return _stamp(body)


def main() -> None:
    body = run_demo()
    payloadio.write_text(OUT, json.dumps(body, sort_keys=True,
                                         separators=(",", ":")))
    print("pseudproof: %d drills, adapter %s, sha %s -> %s"
          % (len(body["drills"]), body["adapter"]["package"],
             body["sha256"][:12], OUT))


if __name__ == "__main__":
    main()
