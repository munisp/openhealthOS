"""AI adapter registry + PCCP (Pre-determined Change Control Plan)
(ADR-0114).

adaptgate is the estate's adapter registry and change-control gate for
the AI/ML adapter estate. It answers two questions as DATA:

1. Registry — which AI adapters exist, at which pinned versions, under
   which licences, with which refused dependencies and posture flags?
   The registry is closed data, and it is VERIFIED against the estate:
   verify_registry() imports each adapter package and compares every
   pinned attribute to the live module. A drifted pin names the drift.
2. PCCP — what changes to an AI adapter are pre-authorised, under what
   evidence, and what changes are prohibited forever? The PCCP is the
   pre-determined change control plan: allowed change classes carry
   their verification protocol; prohibited classes refuse with a named
   refusal; a proposed change is a DRAFT that never auto-applies — it
   lands through a wave, four-eyes, like every other change here.

Doctrines honoured:
- ADR-0114 / registry: the registry is closed data, never probed from
  the network, and census states scope — it covers the live-adapter AI
  packages (medgemma, mjepa, medsiglip). Integration adapters under
  packages/adapters (dhis2, openmrs, psp, ...) are transport clients,
  not AI adapters, and are OUT of scope; the scope string says so.
- ADR-0114 / PCCP: change classes are data. Allowed classes state their
  verification protocol (sha256 re-pin, inferlock rerun evidence,
  four-eyes, deterministic suite). Prohibited classes — confidence
  emission, diagnosis output, findings minting, generation/training
  surfaces, weight vendoring, version unpinning — refuse, naming why.
- ADR-0005: stdlib-only. Registry verification imports adapter modules
  through the estate's sys.path seam; no dependency is ever installed.
- Four-eyes: propose_change requires two distinct approvers and both
  rationale and evidence; the returned record is status
  draft-never-applies. apply_change() is a stated refusal entry point —
  a change lands through a wave, never through this gate at run time.
- Absence is not a value: an unknown adapter, an unknown change class,
  or an empty approver list refuses; the gate never guesses.
- A seam unadopted by its own estate is decoration: aigov@1.1.0 adopts
  the PCCP gate for adapter change control from this wave.
"""

import importlib
import os
import sys

__version__ = "1.0.0"

# ---------------------------------------------------------------------------
# Adapter declaration. adaptgate itself wraps no external model — it
# governs adapters. The declared adapter is the deterministic stdlib gate;
# a "live" adapter would be an operator policy feed, never embedded.
# ---------------------------------------------------------------------------

ADAPTER_LIVE = "adaptgate-live"
ADAPTER_CANNED = "stdlib-canned"
ADAPTER = ADAPTER_CANNED  # deterministic default; production injects live

SEED = 20261210

# ---------------------------------------------------------------------------
# Posture as data. The gate governs models; it never runs one.
# ---------------------------------------------------------------------------

GENERATES = False
TRAINS_MODELS = False
FINE_TUNES = False

GENERATION_REFUSAL = (
    "generation refused — adaptgate is a registry and change-control "
    "gate; it never runs a model (GENERATES=False)"
)
TRAINING_REFUSAL = (
    "training refused — adaptgate governs adapters; it never trains "
    "one (TRAINS_MODELS=False)"
)
FINE_TUNE_REFUSAL = (
    "fine-tuning refused — adaptgate governs adapters; it never "
    "fine-tunes one (FINE_TUNES=False)"
)


class AdaptgateError(Exception):
    """Stated refusal: unknown adapter, unknown change class, prohibited
    change, or a gate breach. Fail-closed, never a guess."""


# ---------------------------------------------------------------------------
# Scope. The census states it; the demo surfaces it; drift refuses.
# ---------------------------------------------------------------------------

REGISTRY_SCOPE = (
    "live-adapter AI packages (medgemma, mjepa, medsiglip); integration "
    "adapters under packages/adapters are transport clients, not AI "
    "adapters, and are out of scope"
)

_PACKAGES_DIR = os.path.join(os.path.dirname(__file__), "..")


def _load(package):
    """Import an adapter package through the estate's sys.path seam."""
    path = os.path.join(_PACKAGES_DIR, package)
    if path not in sys.path:
        sys.path.insert(0, path)
    return importlib.import_module(package)


# ---------------------------------------------------------------------------
# The registry — closed data, verified against the estate. Every pin is an
# attribute the adapter module actually declares; verify_registry() imports
# each module and compares. A pin the module does not match is drift, and
# drift refuses.
# ---------------------------------------------------------------------------

REGISTRY = {
    "medgemma": {
        "package": "medgemma",
        "version": "2.4.0",
        "adapter_canned": "stdlib-canned",
        "adapter_live": "medgemma-live",
        "licence": {
            "name": "HAI-DEF",
            "vendored": False,
            "weights_released": None,
        },
        "refused_dependencies": [],
        "posture_flags": {},
        "posture_note": (
            "posture delegated — medgemma pins generates_confidence "
            "through its groundcite grounding block rather than "
            "top-level flags; weights_released is not declared in its "
            "licence block"
        ),
        "draft_only": True,
        "pccp_class": "foundation-model",
    },
    "mjepa": {
        "package": "mjepa",
        "version": "1.1.0",
        "adapter_canned": "stdlib-canned",
        "adapter_live": "mjepa-live",
        "licence": {
            "name": "MIT",
            "vendored": False,
            "weights_released": False,
        },
        "refused_dependencies": [],
        "posture_flags": {
            "generates": False,
            "trains_models": False,
            "fine_tunes": False,
        },
        "posture_note": "top-level posture flags declared",
        "draft_only": True,
        "pccp_class": "encoder",
    },
    "medsiglip": {
        "package": "medsiglip",
        "version": "1.0.0",
        "adapter_canned": "stdlib-canned",
        "adapter_live": "medsiglip-live",
        "licence": {
            "name": "HAI-DEF",
            "vendored": False,
            "weights_released": True,
        },
        "refused_dependencies": ["torch", "transformers"],
        "posture_flags": {
            "generates": False,
            "trains_models": False,
            "fine_tunes": False,
        },
        "posture_note": "top-level posture flags declared",
        "draft_only": True,
        "pccp_class": "encoder",
    },
}


def get_entry(name):
    """Registry entry for an adapter. Unknown adapters refuse — absence
    is not a value."""
    if name not in REGISTRY:
        raise AdaptgateError(
            "unknown adapter %r — the registry is closed data; absence "
            "is not a value (scope: %s)" % (name, REGISTRY_SCOPE))
    return dict(REGISTRY[name])


def introspect(name):
    """Import the adapter module and observe its declared attributes.
    This is the estate seam: the registry pin is compared to the live
    module, never to a network probe."""
    entry = get_entry(name)
    mod = _load(entry["package"])
    return {
        "version": getattr(mod, "__version__", None),
        "adapter_canned": getattr(mod, "ADAPTER_CANNED", None),
        "adapter_live": getattr(mod, "ADAPTER_LIVE", None),
        "adapter_declared": getattr(mod, "ADAPTER", None),
        "licence": {
            "name": getattr(mod, "LICENCE", {}).get("name"),
            "vendored": getattr(mod, "LICENCE", {}).get("vendored"),
            "weights_released": getattr(mod, "LICENCE", {}).get(
                "weights_released"),
        },
        "refused_dependencies": sorted(
            getattr(mod, "REFUSED_DEPENDENCIES", {})),
        "posture_flags": {
            "generates": getattr(mod, "GENERATES", None),
            "trains_models": getattr(mod, "TRAINS_MODELS", None),
            "fine_tunes": getattr(mod, "FINE_TUNES", None),
        },
        "weights_present": mod.weights_present(None),
    }


def verify_entry(name):
    """Compare one registry pin to the live module. Drift names itself."""
    entry = get_entry(name)
    live = introspect(name)
    checks = {
        "version": (entry["version"], live["version"]),
        "adapter_canned": (entry["adapter_canned"],
                           live["adapter_canned"]),
        "adapter_live": (entry["adapter_live"], live["adapter_live"]),
        "licence": (entry["licence"], live["licence"]),
        "refused_dependencies": (entry["refused_dependencies"],
                                 live["refused_dependencies"]),
        "posture_flags": (entry["posture_flags"],
                          {k: v for k, v in live["posture_flags"].items()
                           if k in entry["posture_flags"]}),
    }
    mismatches = []
    for key, (pinned, observed) in checks.items():
        if pinned != observed:
            mismatches.append({
                "attribute": key, "pinned": pinned, "observed": observed})
    return {
        "adapter": name,
        "match": not mismatches,
        "mismatches": mismatches,
        "adapter_declared": live["adapter_declared"],
        "weights_present": live["weights_present"],
    }


def verify_registry():
    """Verify every registry entry against the estate. A drifted pin
    names the drift; the gate never guesses."""
    results = [verify_entry(name) for name in sorted(REGISTRY)]
    return {
        "adapters": results,
        "adapter_count": len(results),
        "all_match": all(r["match"] for r in results),
        "weights_present_any": any(r["weights_present"] for r in results),
        "scope": REGISTRY_SCOPE,
    }


# ---------------------------------------------------------------------------
# PCCP — the pre-determined change control plan as data. Allowed classes
# state their verification protocol; prohibited classes refuse with a
# named refusal. A wave-bound class lands only through a wave + ADR.
# ---------------------------------------------------------------------------

CHANGE_CLASSES = {
    "weights-refresh": {
        "allowed": True,
        "wave_bound": False,
        "requires": [
            "new weights pinned by sha256 in the artifact registry",
            "inferlock rerun evidence — the canned replay stays "
            "deterministic and the live path is re-verified",
            "four-eyes approval recorded",
            "deterministic suite green",
        ],
        "note": "weights move, the pinned task registry does not",
    },
    "threshold-change": {
        "allowed": True,
        "wave_bound": False,
        "requires": [
            "evidence pack naming the re-measured performance",
            "four-eyes approval recorded",
            "the threshold remains data — never hardcoded, zero never "
            "bites and one never passes",
        ],
        "note": "a threshold is checked data; changing the datum is "
                "allowed, hardcoding it is not",
    },
    "label-set-add": {
        "allowed": True,
        "wave_bound": True,
        "requires": [
            "new wave with ADR naming the label vocabulary",
            "registry and demo surface regenerated in the same wave",
            "cascade pins updated",
        ],
        "note": "label vocabularies are closed data; growing them is a "
                "wave, not a runtime event",
    },
    "modality-add": {
        "allowed": True,
        "wave_bound": True,
        "requires": [
            "new wave with ADR naming the modality",
            "registry and demo surface regenerated in the same wave",
            "cascade pins updated",
        ],
        "note": "modalities are closed data",
    },
    "tier-add": {
        "allowed": True,
        "wave_bound": True,
        "requires": [
            "new wave with ADR naming the tier",
            "licence posture re-stated for the new tier",
            "cascade pins updated",
        ],
        "note": "tiers are closed data; a new tier re-states licence",
    },
    "version-bump": {
        "allowed": True,
        "wave_bound": True,
        "requires": [
            "new wave with ADR",
            "registry pin updated and re-verified against the estate",
            "cascade pins updated in the same wave",
        ],
        "note": "an unversioned model is unauditable; a bumped version "
                "re-pins every pin that names it",
    },
}

PROHIBITED_CHANGES = {
    "confidence-emission": (
        "confidence emission refused — adapters emit similarity or "
        "features, never calibrated confidence; a model that mints its "
        "own certainty is a refusal, not a feature"
    ),
    "diagnosis-output": (
        "diagnosis output refused — every adapter output is a draft; "
        "findings mint through the propose/ratify rail, never from a "
        "model"
    ),
    "findings-minting": (
        "findings minting refused — a positive screen hands the case to "
        "four-eyes; the adapter never mints a finding"
    ),
    "generation-surface": (
        "generation surface refused — encoders embed; the estate pins "
        "GENERATES=False and never grows a generative decoder"
    ),
    "training-surface": (
        "training surface refused — pre-training and fine-tuning are "
        "outside this estate; operators pin released weights by sha256"
    ),
    "vendoring-weights": (
        "weight vendoring refused — dependency purity, not licence; "
        "weights are accepted externally and pinned by sha256, never "
        "embedded in the repo"
    ),
    "version-unpinning": (
        "version unpinning refused — an unversioned model is "
        "unauditable; the registry pins every version and the pin is "
        "verified against the estate"
    ),
}


def check_change(name, change_class):
    """Validate a change class for an adapter against the PCCP.
    Prohibited classes and unknown classes refuse — the gate never
    guesses."""
    get_entry(name)
    if change_class in PROHIBITED_CHANGES:
        raise AdaptgateError(PROHIBITED_CHANGES[change_class])
    if change_class not in CHANGE_CLASSES:
        raise AdaptgateError(
            "unknown change class %r — the PCCP is closed data; "
            "absence is not a value" % change_class)
    plan = CHANGE_CLASSES[change_class]
    return {
        "adapter": name,
        "change_class": change_class,
        "allowed": plan["allowed"],
        "wave_bound": plan["wave_bound"],
        "requires": list(plan["requires"]),
        "note": plan["note"],
    }


def list_change_classes():
    """The PCCP as data: allowed classes and prohibited classes."""
    return {
        "allowed": sorted(CHANGE_CLASSES),
        "prohibited": sorted(PROHIBITED_CHANGES),
        "allowed_count": len(CHANGE_CLASSES),
        "prohibited_count": len(PROHIBITED_CHANGES),
        "wave_bound": sorted(k for k, v in CHANGE_CLASSES.items()
                             if v["wave_bound"]),
    }


APPLY_REFUSAL = (
    "apply refused — a PCCP change record is a draft that never "
    "auto-applies; a change lands through a wave with an ADR, "
    "four-eyes approval, and a green deterministic suite"
)


def propose_change(name, change_class, *, rationale, evidence, approvers):
    """Propose a change under the PCCP. The record is a DRAFT with
    status draft-never-applies — four-eyes and a wave land it, never
    this gate at run time."""
    plan = check_change(name, change_class)
    if not rationale:
        raise AdaptgateError(
            "rationale refused — a change without a stated reason is "
            "a whim, not a plan")
    if not evidence:
        raise AdaptgateError(
            "evidence refused — a change without evidence does not "
            "touch an adapter, not even as a draft")
    if not approvers or len(set(approvers)) < 2:
        raise AdaptgateError(
            "four-eyes refused — a change needs two distinct approvers; "
            "a lone approver is a conflict of interest")
    return {
        "adapter": name,
        "change_class": change_class,
        "wave_bound": plan["wave_bound"],
        "requires": plan["requires"],
        "rationale": rationale,
        "evidence": evidence,
        "approvers": sorted(set(approvers)),
        "status": "draft-never-applies",
        "apply_refusal": APPLY_REFUSAL,
    }


def apply_change(*_args, **_kwargs):
    """Stated refusal entry point: nothing applies through this gate."""
    raise AdaptgateError(APPLY_REFUSAL)


def pccp_status(name):
    """PCCP status for one adapter: its entry plus the plan summary."""
    entry = get_entry(name)
    plan = list_change_classes()
    return {
        "adapter": name,
        "pccp_class": entry["pccp_class"],
        "version": entry["version"],
        "draft_only": entry["draft_only"],
        "allowed_classes": plan["allowed"],
        "prohibited_classes": plan["prohibited"],
        "wave_bound_classes": plan["wave_bound"],
    }


# ---------------------------------------------------------------------------
# Adoption. A seam unadopted by its own estate is decoration: aigov@1.1.0
# adopts this gate for adapter change control from this wave.
# ---------------------------------------------------------------------------

ADOPTERS = ("packages/aigov",)
ADOPTED_FROM_BIRTH = "wave 50 (ADR-0114)"


def census(provider=None):
    """Census as computed data. Scope is stated; drift refuses."""
    verification = verify_registry()
    plan = list_change_classes()
    return {
        "adapter_live": ADAPTER_LIVE,
        "adapter_canned": ADAPTER_CANNED,
        "adapter_declared": ADAPTER,
        "version": __version__,
        "seed": SEED,
        "posture": {
            "generates": GENERATES,
            "trains_models": TRAINS_MODELS,
            "fine_tunes": FINE_TUNES,
        },
        "registry_entries": sorted(REGISTRY),
        "entry_count": len(REGISTRY),
        "versions": {k: REGISTRY[k]["version"] for k in sorted(REGISTRY)},
        "licences": sorted({e["licence"]["name"]
                            for e in REGISTRY.values()}),
        "all_draft_only": all(e["draft_only"]
                              for e in REGISTRY.values()),
        "verification": verification,
        "weights_present_any": verification["weights_present_any"],
        "pccp": plan,
        "scope": REGISTRY_SCOPE,
        "adopters": list(ADOPTERS),
        "adopter_count": len(ADOPTERS),
        "adopted_from_birth": ADOPTED_FROM_BIRTH,
        "adoption_scope": (
            "aigov@1.1.0 pccp-gate adopts this registry + PCCP for "
            "adapter change control — first site, from the gate's "
            "demo wave; scope: %s" % REGISTRY_SCOPE
        ),
    }


__all__ = [
    "ADAPTER", "ADAPTER_CANNED", "ADAPTER_LIVE", "SEED",
    "GENERATES", "TRAINS_MODELS", "FINE_TUNES",
    "GENERATION_REFUSAL", "TRAINING_REFUSAL", "FINE_TUNE_REFUSAL",
    "AdaptgateError", "REGISTRY", "REGISTRY_SCOPE",
    "CHANGE_CLASSES", "PROHIBITED_CHANGES", "APPLY_REFUSAL",
    "ADOPTERS", "ADOPTED_FROM_BIRTH",
    "get_entry", "introspect", "verify_entry", "verify_registry",
    "check_change", "list_change_classes", "propose_change",
    "apply_change", "pccp_status", "census",
]
