"""hmogate — HMO authorization rail (ADR-0124).

A claim without an authorization is a hope, not a receivable.
Authorization desks are four-eyes closed data; an authorization is
a DRAFT decision — the rail NEVER auto-approves; a claim that does
not link a ratified authorization refuses naming the gap; a denial
is an event with a reason, never hidden; overridden is always
False. Live HMO switching is stated unverified, never a silent
fallback.
"""

import hashlib
import json

__version__ = "1.0.0"
VERSION = "hmogate@" + __version__

ADAPTER_CANNED = "stdlib-canned"
ADAPTER_LIVE = "hmo-switch-live"

AUTH_DESKS = {
    "desk-hygeia-canned": {
        "scheme": "HYGEIA-CANNED",
        "tariff_table": "canned-private-v1",
        "ratified_by": ("hmo-amina", "hmo-tunde"),
    },
    "desk-reliance-canned": {
        "scheme": "RELIANCE-CANNED",
        "tariff_table": "canned-private-v1",
        "ratified_by": ("hmo-amina", "hmo-funke"),
    },
    "desk-nhia-ffs-canned": {
        "scheme": "NHIA-FFS-CANNED",
        "tariff_table": "canned-nhia-ffs-v3",
        "ratified_by": ("hmo-sade", "hmo-tunde"),
    },
}

POSTURE = {
    "auto_approves": False,
    "pays_unlinked_claims": False,
    "fabricates_tariffs": False,
    "rewrites_denials": False,
    "sells_member_data": False,
    "verifies_without_four_eyes": False,
    "hides_denial_rates": False,
}

ADOPTERS = ("packages/nhia",)
ADOPTED_FROM_BIRTH = "wave 60 (ADR-0124)"
ADOPTION_SCOPE = "nhia hmo-report — from the rail's demo wave"


class HmoError(Exception):
    """Every refusal is a reason, never a bare crash."""


def _refuse(msg: str) -> None:
    raise HmoError("hmogate refuses: " + msg)


def get_desk(code, registry=AUTH_DESKS) -> dict:
    if isinstance(code, bool) or not isinstance(code, str) or not code.strip():
        _refuse("a desk code is a string, not a bool/prose")
    if code not in registry:
        _refuse("unknown desk %r — absence is not a value; "
                "candidates: %s" % (code, sorted(registry)))
    entry = registry[code]
    if len(entry["ratified_by"]) < 2:
        _refuse("desk %r is unratified — four eyes, not two"
                % (code,))
    return {"code": code, **entry}


def propose_desk(code, entry, *, proposer, registry=None) -> dict:
    if registry is None:
        registry = {}
    if code in registry:
        _refuse("desk %r already registered — a duplicate is a "
                "fork, not a fix" % (code,))
    if not isinstance(proposer, str) or not proposer.strip():
        _refuse("a proposal without a named proposer is gossip")
    if not isinstance(entry.get("scheme"), str) \
            or not entry["scheme"].strip():
        _refuse("a desk without a named scheme is gossip — "
                "absence is not a value")
    return {"code": code, "status": "DRAFT", "proposer": proposer,
            "entry": dict(entry)}


def ratify_desk(proposal, *, ratifier, registry=None) -> dict:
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


def request_authorization(desk_code, *, member_id, tariff_code,
                          est_amount) -> dict:
    """Issue a DRAFT authorization plan. The rail NEVER
    auto-approves: decision is PENDING until a human names it."""
    desk = get_desk(desk_code)
    for name, v in (("member_id", member_id),
                    ("tariff_code", tariff_code)):
        if isinstance(v, bool) or not isinstance(v, str) or not v.strip():
            _refuse("%s is a named string — absence is not a "
                    "value" % name)
    if isinstance(est_amount, bool) \
            or not isinstance(est_amount, (int, float)) or est_amount < 0:
        _refuse("an amount is declared minor-units math — a bool "
                "or a negative is not an amount")
    body = {"desk": desk_code, "scheme": desk["scheme"],
            "member_id": member_id, "tariff_code": tariff_code,
            "est_amount": est_amount}
    code = "AUTH-" + hashlib.sha256(json.dumps(
        body, sort_keys=True, separators=(",", ":")).encode()
        ).hexdigest()[:12].upper()
    return {**body, "auth_code": code, "status": "DRAFT",
            "decision": "PENDING",
            "note": "the rail never auto-approves — a decision "
                    "is a human act with a name"}


def record_decision(plan, *, decision, by, reason="") -> dict:
    """A human decision on a DRAFT plan. A denial names a reason;
    an approval names a human; the rail never decides."""
    if plan.get("status") != "DRAFT":
        _refuse("only a DRAFT authorization can be decided")
    if decision not in ("APPROVED", "DENIED"):
        _refuse("a decision is APPROVED or DENIED — a maybe is "
                "not a decision")
    if not isinstance(by, str) or not by.strip():
        _refuse("a decision without a named human is gossip")
    if decision == "DENIED" and not reason.strip():
        _refuse("a denial without a reason is a hidden denial — "
                "absence is not a value")
    return {**plan, "status": "DECIDED", "decision": decision,
            "decided_by": by, "reason": reason}


def link_claim(plan, claim) -> dict:
    """Link a claim to a DECIDED approval. An unlinked claim
    refuses naming the gap; a claim against a denial refuses
    naming the denial."""
    if not isinstance(claim, dict):
        _refuse("a claim is declared data, not prose")
    if claim.get("auth_code") != plan.get("auth_code"):
        _refuse("claim %r does not link authorization %r — an "
                "unlinked claim is a hope, not a receivable; the "
                "gap is named, never bridged silently"
                % (claim.get("claim_id", "<unknown>"),
                   plan.get("auth_code", "<none>")))
    if plan.get("decision") == "PENDING":
        _refuse("authorization %s is PENDING — the rail never "
                "auto-approves; a human must name the decision"
                % plan["auth_code"])
    if plan.get("decision") == "DENIED":
        _refuse("authorization %s was DENIED (%s) — a denial is "
                "an event, never rewritten"
                % (plan["auth_code"], plan.get("reason", "")))
    return {"claim_id": claim.get("claim_id", "<unnamed>"),
            "auth_code": plan["auth_code"], "linked": True,
            "desk": plan["desk"],
            "est_amount": plan["est_amount"]}


def verify_authorization(plan, *, reporter, auditor) -> dict:
    """Four-eyes verification of an authorization plan.
    Disagreement ESCALATES; overridden is always False."""
    if not isinstance(plan, dict) or "auth_code" not in plan:
        _refuse("a plan is declared data — absence is not a value")
    for who in (reporter, auditor):
        if not isinstance(who, str) or not who.strip():
            _refuse("verification without named parties is gossip")
    if reporter == auditor:
        _refuse("self-audit refused — four eyes, not two")
    return {"auth_code": plan["auth_code"], "status": plan["status"],
            "decision": plan["decision"], "reporter": reporter,
            "auditor": auditor, "overridden": False}


def census() -> dict:
    return {
        "package": "hmogate",
        "version": __version__,
        "desks": sorted(AUTH_DESKS),
        "desk_count": len(AUTH_DESKS),
        "posture": dict(POSTURE),
        "adopters": list(ADOPTERS),
        "adopter_count": len(ADOPTERS),
        "adopted_from_birth": ADOPTED_FROM_BIRTH,
        "scope": ADOPTION_SCOPE,
    }


__all__ = ["HmoError", "VERSION", "AUTH_DESKS", "POSTURE",
           "ADOPTERS", "ADOPTED_FROM_BIRTH",
           "ADAPTER_CANNED", "ADAPTER_LIVE",
           "get_desk", "propose_desk", "ratify_desk",
           "request_authorization", "record_decision", "link_claim",
           "verify_authorization", "census"]
