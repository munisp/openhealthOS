"""SchemaProof demo (ADR-0130): schemagate's schema-scan to
approved-map rail. An agentic schema scan that maps what no
human approved is an agent with a pen and no signature — field
sources are four-eyes closed data, a scan PROPOSES a mapping
as DRAFT data (it never applies), a named human approves per
field, a map with unapproved fields REFUSES to apply and names
them, and applying a ratified map touches ONLY approved fields
— every column the map does not cover passes through NAMED.
Live schema crawls are stated unverified.

Eight drills:
1. field-sources-are-closed-four-eyes-data
2. scan-proposes-draft-never-applies
3. approval-names-unapproved-never-silent
4. apply-refuses-with-unapproved-naming-them
5. apply-maps-only-approved-passthrough-named
6. live-schema-crawl-unverified (amber)
7. adoption-real-datasetforge-schema-map-report
8. census
"""

import copy
import hashlib
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "payloadio"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "schemagate"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "datasetforge"))

import payloadio  # noqa: E402
import schemagate  # noqa: E402
import datasetforge  # noqa: E402

DEMO_VERSION = "schemaproof-demo@1.0.0"
CLOCK = "2026-12-31T00:00:00Z"
OUT = os.path.join(os.path.dirname(__file__), "..", "..", "apps",
                   "pwa", "schemaproof.json")

MECHANISM = {
    "name": "schemagate-schema-scan-to-approved-map",
    "port": "packages/schemagate",
    "engine": "stdlib-exact — deterministic DRAFT proposals; "
              "field sources are four-eyes closed data",
    "pattern": "a scan proposes, a named human approves, an "
               "unapproved column is named and the map refuses "
               "to apply",
    "adopted_by": "datasetforge schema-map-report — first site, "
                  "from the rail's demo wave",
}

TRUTH = {
    "drill_names": [
        "field-sources-are-closed-four-eyes-data",
        "scan-proposes-draft-never-applies",
        "approval-names-unapproved-never-silent",
        "apply-refuses-with-unapproved-naming-them",
        "apply-maps-only-approved-passthrough-named",
        "live-schema-crawl-unverified",
        "adoption-real-datasetforge-schema-map-report",
        "census",
    ],
    "severities": ["green", "green", "green", "green", "green",
                   "amber", "green", "green"],
}

COLS = ["patient_id", "encounter_day", "diagnosis_code",
        "discharge_day", "free_text_note"]


def _stamp(body):
    body["sha256"] = hashlib.sha256(json.dumps(
        body, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    return body


def _drill_sources_closed_four_eyes():
    refusals = []
    try:
        schemagate.get_source("ghost-source")
        refusals.append(None)
    except schemagate.SchemaError as exc:
        refusals.append(str(exc))
    ghost = copy.deepcopy(schemagate.FIELD_SOURCES)
    ghost["ghost-source"] = {"name": "g", "target_fields": ("x",),
                             "ratified_by": ("one",)}
    try:
        schemagate.get_source("ghost-source", ghost)
        refusals.append(None)
    except schemagate.SchemaError as exc:
        refusals.append(str(exc))
    good = (all(refusals)
            and all(len(e["ratified_by"]) >= 2
                    for e in schemagate.FIELD_SOURCES.values()))
    return {"name": "field-sources-are-closed-four-eyes-data",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "sources": sorted(schemagate.FIELD_SOURCES),
            "refusals": refusals,
            "evidence": [
                "an unknown source refuses naming candidates — "
                "absence is not a value",
                "an unratified source refuses; every live entry "
                "carries two named ratifiers"]}


def _drill_scan_proposes_draft_never_applies():
    s = schemagate.scan_schema("clarity-extract", COLS)
    refusals = []
    for bad in ([], "the header", True):
        try:
            schemagate.scan_schema("clarity-extract", bad)
            refusals.append(None)
        except schemagate.SchemaError as exc:
            refusals.append(str(exc))
    good = (all(refusals) and s["status"] == "DRAFT"
            and s["applied"] is False
            and s["proposed_count"] == 4
            and s["unmapped_count"] == 1)
    return {"name": "scan-proposes-draft-never-applies",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "scan": s, "refusals": refusals,
            "evidence": [
                "4 columns proposed against the ratified target "
                "fields; free_text_note is NAMED unmapped — "
                "invents_columns is False",
                "a scan is DRAFT data — applied is False, "
                "always"]}


def _drill_approval_names_unapproved():
    s = schemagate.scan_schema("clarity-extract", COLS)
    m = schemagate.approve_map(
        s, approvals=["patient_id", "encounter_day",
                      "diagnosis_code", "free_text_note"],
        by="sch-sade")
    refusals = []
    try:
        schemagate.approve_map(s, approvals=["ghost_col"],
                               by="sch-sade")
        refusals.append(None)
    except schemagate.SchemaError as exc:
        refusals.append(str(exc))
    good = (all(refusals) and m["unapproved"] == ["discharge_day"]
            and "discharge_day" not in m["mapping"])
    return {"name": "approval-names-unapproved-never-silent",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "map": m, "refusals": refusals,
            "evidence": [
                "discharge_day is NAMED unapproved and absent "
                "from the mapping — maps_unapproved_fields is "
                "False",
                "approving a column the scan never observed "
                "refuses naming it"]}


def _drill_apply_refuses_with_unapproved():
    s = schemagate.scan_schema("clarity-extract", COLS)
    m = schemagate.approve_map(
        s, approvals=["patient_id", "encounter_day"],
        by="sch-sade")
    refusals = []
    try:
        schemagate.apply_map(m, {"patient_id": "P1"})
        refusals.append(None)
    except schemagate.SchemaError as exc:
        refusals.append(str(exc))
    good = (all(refusals) and "UNAPPROVED" in refusals[0]
            and "diagnosis_code" in refusals[0])
    return {"name": "apply-refuses-with-unapproved-naming-them",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "refusals": refusals,
            "evidence": [
                "a map carrying unapproved columns refuses to "
                "apply and names every one of them — an agent "
                "with a pen and no signature signs nothing"]}


def _drill_apply_maps_only_approved():
    s = schemagate.scan_schema("clarity-extract", COLS)
    m = schemagate.approve_map(s, approvals=COLS, by="sch-sade")
    out = schemagate.apply_map(
        m, {"patient_id": "P1", "encounter_day": 100,
            "diagnosis_code": "O80", "discharge_day": 102,
            "free_text_note": "doing well"})
    good = (out["mapped"]["diagnosis_code"] == "O80"
            and "free_text_note" not in out["mapped"]
            and out["passthrough_named"] == ["free_text_note"])
    return {"name": "apply-maps-only-approved-passthrough-named",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "applied": out,
            "evidence": [
                "only approved fields map — diagnosis_code "
                "lands as O80",
                "free_text_note was never mapped, so it passes "
                "through NAMED — drops_columns_silently is "
                "False"]}


def _drill_live_schema_crawl_unverified():
    refusals = []
    try:
        schemagate.scan_schema("clarity-extract", "live-crawl")
        refusals.append(None)
    except schemagate.SchemaError as exc:
        refusals.append(str(exc))
    live_status = "live-schema-crawl-unverified"
    good = all(refusals) and live_status == "live-schema-crawl-unverified"
    return {"name": "live-schema-crawl-unverified",
            "fate": "amber" if good else "red",
            "severity": "amber" if good else "red",
            "live_status": live_status, "refusals": refusals,
            "evidence": [
                "AMBER: live schema-crawl connectivity is "
                "stated unverified until an operator pins it "
                "four-eyes — the rail scans DECLARED columns "
                "and says so; never faked green"]}


def _drill_adoption_real_datasetforge_schema_map_report():
    rep = datasetforge.schema_map_report()
    direct = datasetforge.schema_map_report()
    good = (rep == direct
            and rep["engine"] == "schemagate:" + schemagate.VERSION
            and rep["commits"] == 0
            and len(rep["sources"]) == 3
            and rep["sample_applied"]["passthrough_named"]
            == ["free_text_note"])
    return {"name": "adoption-real-datasetforge-schema-map-report",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "engine": rep["engine"], "report": rep,
            "evidence": [
                "datasetforge schema_map_report computes THROUGH "
                "schemagate@%s at call time — byte-identical on "
                "recompute" % schemagate.VERSION,
                "commits stay 0 — the rail names the unapproved; "
                "computed, never replayed"]}


def _drill_census():
    c = schemagate.census()
    good = (c["version"] == "1.0.0" and c["source_count"] == 3
            and all(v is False for v in c["posture"].values())
            and len(c["posture"]) == 7
            and c["adopters"] == ["packages/datasetforge"]
            and c["adopted_from_birth"] == "wave 66 (ADR-0130)")
    return {"name": "census",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "version": c["version"], "sources": c["sources"],
            "source_count": c["source_count"],
            "posture": c["posture"], "adopters": c["adopters"],
            "adopter_count": c["adopter_count"],
            "adopted_from_birth": c["adopted_from_birth"],
            "scope": c["scope"],
            "evidence": [
                "posture 7 × false — maps-unapproved-fields/"
                "invents-columns/drops-columns-silently/"
                "rewrites-values/crawls-live-schemas-without-"
                "operator/auto-graduates-maps/sells-schemas",
                "sources %d; adopters: %s"
                % (c["source_count"], c["adopters"])]}


def run_demo() -> dict:
    body = {
        "demo": DEMO_VERSION,
        "generated_at": CLOCK,
        "mechanism": MECHANISM,
        "adapter": schemagate.census(),
        "source": {"truth": TRUTH},
        "drills": [
            _drill_sources_closed_four_eyes(),
            _drill_scan_proposes_draft_never_applies(),
            _drill_approval_names_unapproved(),
            _drill_apply_refuses_with_unapproved(),
            _drill_apply_maps_only_approved(),
            _drill_live_schema_crawl_unverified(),
            _drill_adoption_real_datasetforge_schema_map_report(),
            _drill_census(),
        ],
        "doctrine": [
            "an agentic scan that maps what no human approved "
            "is an agent with a pen and no signature "
            "(ADR-0130)",
            "a scan proposes — DRAFT data, never applied",
            "unapproved columns are NAMED — a map that carries "
            "them refuses to apply",
            "only approved fields map; every column outside "
            "the map passes through NAMED — never dropped "
            "silently",
            "live schema crawls are stated unverified — never "
            "a silent fallback",
            "a seam unadopted by its own estate is decoration "
            "— datasetforge's schema-map-report computes "
            "through this rail from the rail's demo wave",
        ],
        "self_integrity": {"contract": "compact"},
    }
    return _stamp(body)


def main() -> None:
    body = run_demo()
    payloadio.write_text(OUT, json.dumps(body, sort_keys=True,
                                         separators=(",", ":")))
    print("schemaproof: %d drills, adapter %s, sha %s -> %s"
          % (len(body["drills"]), body["adapter"]["package"],
             body["sha256"][:12], OUT))


if __name__ == "__main__":
    main()
