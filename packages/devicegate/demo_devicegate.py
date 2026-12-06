"""DeviceProof demo (ADR-0109): the device-capability floor rail.
R2.3: the small tier targets >=12GB on-device hardware. A tier served
on hardware below its floor is not a degraded deployment — it is a
refused one. Capability is probed data, registered four-eyes; the
floor recomputes at serve time; cloud is not a fallback.

Eight drills:
1. floors-are-data — both tier floors are stated data; an unknown tier
   refuses naming candidates.
2. device-registration-is-four-eyes — the probe is recorded (who,
   witnessed by whom, when); self-witnessed and non-positive numbers
   refuse.
3. below-floor-refuses-naming-shortfall — 8GB RAM under the 12GB floor
   refuses NAMING the shortfall; the fallback vocabulary is stated.
4. unprofiled-device-refuses-naming-candidates — a device the registry
   never met refuses naming the devices it does know.
5. cloud-fallback-refuses — the offline estate refuses or retains;
   it never fails over to a network.
6. spec-sheet-is-not-a-benchmark (amber) — vendor capability claims
   are pinned DATA with status vendor-claim-unverified; citing one as
   fact refuses; the estate-run benchmark needs operator-supplied
   weights, absent in the suite. Stated, never faked.
7. adoption-real-medgemma-device-report — the estate adoption is
   real: medgemma@1.8.0's device_report() computes the admission
   THROUGH this gate at call time, byte-identical to a direct
   recompute.
8. census — the gate reports floors, posture, claims, adopters, and
   adoption scope as computed data.
"""

import hashlib
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "payloadio"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "devicegate"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "medgemma"))

import payloadio  # noqa: E402
import devicegate  # noqa: E402
import medgemma  # noqa: E402

DEMO_VERSION = "deviceproof-demo@1.0.0"
CLOCK = "2026-12-06T00:00:00Z"
OUT = os.path.join(
    os.path.dirname(__file__), "..", "..", "apps", "pwa",
    "deviceproof.json"
)

MECHANISM = {
    "name": "devicegate-capability-floor-rail",
    "port": "packages/devicegate",
    "engine": "stdlib-exact — the admission is checked data; no seed "
              "because there is no randomness",
    "pattern": "R2.3 operationalized: floors are data, the probe is "
               "four-eyes, below-floor refuses naming the shortfall, "
               "cloud is not a fallback",
    "adopted_by": "medgemma@1.8.0 device-report — first site, from "
                  "the rail's demo wave",
}

TRUTH = {
    "drill_names": [
        "floors-are-data",
        "device-registration-is-four-eyes",
        "below-floor-refuses-naming-shortfall",
        "unprofiled-device-refuses-naming-candidates",
        "cloud-fallback-refuses",
        "spec-sheet-is-not-a-benchmark",
        "adoption-real-medgemma-device-report",
        "census",
    ],
    "severities": ["green", "green", "green", "green", "green",
                   "amber", "green", "green"],
}

EXPECTED_TIERS = 2
EXPECTED_DEVICE_CLAIMS = 2


def _registry():
    reg = {}
    devicegate.register_device(
        reg, "edge-tablet-12gb", ram_gb=12, free_storage_gb=32,
        accelerator=False, probed_by="dr-amina",
        witnessed_by="dr-bello", probed_at="2026-12-05T09:00:00Z")
    return reg


def _stamp(body):
    body["sha256"] = hashlib.sha256(json.dumps(
        body, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    return body


def _drill_floors_are_data():
    mobile = devicegate.capability_floor("mobile-4b")
    hub = devicegate.capability_floor("hub-27b")
    try:
        devicegate.capability_floor("mobile-2b")
        refused, msg = False, ""
    except devicegate.DeviceRefusal as exc:
        msg = str(exc)
        refused = "mobile-4b" in msg
    good = (mobile["min_ram_gb"] == 12 and hub["accelerator_required"]
            and refused and len(devicegate.TIER_FLOORS)
            == EXPECTED_TIERS)
    return {
        "name": "floors-are-data",
        "fate": "green" if good else "red",
        "severity": "green" if good else "red",
        "tiers": sorted(devicegate.TIER_FLOORS),
        "mobile_floor": mobile,
        "hub_floor": hub,
        "unknown_tier_refusal": msg,
        "evidence": [
            "mobile-4b floor: RAM >= %dGB, storage >= %dGB, "
            "accelerator not required"
            % (mobile["min_ram_gb"], mobile["min_free_storage_gb"]),
            "hub-27b floor: RAM >= %dGB, accelerator required"
            % hub["min_ram_gb"],
            "unknown tier refuses naming candidates: %s" % msg[:64],
        ],
    }


def _drill_device_registration_is_four_eyes():
    reg = _registry()
    entry = reg["edge-tablet-12gb"]
    try:
        devicegate.register_device(
            {}, "d-self", ram_gb=12, free_storage_gb=32,
            accelerator=False, probed_by="dr-amina",
            witnessed_by="dr-amina", probed_at="t")
        self_refused, self_msg = False, ""
    except devicegate.DeviceRefusal as exc:
        self_msg = str(exc)
        self_refused = "four-eyes" in self_msg
    try:
        devicegate.register_device(
            {}, "d-zero", ram_gb=0, free_storage_gb=32,
            accelerator=False, probed_by="a", witnessed_by="b",
            probed_at="t")
        zero_refused, zero_msg = False, ""
    except devicegate.DeviceRefusal as exc:
        zero_msg = str(exc)
        zero_refused = "absence is not a value" in zero_msg
    good = (entry["witnessed_by"] == "dr-bello" and self_refused
            and zero_refused)
    return {
        "name": "device-registration-is-four-eyes",
        "fate": "green" if good else "red",
        "severity": "green" if good else "red",
        "registered": entry,
        "self_witness_refusal": self_msg,
        "zero_ram_refusal": zero_msg,
        "evidence": [
            "probe recorded: dr-amina probed, dr-bello witnessed, "
            "2026-12-05T09:00:00Z",
            "self-witnessed probe refuses: %s" % self_msg[:64],
            "zero RAM refuses: %s" % zero_msg[:64],
        ],
    }


def _drill_below_floor_refuses_naming_shortfall():
    reg = _registry()
    devicegate.register_device(
        reg, "ward-phone-8gb", ram_gb=8, free_storage_gb=32,
        accelerator=False, probed_by="dr-amina",
        witnessed_by="dr-bello", probed_at="2026-12-05T09:30:00Z")
    try:
        devicegate.assert_tier_allowed(reg, "ward-phone-8gb",
                                       "mobile-4b")
        refused, msg = False, ""
    except devicegate.DeviceRefusal as exc:
        msg = str(exc)
        refused = "8GB < floor 12GB" in msg
    admitted = devicegate.assert_tier_allowed(reg, "edge-tablet-12gb",
                                              "mobile-4b")
    good = (refused and admitted["admitted"]
            and admitted["headroom_ram_gb"] == 0)
    return {
        "name": "below-floor-refuses-naming-shortfall",
        "fate": "green" if good else "red",
        "severity": "green" if good else "red",
        "shortfall_refusal": msg,
        "admitted_headroom_ram_gb": admitted["headroom_ram_gb"],
        "fallback_vocabulary":
            list(devicegate.FALLBACK_VOCABULARY),
        "evidence": [
            "8GB under the 12GB floor refuses NAMING it: %s"
            % msg[:88],
            "the edge tablet at exactly 12GB admits with 0GB "
            "headroom — the floor is inclusive, stated",
            "fallback vocabulary is %s, never silent"
            % list(devicegate.FALLBACK_VOCABULARY),
        ],
    }


def _drill_unprofiled_device_refuses_naming_candidates():
    reg = _registry()
    try:
        devicegate.assert_tier_allowed(reg, "mystery-phone",
                                       "mobile-4b")
        refused, msg = False, ""
    except devicegate.DeviceRefusal as exc:
        msg = str(exc)
        refused = "edge-tablet-12gb" in msg
    good = refused
    return {
        "name": "unprofiled-device-refuses-naming-candidates",
        "fate": "green" if good else "red",
        "severity": "green" if good else "red",
        "refusal": msg,
        "evidence": [
            "a device the registry never met refuses NAMING the "
            "devices it does know: %s" % msg[:96],
            "unknown is not 'probably fine' — unknown is refused; "
            "absence is not a value",
        ],
    }


def _drill_cloud_fallback_refuses():
    ok_refuse = devicegate.assert_fallback("refuse")
    ok_retain = devicegate.assert_fallback("retained-tier")
    try:
        devicegate.assert_fallback("cloud")
        refused, msg = False, ""
    except devicegate.DeviceRefusal as exc:
        msg = str(exc)
        refused = "PHI" in msg
    good = (ok_refuse["cloud"] is False
            and ok_retain["cloud"] is False and refused)
    return {
        "name": "cloud-fallback-refuses",
        "fate": "green" if good else "red",
        "severity": "green" if good else "red",
        "cloud_refusal": msg,
        "vocabulary": list(devicegate.FALLBACK_VOCABULARY),
        "evidence": [
            "fallback=refuse and fallback=retained-tier pass, "
            "cloud=False",
            "cloud refuses: %s" % msg[:96],
            "the offline estate refuses or retains — PHI never "
            "leaves, not even as a degradation story (R2.2, R2.4)",
        ],
    }


def _drill_spec_sheet_is_not_a_benchmark():
    claims = devicegate.VENDOR_DEVICE_CLAIMS
    all_unverified = all(c["status"] == "vendor-claim-unverified"
                         for c in claims)
    try:
        devicegate.cite_device_claim_as_fact("e4b-12gb-fit")
        refused, msg = False, ""
    except devicegate.DeviceRefusal as exc:
        msg = str(exc)
        refused = "spec sheet is not a benchmark" in msg
    present = medgemma.weights_present()
    good = (len(claims) == EXPECTED_DEVICE_CLAIMS and all_unverified
            and refused and present is False)
    return {
        "name": "spec-sheet-is-not-a-benchmark",
        "fate": "amber",
        "severity": "amber",
        "claims": [c["id"] for c in claims],
        "all_unverified": all_unverified,
        "cite_refusal": msg,
        "weights_present": present,
        "evidence": [
            "%d vendor capability claims pinned as DATA, status "
            "vendor-claim-unverified" % len(claims),
            "citing one as fact refuses: %s" % msg[:88],
            "the estate-run benchmark needs operator-supplied "
            "weights: absent in the suite — stated amber",
        ],
    }


def _drill_adoption_real_medgemma_device_report():
    report = medgemma.device_report()
    # Recompute directly through devicegate — the report is computed,
    # never replayed.
    direct = devicegate.device_report(_registry(), "edge-tablet-12gb",
                                      "mobile-4b")
    good = (report == direct
            and report["admitted"] is True
            and report["floor"]["min_ram_gb"] == 12
            and report["fallback"]["fallback"] == "refuse"
            and report["probed_by"] == "dr-amina"
            and report["witnessed_by"] == "dr-bello")
    return {
        "name": "adoption-real-medgemma-device-report",
        "fate": "green" if good else "red",
        "severity": "green" if good else "red",
        "device_id": report["device_id"],
        "tier": report["tier"],
        "admitted": report["admitted"],
        "headroom_ram_gb": report["headroom_ram_gb"],
        "fallback": report["fallback"],
        "evidence": [
            "device_report() executed: %s admits %s with %dGB RAM "
            "headroom"
            % (report["device_id"], report["tier"],
               report["headroom_ram_gb"]),
            "fallback is refuse — cloud is not in the vocabulary",
            "recomputed through devicegate at demo time and "
            "byte-identical — the admission is computed, never "
            "replayed",
        ],
    }


def _drill_census():
    c = devicegate.census()
    p = c["posture"]
    good = (len(p) == 6
            and all(v is False for v in p.values())
            and sorted(c["tier_floors"]) == ["hub-27b", "mobile-4b"]
            and c["vendor_device_claims"] == EXPECTED_DEVICE_CLAIMS
            and c["adopters"] == ["packages/medgemma"]
            and c["adopted_from_birth"] == "wave 45 (ADR-0109)")
    return {
        "name": "census",
        "fate": "green" if good else "red",
        "severity": "green" if good else "red",
        "adapter": c["adapter"],
        "posture": p,
        "tier_floors": sorted(c["tier_floors"]),
        "fallback_vocabulary": c["fallback_vocabulary"],
        "vendor_device_claims": c["vendor_device_claims"],
        "adopters": c["adopters"],
        "adopter_count": c["adopter_count"],
        "adopted_from_birth": c["adopted_from_birth"],
        "adoption_scope": c["adoption_scope"],
        "evidence": [
            "adapter %s — posture 6 × false" % c["adapter"],
            "adopters: %s; scope: %s"
            % (c["adopters"], c["adoption_scope"][:96]),
        ],
    }


def run_demo() -> dict:
    body = {
        "demo": DEMO_VERSION,
        "generated_at": CLOCK,
        "mechanism": MECHANISM,
        "adapter": devicegate.census(),
        "source": {"truth": TRUTH},
        "drills": [
            _drill_floors_are_data(),
            _drill_device_registration_is_four_eyes(),
            _drill_below_floor_refuses_naming_shortfall(),
            _drill_unprofiled_device_refuses_naming_candidates(),
            _drill_cloud_fallback_refuses(),
            _drill_spec_sheet_is_not_a_benchmark(),
            _drill_adoption_real_medgemma_device_report(),
            _drill_census(),
        ],
        "doctrine": [
            "a tier below its floor is not degraded — it is refused; "
            "the floor is data and recomputes at serve time",
            "capability is probed, registered four-eyes — the hand "
            "that probes never witnesses itself; absence is not a "
            "value",
            "an unprofiled device refuses naming candidates — "
            "unknown is not 'probably fine'",
            "below-floor refuses NAMING the shortfall — the operator "
            "reads exactly which number failed which floor",
            "cloud is not a fallback — the offline estate refuses or "
            "retains the older tier; PHI never leaves",
            "a spec sheet is not a benchmark — vendor capability "
            "claims carry a status until the estate runs its own",
            "a seam unadopted by its own estate is decoration — "
            "medgemma@1.8.0's device-report computes its admission "
            "through this gate from the rail's demo wave",
        ],
        "self_integrity": {"contract": "compact"},
    }
    return _stamp(body)


def main() -> None:
    body = run_demo()
    payloadio.write_text(OUT, json.dumps(body, sort_keys=True,
                                         separators=(",", ":")))
    print("deviceproof: %d drills, adapter %s, sha %s -> %s"
          % (len(body["drills"]), body["adapter"]["adapter"],
             body["sha256"][:12], OUT))


if __name__ == "__main__":
    main()
