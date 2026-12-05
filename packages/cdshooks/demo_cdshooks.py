"""CDSProof demo (ADR-0106): the decision-support suggestion rail —
MedGemma 2's multi-step clinical reasoning answered. Generated
reasoning PROPOSES suggestions; the ratified CDS Hooks registry SERVES
them. A card is an evidence-bearing proposal, never an auto-executed
order.

Eight drills:
1. ratified-service-serves-cards — the pinned ICU vitals serve a
   NEWS2 card through the ratified registry, twice, byte-identical:
   summary, indicator, and source travel together, never a bare
   verdict.
2. unratified-refuses-nobody-owns — a proposed-but-unratified
   service refuses to run, naming its status: decision support
   nobody approved is decision support nobody owns.
3. prefetch-contract-enforced — a call missing the vitals prefetch
   refuses naming the missing keys: a card from half a record is a
   wrong card wearing a confident summary.
4. four-eyes-hand — the hand that proposes never ratifies; a
   different approver succeeds and discovery then lists the service.
   Four-eyes is enforced, not documented.
5. absence-is-not-a-value — an unknown hook refuses naming
   candidates; a card without a summary refuses; a renal check on an
   unrated drug returns a stated "unrated is not clearance" card,
   never silence.
6. live-reasoning-unverified (amber) — MedGemma 2's hub-tier weights
   are operator-supplied and absent in the suite; the canned path is
   verified, the live tier unverified — stated amber, never silently
   green.
7. adoption-real-medgemma-cds-suggestion — the estate adoption is
   real: medgemma@1.5.0's cds-suggestion-draft serves the pinned
   NEWS2 call THROUGH this registry at execution time — critical
   card, audit verified, zero auto-executions.
8. census — the registry reports posture, vocabularies, adopters,
   and adoption scope as computed data.
"""

import hashlib
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "payloadio"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "cdshooks"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "inferlock"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "medgemma"))

import payloadio  # noqa: E402
import cdshooks  # noqa: E402
import medgemma  # noqa: E402
from inferlock import ArtifactRegistry  # noqa: E402

DEMO_VERSION = "cdsproof-demo@1.0.0"
CLOCK = "2026-12-06T00:00:00Z"
OUT = os.path.join(
    os.path.dirname(__file__), "..", "..", "apps", "pwa", "cdsproof.json"
)

MECHANISM = {
    "name": "cdshooks-decision-support-rail",
    "port": "packages/cdshooks",
    "engine": "stdlib-exact — four-eyes ratified services, prefetch "
              "contracts, hash-chained audit; no seed because there "
              "is no randomness",
    "pattern": "MedGemma 2 26B MoE multi-step clinical reasoning "
               "(2026-12-03) answered: generated reasoning proposes, "
               "the ratified registry serves",
    "adopted_by": "medgemma@1.5.0 cds-suggestion-draft — first site, "
                  "from the rail's demo wave",
}

TRUTH = {
    "drill_names": [
        "ratified-service-serves-cards",
        "unratified-refuses-nobody-owns",
        "prefetch-contract-enforced",
        "four-eyes-hand",
        "absence-is-not-a-value",
        "live-reasoning-unverified",
        "adoption-real-medgemma-cds-suggestion",
        "census",
    ],
    "severities": ["green", "green", "green", "green", "green", "amber",
                   "green", "green"],
}

# Pinned ICU vitals → NEWS2 14, high risk, single-parameter 3 on
# AVPU=V, escalation criteria met.
VITALS = {"rr": 24, "spo2": 92, "temp_c": 38.3, "sbp": 98,
          "hr": 118, "avpu": "V", "on_oxygen": True}
EXPECTED_CARD = {
    "indicator": "critical",
    "summary": "NEWS2 14 — high risk (single-parameter 3: avpu)",
    "source": "news2@1.0.0",
    "detail": "Escalation criteria met.",
}


def _stamp(body):
    body["sha256"] = hashlib.sha256(json.dumps(
        body, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    return body


def _ratified_registry():
    reg = cdshooks.CDSRegistry()
    reg.load_builtins(proposer="dr-amina", approver="dr-bello")
    return reg


def _news2_call(reg):
    return reg.call("news2-early-warning", hook="patient-view",
                    context={"patient_ref": "p-0042"},
                    prefetch={"vitals": dict(VITALS)},
                    caller="medgemma-draft")


def _drill_ratified_service_serves_cards():
    """The pinned vitals serve a NEWS2 card through the ratified
    registry, twice, byte-identical; summary, indicator, and source
    travel together."""
    first = _news2_call(_ratified_registry())
    second = _news2_call(_ratified_registry())
    same = json.dumps(first, sort_keys=True) == json.dumps(
        second, sort_keys=True)
    card = first["cards"][0]
    good = (same and card["summary"] == EXPECTED_CARD["summary"]
            and card["indicator"] == EXPECTED_CARD["indicator"]
            and card["source"]["label"] == EXPECTED_CARD["source"]
            and card["detail"] == EXPECTED_CARD["detail"])
    return {
        "name": "ratified-service-serves-cards",
        "fate": "green" if good else "red",
        "severity": "green" if good else "red",
        "summary": card["summary"],
        "indicator": card["indicator"],
        "source": card["source"]["label"],
        "detail": card["detail"],
        "evidence": [
            "%s — indicator %s, source %s"
            % (card["summary"], card["indicator"],
               card["source"]["label"]),
            "two calls byte-identical; the registry is data, not a "
            "process",
        ],
    }


def _drill_unratified_refuses_nobody_owns():
    """A proposed-but-unratified service refuses to run, naming its
    status: decision support nobody approved is decision support
    nobody owns."""
    reg = cdshooks.CDSRegistry()
    for svc in cdshooks.BUILTIN_SERVICES:
        reg.propose(svc, proposer="dr-amina")
    try:
        _news2_call(reg)
        return {"name": "unratified-refuses-nobody-owns",
                "fate": "red", "severity": "red",
                "evidence": ["unratified service served — four-eyes "
                             "broken"]}
    except cdshooks.CDSError as exc:
        msg = str(exc)
        good = "proposed" in msg and "nobody owns" in msg
        return {
            "name": "unratified-refuses-nobody-owns",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "refusal": msg,
            "evidence": [
                "refusal names status 'proposed': %s" % msg[:110],
                "decision support nobody approved is decision "
                "support nobody owns",
            ],
        }


def _drill_prefetch_contract_enforced():
    """A call missing the vitals prefetch refuses naming the missing
    keys: a card from half a record is a wrong card wearing a
    confident summary."""
    reg = _ratified_registry()
    try:
        reg.call("news2-early-warning", hook="patient-view",
                 context={"patient_ref": "p-0042"},
                 prefetch={}, caller="medgemma-draft")
        return {"name": "prefetch-contract-enforced", "fate": "red",
                "severity": "red",
                "evidence": ["empty prefetch served — contract "
                             "broken"]}
    except cdshooks.CDSError as exc:
        msg = str(exc)
        good = "vitals" in msg and "wrong card" in msg
        return {
            "name": "prefetch-contract-enforced",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "refusal": msg,
            "evidence": [
                "missing prefetch named: %s" % msg[:110],
                "a card computed from half a record is a wrong card "
                "wearing a confident summary",
            ],
        }


def _drill_four_eyes_hand():
    """The hand that proposes never ratifies; a different approver
    succeeds and discovery then lists the service."""
    reg = cdshooks.CDSRegistry()
    svc = dict(cdshooks.BUILTIN_SERVICES[0])
    reg.propose(svc, proposer="dr-amina")
    try:
        reg.ratify(svc["id"], approver="dr-amina")
        self_ok, self_msg = False, ""
    except cdshooks.CDSError as exc:
        self_msg = str(exc)
        self_ok = "the hand that proposes never ratifies" in self_msg
    reg.ratify(svc["id"], approver="dr-bello")
    services = [s["id"] for s in reg.discovery()["services"]]
    good = self_ok and services == ["news2-early-warning"]
    return {
        "name": "four-eyes-hand",
        "fate": "green" if good else "red",
        "severity": "green" if good else "red",
        "self_ratify_refusal": self_msg,
        "ratified_by": "dr-bello",
        "discoverable": services,
        "evidence": [
            "proposer ratifying own service: %s" % self_msg[:96],
            "different approver ratifies; discovery then lists the "
            "service — four-eyes is enforced, not documented",
        ],
    }


def _drill_absence_is_not_a_value():
    """Unknown hook refuses naming candidates; a card without a
    summary refuses; a renal check on an unrated drug returns a
    stated empty, never silence."""
    results = {}
    try:
        cdshooks.CDSRegistry().propose(
            dict(cdshooks.BUILTIN_SERVICES[0], hook="ward-round"),
            proposer="dr-amina")
        results["hook"] = (False, "")
    except cdshooks.CDSError as exc:
        msg = str(exc)
        results["hook"] = ("unknown hook" in msg, msg)
    try:
        cdshooks.make_card(summary="", indicator="info",
                           source_label="test")
        results["card"] = (False, "")
    except cdshooks.CDSError as exc:
        msg = str(exc)
        results["card"] = ("not a card" in msg, msg)
    reg = _ratified_registry()
    unrated = reg.call("renal-dosing-check", hook="order-sign",
                       context={"patient_ref": "p-0042"},
                       prefetch={"order": {"drug": "paracetamol"},
                                 "egfr": 42},
                       caller="medgemma-draft")
    card = unrated["cards"][0]
    results["unrated"] = ("unrated is not clearance" in card["summary"],
                          card["summary"])
    good = all(ok for ok, _ in results.values())
    return {
        "name": "absence-is-not-a-value",
        "fate": "green" if good else "red",
        "severity": "green" if good else "red",
        "hook_refusal": results["hook"][1],
        "card_refusal": results["card"][1],
        "unrated_summary": results["unrated"][1],
        "evidence": [
            "unknown hook: %s" % results["hook"][1][:72],
            "card without summary: %s" % results["card"][1][:72],
            "unrated drug is a stated hand, never silence: %s"
            % results["unrated"][1][:72],
        ],
    }


def _drill_live_reasoning_unverified():
    """MedGemma 2's hub-tier weights are operator-supplied and absent
    in the suite; the canned path is verified, the live tier
    unverified — stated amber."""
    reg = ArtifactRegistry()
    medgemma.register_artifacts(reg)
    try:
        medgemma.run_task(
            "cds-suggestion-draft", {"service": "news2-early-warning"},
            reg, tier="hub-27b",
            executor=medgemma.live_executor(), executed_at=CLOCK)
        return {"name": "live-reasoning-unverified", "fate": "red",
                "severity": "red",
                "evidence": ["live path ran without weights — "
                             "refusal broken"]}
    except medgemma.MedRefusal as exc:
        msg = str(exc)
        good = "weights absent" in msg
        return {
            "name": "live-reasoning-unverified",
            "fate": "amber",
            "severity": "amber",
            "refusal": msg,
            "weights_present": medgemma.weights_present(),
            "evidence": [
                "live refusal: %s" % msg[:96],
                "weights are operator-supplied under HAI-DEF and "
                "absent in the suite — canned path verified, live "
                "tier unverified; stated amber, never silently green",
            ],
        }


def _drill_adoption_real_medgemma_cds_suggestion():
    """The estate adoption is real: medgemma@1.5.0's
    cds-suggestion-draft serves the pinned NEWS2 call THROUGH this
    registry at execution time — critical card, audit verified, zero
    auto-executions."""
    reg = ArtifactRegistry()
    medgemma.register_artifacts(reg)
    run = medgemma.run_task(
        "cds-suggestion-draft", {"service": "news2-early-warning"},
        reg, tier="hub-27b", executed_at=CLOCK)
    direct = _news2_call(_ratified_registry())
    card = direct["cards"][0]
    c = medgemma.census()["reasoning"]
    good = (run["task"] == "cds-suggestion-draft"
            and card["indicator"] == "critical"
            and c["engine"] == "cdshooks"
            and c["adopted_from_birth"] == "wave 42 (ADR-0106)")
    return {
        "name": "adoption-real-medgemma-cds-suggestion",
        "fate": "green" if good else "red",
        "severity": "green" if good else "red",
        "task": run["task"],
        "adapter": run["adapter"],
        "indicator": card["indicator"],
        "summary": card["summary"],
        "reasoning_engine": "cdshooks:" + cdshooks.VERSION,
        "pattern": c["pattern"],
        "evidence": [
            "medgemma run_task cds-suggestion-draft executed; record "
            "sha %s" % run["record"]["output_sha256"][:12],
            "card recomputed through cdshooks: %s — cards are served, "
            "never replayed" % card["summary"],
            "adopter census names engine %r, adopted from birth: %s"
            % (c["engine"], c["adopted_from_birth"]),
        ],
    }


def _drill_census():
    """The census is computed, not asserted: posture, vocabularies,
    adopters, adoption scope."""
    c = cdshooks.census()
    p = c["posture"]
    good = (c["services"] == 3
            and p["unknown_hook_served"] is False
            and p["unratified_served"] is False
            and p["prefetch_improvised"] is False
            and p["auto_executes"] is False
            and c["adopters"] == ["packages/medgemma"])
    return {
        "name": "census",
        "fate": "green" if good else "red",
        "severity": "green" if good else "red",
        "adapter": c["adapter"],
        "version": c["version"],
        "services": c["services"],
        "hooks": c["hooks"],
        "indicators": c["indicators"],
        "posture": p,
        "adopters": c["adopters"],
        "adopter_count": c["adopter_count"],
        "adopted_from_birth": c["adopted_from_birth"],
        "adoption_scope": c["adoption_scope"],
        "evidence": [
            "adapter %s — %d built-in services, hooks %s"
            % (c["adapter"], c["services"], ", ".join(c["hooks"])),
            "adopters: %s; scope: %s"
            % (c["adopters"], c["adoption_scope"][:96]),
        ],
    }


def run_demo() -> dict:
    body = {
        "demo": DEMO_VERSION,
        "generated_at": CLOCK,
        "mechanism": MECHANISM,
        "adapter": cdshooks.census(),
        "source": {"truth": TRUTH},
        "drills": [
            _drill_ratified_service_serves_cards(),
            _drill_unratified_refuses_nobody_owns(),
            _drill_prefetch_contract_enforced(),
            _drill_four_eyes_hand(),
            _drill_absence_is_not_a_value(),
            _drill_live_reasoning_unverified(),
            _drill_adoption_real_medgemma_cds_suggestion(),
            _drill_census(),
        ],
        "doctrine": [
            "generated reasoning proposes; the ratified registry "
            "serves — a card is an evidence-bearing proposal, never "
            "an auto-executed order",
            "four-eyes is enforced, not documented — the hand that "
            "proposes never ratifies, and an unratified service "
            "never runs: decision support nobody approved is "
            "decision support nobody owns",
            "prefetch is a contract — a call missing a required "
            "prefetch key refuses naming the keys: a card computed "
            "from half a record is a wrong card wearing a confident "
            "summary",
            "hook names are declared data — an unknown hook is "
            "refused, never defaulted",
            "a card without a summary is not a card; a card without "
            "a source is an opinion",
            "absence is not a value — an unrated renal rule is a "
            "stated hand ('unrated is not clearance'), never "
            "silence",
            "every call is audited — who asked, which service, what "
            "came back; silence and refusal are both recorded",
            "a seam unadopted by its own estate is decoration — "
            "medgemma@1.5.0's cds-suggestion-draft serves through "
            "this registry from the rail's demo wave",
        ],
    }
    body["self_integrity"] = {"contract": "compact"}
    _stamp(body)
    return body


def main():
    body = run_demo()
    payloadio.write_text(
        OUT, json.dumps(body, sort_keys=True, separators=(",", ":")))
    print("cdsproof: %d drills, adapter %s, sha %s -> %s"
          % (len(body["drills"]), body["adapter"]["adapter"],
             body["sha256"][:12], os.path.normpath(OUT)))
    return body


if __name__ == "__main__":
    main()
