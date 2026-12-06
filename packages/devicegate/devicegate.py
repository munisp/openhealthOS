"""DeviceGate — the device-capability floor rail (ADR-0109).

R2.3: the small tier targets on-device hardware with a floor (>=12GB
RAM). A tier served on hardware below its floor is not a degraded
deployment — it is a refused one. Capability is not a spec sheet
vibrated at install time; it is probed data, registered four-eyes, and
the gate recomputes the floor at serve time. A device the registry
never met is not "probably fine" — it is unknown, and unknown refuses
naming candidates.

Doctrines honoured:
- ADR-0005: stdlib-only; no hardware-probe library, no benchmark SDK.
- Fail-closed: unprofiled device, tier above floor, cloud fallback in
  the offline estate — each refuses NAMING its reason.
- Four-eyes: the hand that probes the device never witnesses itself.
- Absence is not a value: empty device id, zero RAM, empty tier —
  stated refusals, never defaults.
- Floors are DATA, not code branches: a floor change is a registry
  change, reviewed like one.
- Vendor capability claims carry a status; a spec sheet is not a
  benchmark, and an unbenchmarked claim is amber, never green.
"""

VERSION = "1.0.0"
ADAPTER = "stdlib-exact"

ADOPTERS = ("packages/medgemma",)
ADOPTED_FROM_BIRTH = "wave 45 (ADR-0109)"
ADOPTION_SCOPE = (
    "medgemma's device-report is the estate's only tier-to-device "
    "admission computed through this gate — floors, four-eyes device "
    "registration, and the no-cloud-fallback rule are data BEFORE any "
    "tier serves (ADR-0109); every other surface serves no external "
    "inference — census scope stated"
)

# The floors as stated data (R2.3). The small tier's 12GB floor is the
# vendor-stated on-device target; the hub tier demands an accelerator.
# A floor is a fact about the tier, never a suggestion.
TIER_FLOORS = {
    "mobile-4b": {
        "min_ram_gb": 12,
        "min_free_storage_gb": 8,
        "accelerator_required": False,
        "note": ("MedGemma 2 E4B on-device target — fully offline "
                 "after download (R2.2, R2.3)"),
    },
    "hub-27b": {
        "min_ram_gb": 64,
        "min_free_storage_gb": 60,
        "accelerator_required": True,
        "note": ("MedGemma 2 27B hub tier — facility hub, not a "
                 "handset (R2.1)"),
    },
}

# Vendor capability claims are DATA with a status — a spec sheet is
# not a benchmark. Amber until an estate-run benchmark lands.
VENDOR_DEVICE_CLAIMS = [
    {"id": "e4b-12gb-fit",
     "claim": "E4B runs usefully on >=12GB RAM devices",
     "source": "vendor-model-card",
     "status": "vendor-claim-unverified"},
    {"id": "e4b-thermal",
     "claim": "sustained inference within mobile thermal envelopes",
     "source": "vendor-model-card",
     "status": "vendor-claim-unverified"},
]

# The offline estate's only fallback vocabulary: refuse or retain the
# older tier. "cloud" is not in it — PHI never leaves (R2.2, R2.4).
FALLBACK_VOCABULARY = ("refuse", "retained-tier")


class DeviceGateError(Exception):
    """Generic gate failure."""


class DeviceRefusal(DeviceGateError):
    """Stated refusal — always names its reason."""


# ---------------------------------------------------------------------------
# Device registration: probed, four-eyes, recorded. The registry is
# injected data — the gate owns no hidden state.
# ---------------------------------------------------------------------------

def register_device(registry, device_id, *, ram_gb, free_storage_gb,
                    accelerator, probed_by, witnessed_by, probed_at):
    """Register a probed device. Four-eyes: the hand that probes never
    witnesses itself. Absence is not a value: empty id, non-positive
    numbers, empty hands — stated refusals."""
    if not device_id or not device_id.strip():
        raise DeviceRefusal(
            "empty device id — refused: a device the registry cannot "
            "name is a device the gate cannot admit"
        )
    if isinstance(ram_gb, bool) or not isinstance(ram_gb, (int, float)) \
            or ram_gb <= 0:
        raise DeviceRefusal(
            "RAM %r — refused: probed capability is a positive number; "
            "absence is not a value" % (ram_gb,)
        )
    if isinstance(free_storage_gb, bool) or \
            not isinstance(free_storage_gb, (int, float)) or \
            free_storage_gb <= 0:
        raise DeviceRefusal(
            "free storage %r — refused: probed capability is a "
            "positive number; absence is not a value"
            % (free_storage_gb,)
        )
    if not isinstance(accelerator, bool):
        raise DeviceRefusal(
            "accelerator %r — refused: declared boolean, never guessed"
            % (accelerator,)
        )
    if not probed_by or not probed_by.strip():
        raise DeviceRefusal(
            "empty prober — refused: device registration names a person"
        )
    if not witnessed_by or not witnessed_by.strip():
        raise DeviceRefusal(
            "empty witness — refused: registration is four-eyes"
        )
    if probed_by == witnessed_by:
        raise DeviceRefusal(
            "self-witnessed probe — refused: the hand that probes "
            "never witnesses itself (four-eyes)"
        )
    if not probed_at:
        raise DeviceRefusal(
            "empty timestamp — refused: the probe records when"
        )
    if device_id in registry:
        raise DeviceRefusal(
            "duplicate device %r — refused: re-registration is a new "
            "probe, not an overwrite" % device_id
        )
    entry = {
        "device_id": device_id,
        "ram_gb": ram_gb,
        "free_storage_gb": free_storage_gb,
        "accelerator": accelerator,
        "probed_by": probed_by,
        "witnessed_by": witnessed_by,
        "probed_at": probed_at,
    }
    registry[device_id] = entry
    return entry


# ---------------------------------------------------------------------------
# Tier admission: the floor recomputes at serve time. Unknown device
# refuses naming candidates; below floor refuses naming the shortfall.
# ---------------------------------------------------------------------------

def capability_floor(tier):
    floor = TIER_FLOORS.get(tier)
    if floor is None:
        raise DeviceRefusal(
            "unknown tier %r — refused: closed vocabulary; candidates: "
            "%s" % (tier, sorted(TIER_FLOORS))
        )
    return dict(floor)


def assert_tier_allowed(registry, device_id, tier):
    """Admit a tier on a device, or refuse naming why."""
    floor = capability_floor(tier)
    device = registry.get(device_id)
    if device is None:
        raise DeviceRefusal(
            "unprofiled device %r — refused: capability is probed and "
            "registered before any tier serves; known devices: %s"
            % (device_id, sorted(registry) or ["(none)"])
        )
    shortfalls = []
    if device["ram_gb"] < floor["min_ram_gb"]:
        shortfalls.append(
            "RAM %sGB < floor %sGB"
            % (device["ram_gb"], floor["min_ram_gb"]))
    if device["free_storage_gb"] < floor["min_free_storage_gb"]:
        shortfalls.append(
            "free storage %sGB < floor %sGB"
            % (device["free_storage_gb"], floor["min_free_storage_gb"]))
    if floor["accelerator_required"] and not device["accelerator"]:
        shortfalls.append("accelerator required, device has none")
    if shortfalls:
        raise DeviceRefusal(
            "tier %r exceeds device %r: %s — refused: a tier below its "
            "floor is not degraded, it is refused (R2.3); fallback "
            "vocabulary is %s, never silent"
            % (tier, device_id, "; ".join(shortfalls),
               list(FALLBACK_VOCABULARY))
        )
    return {
        "device_id": device_id,
        "tier": tier,
        "admitted": True,
        "headroom_ram_gb": device["ram_gb"] - floor["min_ram_gb"],
        "headroom_storage_gb":
            device["free_storage_gb"] - floor["min_free_storage_gb"],
    }


# ---------------------------------------------------------------------------
# Cloud fallback: not in the vocabulary. The offline estate refuses or
# retains — it never silently phones home.
# ---------------------------------------------------------------------------

def assert_fallback(fallback):
    if fallback == "cloud":
        raise DeviceRefusal(
            "cloud fallback — refused: the offline estate has no "
            "upload path for PHI (R2.2, R2.4); a device below the "
            "floor REFUSES or retains the older tier, it never fails "
            "over to a network"
        )
    if fallback not in FALLBACK_VOCABULARY:
        raise DeviceRefusal(
            "unknown fallback %r — refused: closed vocabulary %s"
            % (fallback, list(FALLBACK_VOCABULARY))
        )
    return {"fallback": fallback, "cloud": False}


# ---------------------------------------------------------------------------
# Vendor capability claims: data with a status. Cited as fact refuses.
# ---------------------------------------------------------------------------

def report_device_claim(claim_id):
    for claim in VENDOR_DEVICE_CLAIMS:
        if claim["id"] == claim_id:
            return dict(claim)
    raise DeviceRefusal(
        "unknown device claim %r — refused: closed fixture data; "
        "candidates: %s"
        % (claim_id, sorted(c["id"] for c in VENDOR_DEVICE_CLAIMS))
    )


def cite_device_claim_as_fact(claim_id):
    claim = report_device_claim(claim_id)
    raise DeviceRefusal(
        "vendor capability claim cited as fact: %r — refused: status "
        "is %s; a spec sheet is not a benchmark — the estate runs its "
        "own before the claim graduates"
        % (claim["id"], claim["status"])
    )


# ---------------------------------------------------------------------------
# Device report: the admission posture, computed.
# ---------------------------------------------------------------------------

def device_report(registry, device_id, tier, *, fallback="refuse"):
    admission = assert_tier_allowed(registry, device_id, tier)
    fb = assert_fallback(fallback)
    floor = capability_floor(tier)
    device = registry[device_id]
    return {
        "device_id": device_id,
        "tier": tier,
        "admitted": True,
        "floor": floor,
        "headroom_ram_gb": admission["headroom_ram_gb"],
        "headroom_storage_gb": admission["headroom_storage_gb"],
        "accelerator": device["accelerator"],
        "probed_by": device["probed_by"],
        "witnessed_by": device["witnessed_by"],
        "fallback": fb,
        "vendor_device_claims_unverified": len(VENDOR_DEVICE_CLAIMS),
        "note": (
            "the admission is computed through devicegate at call "
            "time — floors are data, the probe is four-eyes, and "
            "below-floor is a refusal, not a degradation (ADR-0109)"
        ),
    }


# ---------------------------------------------------------------------------
# Census: the gate as computed data.
# ---------------------------------------------------------------------------

def census():
    return {
        "adapter": ADAPTER,
        "version": VERSION,
        "tier_floors": {tier: dict(floor)
                        for tier, floor in sorted(TIER_FLOORS.items())},
        "fallback_vocabulary": list(FALLBACK_VOCABULARY),
        "vendor_device_claims": len(VENDOR_DEVICE_CLAIMS),
        "posture": {
            "unprofiled_device_served": False,
            "tier_below_floor_served": False,
            "capability_guessed": False,
            "cloud_fallback": False,
            "spec_sheet_as_benchmark": False,
            "self_witnessed_probe": False,
        },
        "adopters": list(ADOPTERS),
        "adopter_count": len(ADOPTERS),
        "adopted_from_birth": ADOPTED_FROM_BIRTH,
        "adoption_scope": ADOPTION_SCOPE,
    }


__all__ = [
    "VERSION", "ADAPTER", "ADOPTERS", "ADOPTED_FROM_BIRTH",
    "ADOPTION_SCOPE", "TIER_FLOORS", "VENDOR_DEVICE_CLAIMS",
    "FALLBACK_VOCABULARY",
    "DeviceGateError", "DeviceRefusal",
    "register_device", "capability_floor", "assert_tier_allowed",
    "assert_fallback", "report_device_claim",
    "cite_device_claim_as_fact", "device_report", "census",
]
