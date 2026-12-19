"""uccatalog — external Unity Catalog seam (ADR-0118).

A table nobody can name is a dataset nobody governs. The estate's
lakehouse (bronze/silver/gold, packages/lakehouse) writes the data;
Unity Catalog (LF AI & Data, Apache-2.0) is the governed front door
that names it. But the catalog server is an EXTERNAL service — it is
never vendored, never embedded, never a compile dependency
(ADR-0005). This seam registers the estate's lakehouse assets as
four-eyes closed data, computes DRAFT registration plans against a
pinned canned server, and states live-catalog-unverified until an
operator pins a deployment endpoint four-eyes. Server absent is a
stated refusal, never a silent fallback.

Doctrine:
    - the server is external — embed nothing, vend nothing
    - the registry is four-eyes closed data — an unratified asset
      never plans
    - registration plans are DRAFT — commit=True refuses
    - the seam never holds storage credentials, never vends them
    - the seam never mutates schemas and never executes queries
    - verification is four-eyes — drift escalates naming the delta;
      overridden is always False
    - absence is not a value — unknown assets/catalogs refuse naming
      candidates

ADOPTERS records the estate packages that compute through this seam.
"""

import hashlib
import json

__version__ = "1.0.0"
VERSION = "uccatalog@1.0.0"


class UCCatalogError(Exception):
    """A stated refusal — never a silent fallback."""


ADAPTER_CANNED = "stdlib-canned"
ADAPTER_LIVE = "uccatalog-live"

# The estate's lakehouse assets, four-eyes ratified (ADR-0118). An
# entry here is data: kind, medallion layer, owning pipeline, and the
# two named ratifiers. An unratified asset never plans.
ASSETS = {
    "lake.bronze.events": {
        "kind": "table",
        "layer": "bronze",
        "owner": "packages/lakehouse",
        "comment": "append-only raw sync events, partitioned by day",
        "ratified_by": ("data-amina", "eng-tobi"),
    },
    "lake.silver.records": {
        "kind": "table",
        "layer": "silver",
        "owner": "packages/lakehouse",
        "comment": "canonical per-entity records — free text enters "
                   "only through a de-id scrubber (ADR-0065)",
        "ratified_by": ("data-amina", "eng-tobi"),
    },
    "lake.gold.aggregates": {
        "kind": "table",
        "layer": "gold",
        "owner": "packages/lakehouse",
        "comment": "decision-ready aggregates — dashboards, DHIS2",
        "ratified_by": ("data-amina", "eng-tobi"),
    },
    "lake.gold.sketch_rollups": {
        "kind": "table",
        "layer": "gold",
        "owner": "packages/lakehouse",
        "comment": "mergeable approximate-distinct rollups "
                   "(sketchport, ADR-0090)",
        "ratified_by": ("data-amina", "eng-tobi"),
    },
}

# Every registered asset sits under a catalog the deployment named.
CATALOGS = ("lake",)

POSTURE = {
    "vends_credentials": False,
    "holds_storage_credentials": False,
    "registers_without_four_eyes": False,
    "mutates_schemas": False,
    "executes_queries": False,
    "discovers_silently": False,
    "embeds_server": False,
}

ADOPTERS = ("packages/lakehouse",)
ADOPTED_FROM_BIRTH = "wave 54 (ADR-0118)"
ADOPTION_SCOPE = (
    "census scope stated: adopters are the estate's lakehouse data-"
    "plane packages that register assets through uccatalog; the "
    "external Unity Catalog server itself is out of scope — stated "
    "live-catalog-unverified until an operator pins a deployment "
    "endpoint four-eyes")


def _refuse(msg: str) -> None:
    raise UCCatalogError(msg)


def assert_qualified_name(name) -> str:
    """catalog.schema.asset — exactly three dotted parts.

    A bool is not a name; prose is not a name; a two-part name is an
    assumption, and assumptions are refused. Absence is not a value.
    """
    if isinstance(name, bool) or not isinstance(name, str):
        _refuse("a catalog asset name is a string, not a bool/prose")
    if not name or not name.strip():
        _refuse("an empty asset name is not an asset — absence is "
                "not a value")
    parts = name.split(".")
    if len(parts) != 3 or not all(parts):
        _refuse("an asset name is catalog.schema.asset — exactly "
                "three parts; got %r" % (name,))
    if parts[0] not in CATALOGS:
        _refuse("unknown catalog %r — absence is not a value; "
                "candidates: %s" % (parts[0], ", ".join(CATALOGS)))
    return name


def get_asset(name, registry=ASSETS) -> dict:
    name = assert_qualified_name(name)
    entry = registry.get(name)
    if entry is None:
        _refuse("unregistered asset %r — absence is not a value; "
                "candidates: %s" % (name, ", ".join(sorted(registry))))
    if len(entry.get("ratified_by") or ()) < 2:
        _refuse("asset %r is unratified — four eyes, not two" % (name,))
    return {"name": name, **entry, "ratified_by":
            tuple(entry["ratified_by"])}


def propose_asset(name, entry, *, proposer, registry=None) -> dict:
    """A proposed asset is a DRAFT — it never applies itself."""
    assert_qualified_name(name)
    if registry is None:
        registry = ASSETS
    if name in registry:
        _refuse("asset %r already registered — a duplicate is not a "
                "proposal" % (name,))
    if not isinstance(proposer, str) or not proposer.strip():
        _refuse("a proposal without a named proposer is gossip — "
                "absence is not a value")
    missing = [k for k in ("kind", "layer", "owner", "comment")
               if k not in entry]
    if missing:
        _refuse("asset entry missing %s — absence is not a value"
                % (missing,))
    if entry.get("kind") not in ("table", "volume", "function",
                                 "model"):
        _refuse("unknown asset kind %r — absence is not a value"
                % (entry.get("kind"),))
    return {"name": name, "draft": True, "proposed_by": proposer,
            "entry": dict(entry), "applies": False}


def ratify_asset(proposal, *, ratifier, registry=None) -> dict:
    """Four eyes, not two: the proposer never ratifies their own."""
    if registry is None:
        registry = ASSETS
    if not proposal.get("draft"):
        _refuse("only a DRAFT proposal can be ratified — a live "
                "registry is never edited in place")
    if ratifier == proposal.get("proposed_by"):
        _refuse("self-ratification refused — four eyes, not two")
    name = proposal["name"]
    entry = dict(proposal["entry"])
    entry["ratified_by"] = (proposal["proposed_by"], ratifier)
    registry[name] = entry
    return {"name": name, **entry,
            "ratified_by": tuple(entry["ratified_by"])}


def register_asset(name, *, adapter=ADAPTER_CANNED, commit=False) -> dict:
    """Compute a DRAFT registration plan for a ratified asset.

    commit=True refuses: the plan is a DRAFT, never a write. The live
    adapter is stated live-catalog-unverified — a server nobody pinned
    is a catalog nobody governs, and absence is a refusal, never a
    silent fallback.
    """
    asset = get_asset(name)
    if commit:
        _refuse("commit refused — registration plans are DRAFT-only; "
                "a plan that writes is a mutation, and mutations are "
                "four-eyes operational acts, not computations")
    if adapter == ADAPTER_LIVE:
        _refuse("live-catalog-unverified: the Unity Catalog server is "
                "an external deployment — until an operator pins its "
                "endpoint sha four-eyes, its behaviour is stated "
                "unverified; never a silent fallback")
    if adapter != ADAPTER_CANNED:
        _refuse("unknown adapter %r — absence is not a value; "
                "candidates: %s, %s" % (adapter, ADAPTER_CANNED,
                                        ADAPTER_LIVE))
    plan = {
        "name": asset["name"],
        "kind": asset["kind"],
        "layer": asset["layer"],
        "owner": asset["owner"],
        "operation": "create-if-absent",
        "comment": asset["comment"],
        "ratified_by": list(asset["ratified_by"]),
        "adapter": ADAPTER_CANNED,
        "draft": True,
    }
    plan["plan_sha256"] = hashlib.sha256(json.dumps(
        plan, sort_keys=True, separators=(",", ":")).encode()
        ).hexdigest()
    return plan


def verify_registration(name, plan, *, registrar, auditor) -> dict:
    """Four-eyes verification: the registrar never audits their own.

    Agreement is recorded; drift ESCALATES naming the delta. The seam
    never overrides — overridden is always False.
    """
    asset = get_asset(name)
    if not isinstance(registrar, str) or not registrar.strip():
        _refuse("a verification without a named registrar is gossip")
    if not isinstance(auditor, str) or not auditor.strip():
        _refuse("a verification without a named auditor is gossip")
    if auditor == registrar:
        _refuse("self-audit refused — the registrar never verifies "
                "their own registration; four eyes, not two")
    if not isinstance(plan, dict) or not plan.get("plan_sha256"):
        _refuse("a plan without a digest is not a plan — absence is "
                "not a value")
    recomputed = register_asset(name)
    agrees = recomputed["plan_sha256"] == plan["plan_sha256"]
    delta = None if agrees else {
        "expected_sha256": plan["plan_sha256"],
        "recomputed_sha256": recomputed["plan_sha256"],
        "field_delta": sorted(set(recomputed) ^ set(plan) |
                              {k for k in recomputed
                               if plan.get(k) != recomputed.get(k)}),
    }
    return {
        "asset": asset["name"],
        "registrar": registrar,
        "auditor": auditor,
        "agrees": agrees,
        "escalated": not agrees,
        "delta": delta,
        "overridden": False,
    }


def census() -> dict:
    return {
        "package": "uccatalog",
        "version": __version__,
        "catalogs": sorted(CATALOGS),
        "assets": sorted(ASSETS),
        "asset_count": len(ASSETS),
        "adapters": [ADAPTER_LIVE, ADAPTER_CANNED],
        "adapter_declared": ADAPTER_CANNED,
        "live_status": "live-catalog-unverified",
        "posture": dict(POSTURE),
        "adopters": list(ADOPTERS),
        "adopter_count": len(ADOPTERS),
        "adopted_from_birth": ADOPTED_FROM_BIRTH,
        "scope": ADOPTION_SCOPE,
    }


__all__ = ["UCCatalogError", "VERSION", "ADAPTER_CANNED",
           "ADAPTER_LIVE", "ASSETS", "CATALOGS", "POSTURE", "ADOPTERS",
           "ADOPTED_FROM_BIRTH", "assert_qualified_name", "get_asset",
           "propose_asset", "ratify_asset", "register_asset",
           "verify_registration", "census"]
