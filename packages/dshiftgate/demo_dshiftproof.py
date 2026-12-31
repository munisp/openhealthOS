"""DShiftProof demo (ADR-0128): dshiftgate's DICOM header
date-shift contract rail. A date shift that changes between runs
is a privacy tool with amnesia — modalities are four-eyes closed
data, the shift is DECLARED or derived deterministically per
study key (stable every re-run), every date moves by the SAME
shift so intervals are preserved with an interval_check proof,
and detection modes state their trade-offs as data. Live scanner
feeds are stated unverified.

Eight drills:
1. modalities-are-closed-four-eyes-data
2. shift-is-declared-or-derived-never-random
3. intervals-preserved-exactly-check-is-proof
4. detection-modes-state-trade-offs-never-silent
5. verify-four-eyes-overridden-never
6. live-scanner-feed-unverified (amber)
7. adoption-real-dicomport-dateshift-report
8. census
"""

import copy
import hashlib
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "payloadio"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "dshiftgate"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "dicomport"))

import payloadio  # noqa: E402
import dshiftgate  # noqa: E402
import dicomport  # noqa: E402

DEMO_VERSION = "dshiftproof-demo@1.0.0"
CLOCK = "2026-12-31T00:00:00Z"
OUT = os.path.join(os.path.dirname(__file__), "..", "..", "apps",
                   "pwa", "dshiftproof.json")

MECHANISM = {
    "name": "dshiftgate-date-shift-contract",
    "port": "packages/dshiftgate",
    "engine": "stdlib-exact — deterministic DRAFT shifts; "
              "modalities and detection modes are four-eyes "
              "closed data",
    "pattern": "the rail names the shift and proves the "
               "interval; a mode's trade-off is stated, never "
               "a silent default",
    "adopted_by": "dicomport dateshift-report — first site, "
                  "from the rail's demo wave",
}

TRUTH = {
    "drill_names": [
        "modalities-are-closed-four-eyes-data",
        "shift-is-declared-or-derived-never-random",
        "intervals-preserved-exactly-check-is-proof",
        "detection-modes-state-trade-offs-never-silent",
        "verify-four-eyes-overridden-never",
        "live-scanner-feed-unverified",
        "adoption-real-dicomport-dateshift-report",
        "census",
    ],
    "severities": ["green", "green", "green", "green", "green",
                   "amber", "green", "green"],
}

DATES = {"acquisition_day": 100, "presentation_day": 103}


def _stamp(body):
    body["sha256"] = hashlib.sha256(json.dumps(
        body, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    return body


def _drill_modalities_closed_four_eyes():
    refusals = []
    try:
        dshiftgate.get_modality("ghost-modality")
        refusals.append(None)
    except dshiftgate.DshiftError as exc:
        refusals.append(str(exc))
    ghost = copy.deepcopy(dshiftgate.MODALITIES)
    ghost["ghost-modality"] = {"name": "g", "date_fields": ("x",),
                               "ratified_by": ("one",)}
    try:
        dshiftgate.get_modality("ghost-modality", ghost)
        refusals.append(None)
    except dshiftgate.DshiftError as exc:
        refusals.append(str(exc))
    good = (all(refusals)
            and all(len(e["ratified_by"]) >= 2
                    for e in dshiftgate.MODALITIES.values()))
    return {"name": "modalities-are-closed-four-eyes-data",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "modalities": sorted(dshiftgate.MODALITIES),
            "refusals": refusals,
            "evidence": [
                "an unknown modality refuses naming candidates "
                "— absence is not a value",
                "an unratified modality refuses; every live "
                "entry carries two named ratifiers"]}


def _drill_shift_declared_or_derived_never_random():
    refusals = []
    try:
        dshiftgate.shift_study("xr", DATES,
                               detection_mode="standard")
        refusals.append(None)
    except dshiftgate.DshiftError as exc:
        refusals.append(str(exc))
    try:
        dshiftgate.shift_study("xr", DATES, shift_days=True,
                               detection_mode="standard")
        refusals.append(None)
    except dshiftgate.DshiftError as exc:
        refusals.append(str(exc))
    a = dshiftgate.shift_study("xr", DATES, study_key="study-0001",
                               detection_mode="standard")
    b = dshiftgate.shift_study("xr", DATES, study_key="study-0001",
                               detection_mode="standard")
    good = all(refusals) and a["shift_days"] == b["shift_days"]
    return {"name": "shift-is-declared-or-derived-never-random",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "plan": a, "refusals": refusals,
            "evidence": [
                "no declared shift and no study key refuses — "
                "the rail never invents a shift",
                "a derived shift is byte-identical on re-run — "
                "randomizes_shifts is False"]}


def _drill_intervals_preserved_check_is_proof():
    plan = dshiftgate.shift_study("xr", DATES, shift_days=40,
                                  detection_mode="standard")
    good = (plan["interval_check"] is True
            and plan["shifted"]["acquisition_day"] == 140
            and plan["shifted"]["presentation_day"] == 143)
    return {"name": "intervals-preserved-exactly-check-is-proof",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "plan": plan,
            "evidence": [
                "acquisition 100 and presentation 103 both move "
                "to 140 and 143 — a 3-day interval stays a "
                "3-day interval",
                "interval_check is a computed proof, not a "
                "comment"]}


def _drill_detection_modes_state_trade_offs():
    std = dshiftgate.shift_study("xr", DATES, shift_days=10,
                                 detection_mode="standard")
    flg = dshiftgate.shift_study("xr", DATES, shift_days=10,
                                 detection_mode="flagged")
    refusals = []
    try:
        dshiftgate.get_mode("ghost-mode")
        refusals.append(None)
    except dshiftgate.DshiftError as exc:
        refusals.append(str(exc))
    good = (std["covers_all_frames"] is True
            and flg["covers_all_frames"] is False
            and "NOT masked" in flg["note"]
            and all(refusals))
    return {"name": "detection-modes-state-trade-offs-never-silent",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "standard": std, "flagged": flg,
            "refusals": refusals,
            "evidence": [
                "standard covers every frame; flagged states "
                "text missed by the first check is NOT masked "
                "— the trade-off is data, never a footnote",
                "an unknown mode refuses naming candidates"]}


def _drill_verify_four_eyes():
    refusals = []
    try:
        dshiftgate.verify_shift("xr", DATES, shift_days=10,
                                detection_mode="standard",
                                reporter="dsh-sade",
                                auditor="dsh-sade")
        refusals.append(None)
    except dshiftgate.DshiftError as exc:
        refusals.append(str(exc))
    v = dshiftgate.verify_shift("xr", DATES, shift_days=10,
                                detection_mode="standard",
                                reporter="dsh-sade",
                                auditor="dsh-tunde")
    good = (all(refusals) and v["overridden"] is False
            and v["interval_check"] is True)
    return {"name": "verify-four-eyes-overridden-never",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "plan": v, "refusals": refusals,
            "evidence": [
                "self-audit refuses — four eyes, not two",
                "overridden is always False — a verification "
                "is an audit, never an edit"]}


def _drill_live_scanner_feed_unverified():
    refusals = []
    try:
        dshiftgate.shift_study("xr", "live-feed", shift_days=10,
                               detection_mode="standard")
        refusals.append(None)
    except dshiftgate.DshiftError as exc:
        refusals.append(str(exc))
    live_status = "live-scanner-feed-unverified"
    good = all(refusals) and live_status == "live-scanner-feed-unverified"
    return {"name": "live-scanner-feed-unverified",
            "fate": "amber" if good else "red",
            "severity": "amber" if good else "red",
            "live_status": live_status, "refusals": refusals,
            "evidence": [
                "AMBER: live scanner-feed connectivity is "
                "stated unverified until an operator pins it "
                "four-eyes — the rail computes against "
                "DECLARED dates and says so; never faked green"]}


def _drill_adoption_real_dicomport_dateshift_report():
    rep = dicomport.dateshift_report()
    direct = dicomport.dateshift_report()
    good = (rep == direct
            and rep["engine"] == "dshiftgate:" + dshiftgate.VERSION
            and rep["commits"] == 0
            and len(rep["modalities"]) == 3
            and rep["sample_plan"]["interval_check"] is True)
    return {"name": "adoption-real-dicomport-dateshift-report",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "engine": rep["engine"], "report": rep,
            "evidence": [
                "dicomport dateshift_report computes THROUGH "
                "dshiftgate@%s at call time — byte-identical on "
                "recompute" % dshiftgate.VERSION,
                "commits stay 0 — the port matches capability; "
                "the rail names the shift; computed, never "
                "replayed"]}


def _drill_census():
    c = dshiftgate.census()
    good = (c["version"] == "1.0.0" and c["modality_count"] == 3
            and len(c["detection_modes"]) == 3
            and all(v is False for v in c["posture"].values())
            and len(c["posture"]) == 7
            and c["adopters"] == ["packages/dicomport"]
            and c["adopted_from_birth"] == "wave 64 (ADR-0128)")
    return {"name": "census",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "version": c["version"], "modalities": c["modalities"],
            "modality_count": c["modality_count"],
            "detection_modes": c["detection_modes"],
            "posture": c["posture"], "adopters": c["adopters"],
            "adopter_count": c["adopter_count"],
            "adopted_from_birth": c["adopted_from_birth"],
            "scope": c["scope"],
            "evidence": [
                "posture 7 × false — rewrites-intervals/"
                "randomizes-shifts/drops-dates-silently/masks-"
                "without-declared-mode/claims-ocr-accuracy/"
                "verifies-without-four-eyes/sells-image-metadata",
                "modalities %d, modes %s; adopters: %s"
                % (c["modality_count"], c["detection_modes"],
                   c["adopters"])]}


def run_demo() -> dict:
    body = {
        "demo": DEMO_VERSION,
        "generated_at": CLOCK,
        "mechanism": MECHANISM,
        "adapter": dshiftgate.census(),
        "source": {"truth": TRUTH},
        "drills": [
            _drill_modalities_closed_four_eyes(),
            _drill_shift_declared_or_derived_never_random(),
            _drill_intervals_preserved_check_is_proof(),
            _drill_detection_modes_state_trade_offs(),
            _drill_verify_four_eyes(),
            _drill_live_scanner_feed_unverified(),
            _drill_adoption_real_dicomport_dateshift_report(),
            _drill_census(),
        ],
        "doctrine": [
            "a date shift that changes between runs is a "
            "privacy tool with amnesia (ADR-0128)",
            "the shift is declared or derived per study key — "
            "never random, never zero",
            "every date moves by the same shift — intervals "
            "are preserved with a computed proof",
            "a detection mode's trade-off is stated as data — "
            "missed text in flagged mode is NOT masked, said "
            "out loud",
            "live scanner feeds are stated unverified — never "
            "a silent fallback",
            "a seam unadopted by its own estate is decoration "
            "— dicomport's dateshift-report computes through "
            "this rail from the rail's demo wave",
        ],
        "self_integrity": {"contract": "compact"},
    }
    return _stamp(body)


def main() -> None:
    body = run_demo()
    payloadio.write_text(OUT, json.dumps(body, sort_keys=True,
                                         separators=(",", ":")))
    print("dshiftproof: %d drills, adapter %s, sha %s -> %s"
          % (len(body["drills"]), body["adapter"]["package"],
             body["sha256"][:12], OUT))


if __name__ == "__main__":
    main()
