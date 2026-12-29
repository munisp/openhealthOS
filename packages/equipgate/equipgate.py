"""equipgate — equipment provenance rail (ADR-0123).

A device without provenance is a paperweight with a price tag.
Canonical models are four-eyes closed data; a serial that does not
match the declared pattern is a COUNTERFEIT and refuses naming
candidates; service history is a hash chain — the checksum is the
contract, tampering refuses naming the index; uptime is DECLARED
hours, never estimated, and a breach escalates naming delta.
Live telemetry is stated unverified, never a silent fallback.
"""

import hashlib
import json

__version__ = "1.0.0"
VERSION = "equipgate@" + __version__

ADAPTER_CANNED = "stdlib-canned"
ADAPTER_LIVE = "telemetry-live"

EQUIPMENT = {
    "oxygen-plant-psa-50": {
        "name": "PSA Oxygen Plant 50 Nm3/h",
        "oem": "canned-oem-psa",
        "serial_prefix": "PSA50-",
        "serial_length": 12,
        "uptime_sla_pct": 99.0,
        "ratified_by": ("bio-amina", "bio-tunde"),
    },
    "cold-chain-fridge-tcw2000": {
        "name": "TCW2000 Cold-Chain Fridge",
        "oem": "canned-oem-tcw",
        "serial_prefix": "TCW2-",
        "serial_length": 11,
        "uptime_sla_pct": 98.0,
        "ratified_by": ("bio-amina", "bio-funke"),
    },
    "analyzer-cbc-3diff": {
        "name": "3-Part-Diff CBC Analyzer",
        "oem": "canned-oem-cbc",
        "serial_prefix": "CBC3-",
        "serial_length": 11,
        "uptime_sla_pct": 95.0,
        "ratified_by": ("bio-sade", "bio-tunde"),
    },
}

POSTURE = {
    "fabricates_serials": False,
    "rewrites_history": False,
    "accepts_counterfeit": False,
    "hides_downtime": False,
    "sells_fleet_data": False,
    "verifies_without_four_eyes": False,
    "averages_away_uptime": False,
}

ADOPTERS = ("packages/cmms",)
ADOPTED_FROM_BIRTH = "wave 59 (ADR-0123)"
ADOPTION_SCOPE = "cmms provenance-report — from the rail's demo wave"

GENESIS = "GENESIS"


class EquipError(Exception):
    """Every refusal is a reason, never a bare crash."""


def _refuse(msg: str) -> None:
    raise EquipError("equipgate refuses: " + msg)


def get_model(code, registry=EQUIPMENT) -> dict:
    if isinstance(code, bool) or not isinstance(code, str) or not code.strip():
        _refuse("a model code is a string, not a bool/prose")
    if code not in registry:
        _refuse("unknown model %r — absence is not a value; "
                "candidates: %s" % (code, sorted(registry)))
    entry = registry[code]
    if len(entry["ratified_by"]) < 2:
        _refuse("model %r is unratified — four eyes, not two"
                % (code,))
    return {"code": code, **entry}


def propose_model(code, entry, *, proposer, registry=None) -> dict:
    if registry is None:
        registry = {}
    if code in registry:
        _refuse("model %r already registered — a duplicate is a "
                "fork, not a fix" % (code,))
    if not isinstance(proposer, str) or not proposer.strip():
        _refuse("a proposal without a named proposer is gossip")
    prefix = entry.get("serial_prefix")
    if not isinstance(prefix, str) or not prefix:
        _refuse("a model without a declared serial prefix is "
                "gossip — absence is not a value")
    return {"code": code, "status": "DRAFT", "proposer": proposer,
            "entry": dict(entry)}


def ratify_model(proposal, *, ratifier, registry=None) -> dict:
    if registry is None:
        registry = {}
    if proposal.get("status") != "DRAFT":
        _refuse("only a DRAFT proposal can be ratified")
    if proposal.get("proposer") == ratifier:
        _refuse("self-ratification refused — four eyes, not two")
    if not isinstance(ratifier, str) or not ratifier.strip():
        _refuse("ratification without a named ratifier is gossip")
    code = proposal["code"]
    entry = dict(proposal["entry"])
    entry["ratified_by"] = (proposal["proposer"], ratifier)
    registry[code] = entry
    return {"code": code, "status": "RATIFIED", "entry": entry}


def check_serial(model_code, serial) -> dict:
    """A serial that does not match the declared pattern is a
    COUNTERFEIT — refusal names candidates, never guesses."""
    model = get_model(model_code)
    if isinstance(serial, bool) or not isinstance(serial, str) \
            or not serial.strip():
        _refuse("a serial is a string, not a bool/prose — "
                "absence is not a value")
    if not serial.startswith(model["serial_prefix"]) \
            or len(serial) != model["serial_length"]:
        _refuse("serial %r fails the %r contract — a counterfeit "
                "refuses, naming the prefix %r and length %d"
                % (serial, model_code, model["serial_prefix"],
                   model["serial_length"]))
    return {"model": model_code, "serial": serial,
            "counterfeit": False, "oem": model["oem"]}


def seal_history(serial, events) -> list:
    """Hash-chain a service history. Each event: {"day": int,
    "actor": str, "kind": str}. The checksum is the contract."""
    if isinstance(serial, bool) or not isinstance(serial, str) \
            or not serial.strip():
        _refuse("a serial is a string — absence is not a value")
    if isinstance(events, bool) or not isinstance(events, (list, tuple)):
        _refuse("history is declared data, not a bool/prose")
    chain = []
    prev = GENESIS
    for ev in events:
        if not isinstance(ev, dict):
            _refuse("an event is declared data, not prose")
        for field in ("day", "actor", "kind"):
            if field not in ev:
                _refuse("an event without %r is gossip — absence "
                        "is not a value" % field)
        if isinstance(ev["day"], bool) or not isinstance(ev["day"], int):
            _refuse("an event day is a declared integer — the "
                    "clock is never rewritten")
        for field in ("actor", "kind"):
            if not isinstance(ev[field], str) or not ev[field].strip():
                _refuse("an event %s is a named string — an "
                        "anonymous entry is gossip" % field)
        body = {"serial": serial, "day": ev["day"],
                "actor": ev["actor"], "kind": ev["kind"],
                "prev": prev}
        digest = hashlib.sha256(json.dumps(
            body, sort_keys=True,
            separators=(",", ":")).encode()).hexdigest()
        chain.append({**body, "sha256": digest})
        prev = digest
    return chain


def verify_history(chain) -> dict:
    """Re-verify a sealed chain; tampering refuses naming the
    FIRST index where the checksum contract breaks."""
    if isinstance(chain, bool) or not isinstance(chain, (list, tuple)) \
            or not chain:
        _refuse("a chain is declared data — absence is not a value")
    prev = GENESIS
    for idx, link in enumerate(chain):
        if not isinstance(link, dict):
            _refuse("link %d is prose, not data" % idx)
        body = {k: link.get(k) for k in
                ("serial", "day", "actor", "kind", "prev")}
        if body["prev"] != prev:
            _refuse("link %d breaks the chain — the checksum is "
                    "the contract" % idx)
        digest = hashlib.sha256(json.dumps(
            body, sort_keys=True,
            separators=(",", ":")).encode()).hexdigest()
        if digest != link.get("sha256"):
            _refuse("link %d was rewritten — the checksum is the "
                    "contract; history is never edited" % idx)
        prev = digest
    return {"links": len(chain), "intact": True}


def compute_uptime(model_code, *, down_hours, window_hours) -> dict:
    """Uptime from DECLARED hours; a breach escalates naming
    delta_pct, never averaged away."""
    model = get_model(model_code)
    for name, v in (("down_hours", down_hours),
                    ("window_hours", window_hours)):
        if isinstance(v, bool) or not isinstance(v, (int, float)) \
                or v < 0:
            _refuse("%s is declared non-negative hours — absence "
                    "is not a value" % name)
    if window_hours == 0:
        _refuse("a zero window measures nothing — absence is not "
                "a value")
    if down_hours > window_hours:
        _refuse("downtime exceeds the window — the clock is never "
                "rewritten")
    pct = round(100.0 * (window_hours - down_hours) / window_hours, 4)
    sla = model["uptime_sla_pct"]
    delta = round(sla - pct, 4)
    return {"model": model_code, "uptime_pct": pct,
            "sla_pct": sla, "within_sla": pct >= sla,
            "delta_pct": delta if delta > 0 else 0.0,
            "escalated": pct < sla}


def verify_uptime(model_code, *, down_hours, window_hours,
                  reporter, auditor) -> dict:
    """Four-eyes verification of uptime. Disagreement ESCALATES
    naming delta_pct; overridden is always False."""
    computed = compute_uptime(model_code, down_hours=down_hours,
                              window_hours=window_hours)
    for who in (reporter, auditor):
        if not isinstance(who, str) or not who.strip():
            _refuse("verification without named parties is gossip")
    if reporter == auditor:
        _refuse("self-audit refused — four eyes, not two")
    return {**computed, "reporter": reporter, "auditor": auditor,
            "overridden": False}


def census() -> dict:
    return {
        "package": "equipgate",
        "version": __version__,
        "models": sorted(EQUIPMENT),
        "model_count": len(EQUIPMENT),
        "posture": dict(POSTURE),
        "adopters": list(ADOPTERS),
        "adopter_count": len(ADOPTERS),
        "adopted_from_birth": ADOPTED_FROM_BIRTH,
        "scope": ADOPTION_SCOPE,
    }


__all__ = ["EquipError", "VERSION", "EQUIPMENT", "POSTURE",
           "ADOPTERS", "ADOPTED_FROM_BIRTH", "GENESIS",
           "ADAPTER_CANNED", "ADAPTER_LIVE",
           "get_model", "propose_model", "ratify_model",
           "check_serial", "seal_history", "verify_history",
           "compute_uptime", "verify_uptime", "census"]
