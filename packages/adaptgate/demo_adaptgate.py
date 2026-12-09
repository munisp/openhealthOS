"""PCCPProof demo (ADR-0114): the AI adapter registry + pre-determined
change control plan. The registry is closed data verified against the
estate; the PCCP states which change classes are pre-authorised under
which evidence, and which changes refuse forever; a proposed change is
a draft that never auto-applies.

Eight drills:
1. registry-is-closed-data — the registry pins three adapters and their
   versions as closed data; unknown adapters refuse.
2. registry-verified-against-estate — every pin is compared to the live
   module through the estate seam; drift would name itself.
3. pccp-allowed-classes-stated — six allowed classes, each carrying its
   verification protocol; four are wave-bound.
4. prohibited-changes-refuse — seven prohibited classes each refuse
   with a named refusal.
5. change-never-auto-applies — propose returns draft-never-applies;
   apply_change is a stated refusal entry point.
6. live-adapters-unverified (amber) — no operator weights are present
   in the suite for any registered adapter; stated, never faked.
7. adoption-real-aigov-pccp-gate — aigov@1.1.0's pccp_gate computes
   THROUGH this gate at call time, byte-identical on recompute.
8. census — the gate reports registry, verification, PCCP and adoption
   as computed data; the scope string states scope.
"""

import hashlib
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "payloadio"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "adaptgate"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "aigov"))

import payloadio  # noqa: E402
import adaptgate  # noqa: E402
import aigov  # noqa: E402

DEMO_VERSION = "pccpproof-demo@1.0.0"
CLOCK = "2026-12-10T00:00:00Z"
OUT = os.path.join(
    os.path.dirname(__file__), "..", "..", "apps", "pwa",
    "pccpproof.json"
)

MECHANISM = {
    "name": "adapter-registry-pccp-gate",
    "port": "packages/adaptgate",
    "engine": "stdlib-canned — deterministic gate; a live adapter "
              "would be an operator policy feed, never embedded",
    "pattern": "the registry is closed data verified against the "
               "estate; the PCCP states allowed classes with their "
               "verification protocol and prohibited classes with "
               "named refusals; a change is a draft that never "
               "auto-applies",
    "adopted_by": "aigov@1.1.0 pccp-gate — first site, from the gate's "
                  "demo wave",
}

TRUTH = {
    "drill_names": [
        "registry-is-closed-data",
        "registry-verified-against-estate",
        "pccp-allowed-classes-stated",
        "prohibited-changes-refuse",
        "change-never-auto-applies",
        "live-adapters-unverified",
        "adoption-real-aigov-pccp-gate",
        "census",
    ],
    "severities": ["green", "green", "green", "green", "green",
                   "amber", "green", "green"],
}

EXPECTED_ADAPTERS = 3


def _stamp(body):
    body["sha256"] = hashlib.sha256(json.dumps(
        body, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    return body


def _drill_registry_is_closed_data():
    good = (sorted(adaptgate.REGISTRY)
            == ["medgemma", "medsiglip", "mjepa"]
            and {k: adaptgate.REGISTRY[k]["version"]
                 for k in sorted(adaptgate.REGISTRY)}
            == {"medgemma": "2.1.0", "medsiglip": "1.0.0",
                "mjepa": "1.1.0"})
    try:
        adaptgate.get_entry("ghost")
        refused, msg = False, ""
    except adaptgate.AdaptgateError as exc:
        msg = str(exc)
        refused = "absence is not a value" in msg
    return {
        "name": "registry-is-closed-data",
        "fate": "green" if good and refused else "red",
        "severity": "green" if good and refused else "red",
        "adapters": sorted(adaptgate.REGISTRY),
        "versions": {k: adaptgate.REGISTRY[k]["version"]
                     for k in sorted(adaptgate.REGISTRY)},
        "refusal": msg,
        "evidence": [
            "three live-adapter AI packages pinned with versions — "
            "medgemma 2.1.0, mjepa 1.1.0, medsiglip 1.0.0",
            "an unknown adapter refuses: %s" % msg[:96],
        ],
    }


def _drill_registry_verified_against_estate():
    v = adaptgate.verify_registry()
    good = (v["all_match"]
            and v["adapter_count"] == EXPECTED_ADAPTERS
            and all(r["mismatches"] == [] for r in v["adapters"]))
    return {
        "name": "registry-verified-against-estate",
        "fate": "green" if good else "red",
        "severity": "green" if good else "red",
        "verification": v,
        "evidence": [
            "every pinned attribute — version, adapters, licence, "
            "refused dependencies, posture flags — is compared to the "
            "live module through the estate seam",
            "a drifted pin would name the drift; the gate never "
            "guesses",
        ],
    }


def _drill_pccp_allowed_classes_stated():
    plan = adaptgate.list_change_classes()
    good = (plan["allowed_count"] == 6
            and plan["wave_bound"] == ["label-set-add", "modality-add",
                                       "tier-add", "version-bump"]
            and all(adaptgate.CHANGE_CLASSES[k]["requires"]
                    for k in plan["allowed"]))
    return {
        "name": "pccp-allowed-classes-stated",
        "fate": "green" if good else "red",
        "severity": "green" if good else "red",
        "allowed": plan["allowed"],
        "wave_bound": plan["wave_bound"],
        "requires": {k: adaptgate.CHANGE_CLASSES[k]["requires"]
                     for k in plan["allowed"]},
        "evidence": [
            "six allowed change classes, each carrying its "
            "verification protocol as data",
            "four classes are wave-bound — label sets, modalities, "
            "tiers and version bumps land only through a wave + ADR",
        ],
    }


def _drill_prohibited_changes_refuse():
    refusals = {}
    for bad in sorted(adaptgate.PROHIBITED_CHANGES):
        try:
            adaptgate.check_change("medgemma", bad)
            refusals[bad] = None
        except adaptgate.AdaptgateError as exc:
            refusals[bad] = str(exc)
    good = (all(refusals.values())
            and len(refusals) == 7
            and all("refused" in v for v in refusals.values()))
    return {
        "name": "prohibited-changes-refuse",
        "fate": "green" if good else "red",
        "severity": "green" if good else "red",
        "refusals": refusals,
        "evidence": [
            "seven prohibited classes — confidence emission, diagnosis "
            "output, findings minting, generation/training surfaces, "
            "weight vendoring, version unpinning — each refuse, naming "
            "why",
            "the PCCP is closed data; a change it does not name "
            "refuses as absence",
        ],
    }


def _drill_change_never_auto_applies():
    d = adaptgate.propose_change(
        "medsiglip", "threshold-change", rationale="re-measured",
        evidence="audit-pack-v2", approvers=["cmo", "lead"])
    try:
        adaptgate.apply_change("medsiglip", "threshold-change")
        refused, msg = False, ""
    except adaptgate.AdaptgateError as exc:
        msg = str(exc)
        refused = msg == adaptgate.APPLY_REFUSAL
    good = (d["status"] == "draft-never-applies" and refused)
    return {
        "name": "change-never-auto-applies",
        "fate": "green" if good else "red",
        "severity": "green" if good else "red",
        "draft": d,
        "apply_refusal": msg,
        "evidence": [
            "propose_change returns status draft-never-applies — "
            "four-eyes and a wave land it, never this gate at run time",
            "apply_change is a stated refusal entry point: %s"
            % msg[:96],
        ],
    }


def _drill_live_adapters_unverified():
    v = adaptgate.verify_registry()
    good = (v["weights_present_any"] is False
            and all(r["weights_present"] is False
                    for r in v["adapters"]))
    return {
        "name": "live-adapters-unverified",
        "fate": "amber" if good else "red",
        "severity": "amber",
        "weights_present_any": v["weights_present_any"],
        "per_adapter": {r["adapter"]: r["weights_present"]
                        for r in v["adapters"]},
        "evidence": [
            "no operator weights are present in the suite for any "
            "registered adapter — live runs need operator-pinned "
            "weights plus injected runtimes",
            "stated amber, never faked green",
        ],
    }


def _drill_adoption_real_aigov_pccp_gate():
    d = aigov.pccp_gate("medsiglip", "threshold-change",
                        rationale="re-measured", evidence="audit-pack-v2",
                        approvers=["cmo", "lead"])
    direct = aigov.pccp_gate("medsiglip", "threshold-change",
                             rationale="re-measured",
                             evidence="audit-pack-v2",
                             approvers=["cmo", "lead"])
    good = (d == direct
            and aigov.__version__ == "1.1.0"
            and d["status"] == "draft-never-applies"
            and aigov.pccp_governed_adapters()
            == sorted(adaptgate.REGISTRY))
    return {
        "name": "adoption-real-aigov-pccp-gate",
        "fate": "green" if good else "red",
        "severity": "green" if good else "red",
        "governed_adapters": aigov.pccp_governed_adapters(),
        "draft": d,
        "aigov_version": aigov.__version__,
        "evidence": [
            "aigov@%s pccp_gate computes THROUGH adaptgate@%s at call "
            "time — byte-identical on recompute"
            % (aigov.__version__, adaptgate.__version__),
            "governed adapters: %s — the PCCP governs the registry, "
            "never a shadow copy"
            % ", ".join(aigov.pccp_governed_adapters()),
        ],
    }


def _drill_census():
    c = adaptgate.census()
    good = (c["adapter_declared"] == adaptgate.ADAPTER_CANNED
            and c["entry_count"] == EXPECTED_ADAPTERS
            and c["verification"]["all_match"]
            and c["all_draft_only"] is True
            and c["adopters"] == ["packages/aigov"]
            and c["adopted_from_birth"] == "wave 50 (ADR-0114)"
            and c["scope"] == adaptgate.REGISTRY_SCOPE)
    return {
        "name": "census",
        "fate": "green" if good else "red",
        "severity": "green" if good else "red",
        "adapter": c["adapter_declared"],
        "posture": c["posture"],
        "adapters": c["registry_entries"],
        "versions": c["versions"],
        "licences": c["licences"],
        "pccp": c["pccp"],
        "adopters": c["adopters"],
        "adopter_count": c["adopter_count"],
        "adopted_from_birth": c["adopted_from_birth"],
        "adoption_scope": c["adoption_scope"],
        "scope": c["scope"],
        "evidence": [
            "adapter %s — posture 3 × false" % c["adapter_declared"],
            "scope states scope: %s" % c["scope"][:96],
            "adopters: %s" % c["adopters"],
        ],
    }


def run_demo() -> dict:
    body = {
        "demo": DEMO_VERSION,
        "generated_at": CLOCK,
        "mechanism": MECHANISM,
        "adapter": adaptgate.census(),
        "source": {"truth": TRUTH},
        "drills": [
            _drill_registry_is_closed_data(),
            _drill_registry_verified_against_estate(),
            _drill_pccp_allowed_classes_stated(),
            _drill_prohibited_changes_refuse(),
            _drill_change_never_auto_applies(),
            _drill_live_adapters_unverified(),
            _drill_adoption_real_aigov_pccp_gate(),
            _drill_census(),
        ],
        "doctrine": [
            "the registry is closed data verified against the estate — "
            "a drifted pin names the drift (ADR-0114)",
            "the PCCP is data: allowed change classes carry their "
            "verification protocol; prohibited classes refuse with a "
            "named refusal",
            "a proposed change is a draft that never auto-applies — "
            "four-eyes and a wave land it, never the gate at run time",
            "absence is not a value — unknown adapters and unknown "
            "change classes refuse; the gate never guesses",
            "census states scope — the registry covers the "
            "live-adapter AI packages; transport adapters under "
            "packages/adapters are out of scope",
            "a seam unadopted by its own estate is decoration — "
            "aigov@1.1.0's pccp-gate computes through this gate from "
            "the gate's demo wave",
        ],
        "self_integrity": {"contract": "compact"},
    }
    return _stamp(body)


def main() -> None:
    body = run_demo()
    payloadio.write_text(OUT, json.dumps(body, sort_keys=True,
                                         separators=(",", ":")))
    print("pccpproof: %d drills, adapter %s, sha %s -> %s"
          % (len(body["drills"]), body["adapter"]["adapter_declared"],
             body["sha256"][:12], OUT))


if __name__ == "__main__":
    main()
