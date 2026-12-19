"""UCProof demo (ADR-0118): uccatalog's external Unity Catalog seam.
A table nobody can name is a dataset nobody governs — but the catalog
server is an EXTERNAL service: never vendored, never embedded, never a
dependency. The seam registers the lakehouse's medallion assets as
four-eyes closed data, computes DRAFT registration plans against a
pinned canned server, and states live-catalog-unverified until an
operator pins a deployment endpoint four-eyes. Server absent is a
stated refusal, never a silent fallback.

Eight drills:
1. registry-is-closed-four-eyes-data — an unknown asset refuses naming
   candidates; an unratified entry refuses; every entry carries two
   named ratifiers; propose returns a DRAFT that never applies;
   self-ratification refuses — four eyes, not two.
2. qualified-name-is-a-contract — catalog.schema.asset, exactly three
   parts; bools and prose refuse; an unknown catalog refuses naming
   candidates.
3. server-absent-is-a-stated-refusal — the live adapter refuses
   live-catalog-unverified; the seam never silently falls back and
   never embeds the server.
4. draft-only-never-commits — commit=True refuses; the canned plan is
   a DRAFT, byte-identical on recompute, digested as data.
5. verify-registration-four-eyes-drift-named — agreement is recorded,
   drift ESCALATES naming the delta; overridden is always False;
   self-audit refuses.
6. live-catalog-unverified (amber) — the Unity Catalog server's live
   behaviour is stated unverified; the estate never fakes a green.
7. adoption-real-lakehouse-catalog-manifest — lakehouse@1.1.0's
   catalog_manifest computes THROUGH uccatalog at call time,
   byte-identical on recompute; commits stay 0.
8. census — the seam reports registry, adapters, posture and adopters
   as computed data; scope is stated.
"""

import copy
import hashlib
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "payloadio"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "uccatalog"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "lakehouse"))

import payloadio  # noqa: E402
import uccatalog  # noqa: E402
import lakehouse  # noqa: E402

DEMO_VERSION = "ucproof-demo@1.0.0"
CLOCK = "2026-12-10T00:00:00Z"
OUT = os.path.join(
    os.path.dirname(__file__), "..", "..", "apps", "pwa",
    "ucproof.json"
)

MECHANISM = {
    "name": "uccatalog-external-catalog-seam",
    "port": "packages/uccatalog",
    "engine": "stdlib-exact — deterministic DRAFT plans; the server "
              "is external, never vendored",
    "pattern": "the seam registers the lakehouse's assets as four-eyes "
               "closed data and verifies registration naming the "
               "delta; it never vends credentials, never mutates "
               "schemas, never silently falls back",
    "adopted_by": "lakehouse@1.1.0 catalog-manifest — first site, "
                  "from the rail's demo wave",
}

TRUTH = {
    "drill_names": [
        "registry-is-closed-four-eyes-data",
        "qualified-name-is-a-contract",
        "server-absent-is-a-stated-refusal",
        "draft-only-never-commits",
        "verify-registration-four-eyes-drift-named",
        "live-catalog-unverified",
        "adoption-real-lakehouse-catalog-manifest",
        "census",
    ],
    "severities": ["green", "green", "green", "green", "green",
                   "amber", "green", "green"],
}

FIXTURE_ASSET = "lake.bronze.events"


def _stamp(body):
    body["sha256"] = hashlib.sha256(json.dumps(
        body, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    return body


def _drill_registry_closed_four_eyes():
    refusals = []
    try:
        uccatalog.get_asset("lake.silver.ghost")
        refusals.append(None)
    except uccatalog.UCCatalogError as exc:
        refusals.append(str(exc))
    ghost = copy.deepcopy(uccatalog.ASSETS)
    ghost["lake.gold.ghost"] = {"kind": "table", "layer": "gold",
                                "owner": "x", "comment": "y",
                                "ratified_by": ("one",)}
    try:
        uccatalog.get_asset("lake.gold.ghost", ghost)
        refusals.append(None)
    except uccatalog.UCCatalogError as exc:
        refusals.append(str(exc))
    registry = copy.deepcopy(uccatalog.ASSETS)
    draft = uccatalog.propose_asset(
        "lake.gold.dhis2_export",
        {"kind": "table", "layer": "gold",
         "owner": "packages/lakehouse", "comment": "DHIS2 bridge"},
        proposer="data-amina", registry=registry)
    applies_never = ("lake.gold.dhis2_export" not in registry
                     and draft["draft"] is True)
    try:
        uccatalog.ratify_asset(draft, ratifier="data-amina",
                               registry=registry)
        refusals.append(None)
    except uccatalog.UCCatalogError as exc:
        refusals.append(str(exc))
    good = (all(refusals)
            and applies_never
            and all(len(e["ratified_by"]) >= 2
                    for e in uccatalog.ASSETS.values())
            and "absence is not a value" in refusals[0]
            and "four eyes" in refusals[1]
            and "four eyes" in refusals[2])
    return {
        "name": "registry-is-closed-four-eyes-data",
        "fate": "green" if good else "red",
        "severity": "green" if good else "red",
        "assets": sorted(uccatalog.ASSETS),
        "refusals": refusals,
        "draft_never_applies": applies_never,
        "evidence": [
            "an unknown asset refuses naming candidates — absence is "
            "not a value",
            "an unratified entry refuses — every live entry carries "
            "two named ratifiers",
            "propose returns a DRAFT that never applies; "
            "self-ratification refuses — four eyes, not two",
        ],
    }


def _drill_qualified_name_is_a_contract():
    refusals = []
    for bad in (True, "lake.silver", "vault.bronze.events", ""):
        try:
            uccatalog.assert_qualified_name(bad)
            refusals.append(None)
        except uccatalog.UCCatalogError as exc:
            refusals.append(str(exc))
    good = (all(refusals)
            and uccatalog.assert_qualified_name(FIXTURE_ASSET)
            == FIXTURE_ASSET
            and "absence is not a value" in refusals[2])
    return {
        "name": "qualified-name-is-a-contract",
        "fate": "green" if good else "red",
        "severity": "green" if good else "red",
        "refusals": refusals,
        "evidence": [
            "a bool is not a name; a two-part name is an assumption — "
            "refused",
            "an unknown catalog refuses naming candidates — absence "
            "is not a value",
            "the pinned fixture name %s computes" % FIXTURE_ASSET,
        ],
    }


def _drill_server_absent_is_a_stated_refusal():
    refusals = []
    try:
        uccatalog.register_asset(FIXTURE_ASSET,
                                 adapter=uccatalog.ADAPTER_LIVE)
        refusals.append(None)
    except uccatalog.UCCatalogError as exc:
        refusals.append(str(exc))
    try:
        uccatalog.register_asset(FIXTURE_ASSET, adapter="magic")
        refusals.append(None)
    except uccatalog.UCCatalogError as exc:
        refusals.append(str(exc))
    good = (all(refusals)
            and "live-catalog-unverified" in refusals[0]
            and uccatalog.POSTURE["embeds_server"] is False)
    return {
        "name": "server-absent-is-a-stated-refusal",
        "fate": "green" if good else "red",
        "severity": "green" if good else "red",
        "refusals": refusals,
        "evidence": [
            "the live adapter refuses live-catalog-unverified — a "
            "server nobody pinned is a catalog nobody governs",
            "server absent is a stated refusal, never a silent "
            "fallback",
            "the seam never embeds the server — posture pins "
            "embeds_server False",
        ],
    }


def _drill_draft_only_never_commits():
    refusals = []
    try:
        uccatalog.register_asset(FIXTURE_ASSET, commit=True)
        refusals.append(None)
    except uccatalog.UCCatalogError as exc:
        refusals.append(str(exc))
    a = uccatalog.register_asset(FIXTURE_ASSET)
    b = uccatalog.register_asset(FIXTURE_ASSET)
    good = (all(refusals) and a == b and a["draft"] is True
            and a["operation"] == "create-if-absent"
            and len(a["plan_sha256"]) == 64)
    return {
        "name": "draft-only-never-commits",
        "fate": "green" if good else "red",
        "severity": "green" if good else "red",
        "plan": a,
        "refusals": refusals,
        "evidence": [
            "commit=True refuses — a plan that writes is a mutation, "
            "and mutations are four-eyes operational acts",
            "the canned plan is a DRAFT, digested as data, "
            "byte-identical on recompute",
        ],
    }


def _drill_verify_registration_four_eyes():
    plan = uccatalog.register_asset("lake.gold.aggregates")
    agree = uccatalog.verify_registration(
        "lake.gold.aggregates", plan,
        registrar="data-amina", auditor="eng-tobi")
    tampered = dict(plan)
    tampered["plan_sha256"] = "0" * 64
    drift = uccatalog.verify_registration(
        "lake.gold.aggregates", tampered,
        registrar="data-amina", auditor="eng-tobi")
    refusals = []
    try:
        uccatalog.verify_registration(
            "lake.gold.aggregates", plan,
            registrar="data-amina", auditor="data-amina")
        refusals.append(None)
    except uccatalog.UCCatalogError as exc:
        refusals.append(str(exc))
    good = (agree["agrees"] is True and agree["escalated"] is False
            and drift["agrees"] is False and drift["escalated"] is True
            and drift["delta"]["expected_sha256"] == "0" * 64
            and drift["overridden"] is False
            and agree["overridden"] is False
            and all(refusals))
    return {
        "name": "verify-registration-four-eyes-drift-named",
        "fate": "green" if good else "red",
        "severity": "green" if good else "red",
        "agree": agree,
        "drift": drift,
        "refusals": refusals,
        "evidence": [
            "agreement recorded, not escalated; drift escalates naming "
            "expected vs recomputed digests — overridden stays False "
            "in both",
            "self-audit refuses: the registrar never verifies their "
            "own registration — four eyes, not two",
        ],
    }


def _drill_live_catalog_unverified():
    c = uccatalog.census()
    good = (c["live_status"] == "live-catalog-unverified"
            and c["adapter_declared"] == uccatalog.ADAPTER_CANNED
            and uccatalog.ADAPTER_LIVE in c["adapters"])
    return {
        "name": "live-catalog-unverified",
        "fate": "amber" if good else "red",
        "severity": "amber" if good else "red",
        "live_status": c["live_status"],
        "adapters": c["adapters"],
        "evidence": [
            "AMBER: the Unity Catalog server's live behaviour is "
            "stated unverified — until an operator pins a deployment "
            "endpoint sha four-eyes, the seam computes against the "
            "pinned canned server and says so",
            "never faked green; a future live endpoint lands only "
            "through a four-eyes registration wave",
        ],
    }


def _drill_adoption_real_lakehouse_catalog_manifest():
    manifest = lakehouse.catalog_manifest()
    direct = lakehouse.catalog_manifest()
    good = (manifest == direct
            and lakehouse.__version__ == "1.1.0"
            and manifest["engine"] == "uccatalog:" + uccatalog.VERSION
            and manifest["commits"] == 0
            and len(manifest["plans"]) == 4
            and all(p["draft"] for p in manifest["plans"]))
    return {
        "name": "adoption-real-lakehouse-catalog-manifest",
        "fate": "green" if good else "red",
        "severity": "green" if good else "red",
        "engine": manifest["engine"],
        "plan_count": len(manifest["plans"]),
        "commits": manifest["commits"],
        "evidence": [
            "lakehouse@%s catalog_manifest computes THROUGH "
            "uccatalog@%s at call time — byte-identical on recompute"
            % (lakehouse.__version__, uccatalog.VERSION),
            "four DRAFT plans (bronze/silver/gold/sketch-rollups), "
            "commits stay 0 — the pipeline writes data; the catalog "
            "names it; computed, never replayed",
        ],
    }


def _drill_census():
    c = uccatalog.census()
    good = (c["version"] == "1.0.0"
            and c["assets"] == ["lake.bronze.events",
                                "lake.gold.aggregates",
                                "lake.gold.sketch_rollups",
                                "lake.silver.records"]
            and c["asset_count"] == 4
            and all(v is False for v in c["posture"].values())
            and len(c["posture"]) == 7
            and c["adopters"] == ["packages/lakehouse"]
            and c["adopter_count"] == 1
            and c["adopted_from_birth"] == "wave 54 (ADR-0118)")
    return {
        "name": "census",
        "fate": "green" if good else "red",
        "severity": "green" if good else "red",
        "version": c["version"],
        "catalogs": c["catalogs"],
        "assets": c["assets"],
        "asset_count": c["asset_count"],
        "posture": c["posture"],
        "adopters": c["adopters"],
        "adopter_count": c["adopter_count"],
        "adopted_from_birth": c["adopted_from_birth"],
        "scope": c["scope"],
        "evidence": [
            "posture 7 × false — vends-credentials/holds-credentials/"
            "registers-without-four-eyes/mutates-schemas/executes-"
            "queries/discovers-silently/embeds-server",
            "registry %d assets as four-eyes data; adopters: %s"
            % (c["asset_count"], c["adopters"]),
            "scope: %s" % c["scope"][:96],
        ],
    }


def run_demo() -> dict:
    body = {
        "demo": DEMO_VERSION,
        "generated_at": CLOCK,
        "mechanism": MECHANISM,
        "adapter": uccatalog.census(),
        "source": {"truth": TRUTH},
        "drills": [
            _drill_registry_closed_four_eyes(),
            _drill_qualified_name_is_a_contract(),
            _drill_server_absent_is_a_stated_refusal(),
            _drill_draft_only_never_commits(),
            _drill_verify_registration_four_eyes(),
            _drill_live_catalog_unverified(),
            _drill_adoption_real_lakehouse_catalog_manifest(),
            _drill_census(),
        ],
        "doctrine": [
            "a table nobody can name is a dataset nobody governs — "
            "the lakehouse writes the data; the catalog names it "
            "(ADR-0118)",
            "the server is external — never vendored, never embedded, "
            "never a dependency (ADR-0005)",
            "the registry is four-eyes closed data — an unratified "
            "asset never plans; self-ratification refuses",
            "registration plans are DRAFT — commit refuses; a plan "
            "that writes is a mutation",
            "server absent is a stated refusal, never a silent "
            "fallback — live-catalog-unverified until an operator "
            "pins an endpoint four-eyes",
            "a seam unadopted by its own estate is decoration — "
            "lakehouse@1.1.0's catalog-manifest computes through this "
            "seam from the rail's demo wave",
        ],
        "self_integrity": {"contract": "compact"},
    }
    return _stamp(body)


def main() -> None:
    body = run_demo()
    payloadio.write_text(OUT, json.dumps(body, sort_keys=True,
                                         separators=(",", ":")))
    print("ucproof: %d drills, adapter %s, sha %s -> %s"
          % (len(body["drills"]), body["adapter"]["package"],
             body["sha256"][:12], OUT))


if __name__ == "__main__":
    main()
