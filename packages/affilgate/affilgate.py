"""affilgate — affiliate diagnostics network registry (ADR-0119).

A network you cannot enumerate is a referral rumour. Inspired by the
aggregation model (one centralized diagnostics center aggregating
referrals from dozens of surrounding clinics), this rail registers
affiliate clinics as four-eyes closed data, pins referral-turnaround
SLAs as data, and verifies network claims naming the delta. It never
fabricates affiliates, never auto-accredits, never breaches an SLA
silently.

Doctrine:
    - the registry is four-eyes closed data — an unratified clinic
      never refers
    - SLAs are data — a breach escalates naming delta_hours
    - referral registrations are DRAFT — commit refuses
    - the live network is stated unverified — never a silent fallback
    - verification is four-eyes — overridden is always False
    - absence is not a value — unknown clinics refuse naming candidates

ADOPTERS records the estate packages that compute through this rail.
"""

import hashlib
import json

__version__ = "1.0.0"
VERSION = "affilgate@1.0.0"


class AffilError(Exception):
    """A stated refusal — never a silent fallback."""


ADAPTER_CANNED = "stdlib-canned"
ADAPTER_LIVE = "affilgate-live"

# The affiliate network, four-eyes ratified (ADR-0119). Level: spoke
# (refers up) or hub (receives referrals).
AFFILIATES = {
    "aff-oluyole-diagnostics": {
        "name": "Oluyole Diagnostics, Ibadan",
        "level": "hub",
        "lga": "Ibadan North",
        "state": "Oyo",
        "services": ["xray", "ultrasound", "lab"],
        "ratified_by": ("net-amina", "ops-tobi"),
    },
    "aff-ayetoro-clinic": {
        "name": "Ayetoro Community Clinic",
        "level": "spoke",
        "lga": "Yewa North",
        "state": "Ogun",
        "services": ["referral-only"],
        "ratified_by": ("net-amina", "ops-tobi"),
    },
    "aff-moniya-health-post": {
        "name": "Moniya Health Post",
        "level": "spoke",
        "lga": "Akinyele",
        "state": "Oyo",
        "services": ["sample-collection"],
        "ratified_by": ("net-amina", "ops-tobi"),
    },
}

# Turnaround SLAs as data: referral result back to the spoke within
# SLA_HOURS. A breach escalates; it never averages away.
SLA_HOURS = 48.0

POSTURE = {
    "fabricates_affiliates": False,
    "verifies_without_four_eyes": False,
    "silent_sla_breach": False,
    "bills_unverified": False,
    "auto_accredits": False,
    "shares_phi": False,
    "sells_referral_data": False,
}

ADOPTERS = ("packages/referral",)
ADOPTED_FROM_BIRTH = "wave 55 (ADR-0119)"
ADOPTION_SCOPE = (
    "census scope stated: adopters are the estate's referral-network "
    "packages that register and verify affiliates through affilgate; "
    "live partner onboarding is out of scope — stated "
    "live-network-unverified until an operator pins it four-eyes")


def _refuse(msg: str) -> None:
    raise AffilError(msg)


def assert_affiliate(aff_id) -> str:
    if isinstance(aff_id, bool) or not isinstance(aff_id, str):
        _refuse("an affiliate id is a string, not a bool/prose")
    if not aff_id or not aff_id.strip():
        _refuse("an empty affiliate id is not a clinic — absence is "
                "not a value")
    if aff_id not in AFFILIATES:
        _refuse("unknown affiliate %r — absence is not a value; "
                "candidates: %s" % (aff_id, ", ".join(sorted(AFFILIATES))))
    return aff_id


def get_affiliate(aff_id, registry=AFFILIATES) -> dict:
    if isinstance(aff_id, bool) or not isinstance(aff_id, str) \
            or not aff_id.strip():
        _refuse("an affiliate id is a string, not a bool/prose")
    entry = registry.get(aff_id)
    if entry is None:
        _refuse("unknown affiliate %r — absence is not a value; "
                "candidates: %s" % (aff_id, ", ".join(sorted(registry))))
    if len(entry.get("ratified_by") or ()) < 2:
        _refuse("affiliate %r is unratified — four eyes, not two"
                % (aff_id,))
    return {"id": aff_id, **entry,
            "ratified_by": tuple(entry["ratified_by"])}


def propose_affiliate(aff_id, entry, *, proposer, registry=None) -> dict:
    if registry is None:
        registry = AFFILIATES
    if not isinstance(aff_id, str) or not aff_id.startswith("aff-"):
        _refuse("an affiliate id names a clinic: aff-<name> — got %r"
                % (aff_id,))
    if aff_id in registry:
        _refuse("affiliate %r already registered — a duplicate is "
                "not a proposal" % (aff_id,))
    if not isinstance(proposer, str) or not proposer.strip():
        _refuse("a proposal without a named proposer is gossip — "
                "absence is not a value")
    missing = [k for k in ("name", "level", "lga", "state", "services")
               if k not in entry]
    if missing:
        _refuse("affiliate entry missing %s — absence is not a value"
                % (missing,))
    if entry.get("level") not in ("hub", "spoke"):
        _refuse("unknown level %r — a clinic is a hub or a spoke; "
                "absence is not a value" % (entry.get("level"),))
    return {"id": aff_id, "draft": True, "proposed_by": proposer,
            "entry": dict(entry), "applies": False}


def ratify_affiliate(proposal, *, ratifier, registry=None) -> dict:
    if registry is None:
        registry = AFFILIATES
    if not proposal.get("draft"):
        _refuse("only a DRAFT proposal can be ratified — a live "
                "registry is never edited in place")
    if ratifier == proposal.get("proposed_by"):
        _refuse("self-ratification refused — four eyes, not two")
    entry = dict(proposal["entry"])
    entry["ratified_by"] = (proposal["proposed_by"], ratifier)
    registry[proposal["id"]] = entry
    return {"id": proposal["id"], **entry,
            "ratified_by": tuple(entry["ratified_by"])}


def assert_sla_hours(hours) -> float:
    if isinstance(hours, bool) or not isinstance(hours, (int, float)):
        _refuse("an SLA is a number, not a bool/prose")
    if hours <= 0:
        _refuse("a non-positive SLA protects no one — absence is "
                "not a value")
    return float(hours)


def register_referral(spoke_id, hub_id, *, adapter=ADAPTER_CANNED,
                      commit=False) -> dict:
    """Compute a DRAFT referral registration between two ratified
    affiliates. A spoke never refers to a spoke; commit refuses."""
    spoke = get_affiliate(spoke_id)
    hub = get_affiliate(hub_id)
    if spoke["level"] != "spoke":
        _refuse("%s is a %s — only a spoke refers up" %
                (spoke_id, spoke["level"]))
    if hub["level"] != "hub":
        _refuse("%s is a %s — only a hub receives referrals" %
                (hub_id, hub["level"]))
    if commit:
        _refuse("commit refused — referral registrations are "
                "DRAFT-only; a live referral is a clinical act with "
                "a patient, not a computation")
    if adapter == ADAPTER_LIVE:
        _refuse("live-network-unverified: the partner onboarding "
                "network is stated unverified until an operator pins "
                "it four-eyes; never a silent fallback")
    if adapter != ADAPTER_CANNED:
        _refuse("unknown adapter %r — absence is not a value"
                % (adapter,))
    plan = {
        "spoke": spoke_id,
        "hub": hub_id,
        "services": [s for s in hub["services"] if s != "referral-only"],
        "sla_hours": SLA_HOURS,
        "adapter": ADAPTER_CANNED,
        "draft": True,
    }
    plan["plan_sha256"] = hashlib.sha256(json.dumps(
        plan, sort_keys=True, separators=(",", ":")).encode()
        ).hexdigest()
    return plan


def verify_turnaround(referral_plan, elapsed_hours, *, reporter,
                      auditor) -> dict:
    """Four-eyes SLA verification. A breach ESCALATES naming
    delta_hours; overridden is always False."""
    if not isinstance(referral_plan, dict) \
            or "sla_hours" not in referral_plan:
        _refuse("a turnaround without a plan is gossip — absence "
                "is not a value")
    elapsed = assert_sla_hours(elapsed_hours) if elapsed_hours else \
        _refuse("missing elapsed hours — absence is not a value")
    for who in (reporter, auditor):
        if not isinstance(who, str) or not who.strip():
            _refuse("verification without named parties is gossip")
    if reporter == auditor:
        _refuse("self-audit refused — four eyes, not two")
    sla = referral_plan["sla_hours"]
    breached = elapsed > sla
    return {
        "spoke": referral_plan["spoke"],
        "hub": referral_plan["hub"],
        "elapsed_hours": elapsed,
        "sla_hours": sla,
        "within_sla": not breached,
        "escalated": breached,
        "delta_hours": round(elapsed - sla, 2) if breached else 0.0,
        "reporter": reporter,
        "auditor": auditor,
        "overridden": False,
    }


def census() -> dict:
    return {
        "package": "affilgate",
        "version": __version__,
        "affiliates": sorted(AFFILIATES),
        "affiliate_count": len(AFFILIATES),
        "hubs": sorted(a for a in AFFILIATES
                       if AFFILIATES[a]["level"] == "hub"),
        "spokes": sorted(a for a in AFFILIATES
                         if AFFILIATES[a]["level"] == "spoke"),
        "sla_hours": SLA_HOURS,
        "adapters": [ADAPTER_LIVE, ADAPTER_CANNED],
        "adapter_declared": ADAPTER_CANNED,
        "live_status": "live-network-unverified",
        "posture": dict(POSTURE),
        "adopters": list(ADOPTERS),
        "adopter_count": len(ADOPTERS),
        "adopted_from_birth": ADOPTED_FROM_BIRTH,
        "scope": ADOPTION_SCOPE,
    }


__all__ = ["AffilError", "VERSION", "ADAPTER_CANNED", "ADAPTER_LIVE",
           "AFFILIATES", "SLA_HOURS", "POSTURE", "ADOPTERS",
           "ADOPTED_FROM_BIRTH", "assert_affiliate", "get_affiliate",
           "propose_affiliate", "ratify_affiliate", "register_referral",
           "verify_turnaround", "census"]
