"""ToolProof demo (ADR-0105): the governed tool-call rail — MedGemma
2's native tool calling answered. Generated tool calls PROPOSE; the
governed registry GATES. An ungoverned tool surface in a clinical
platform is how a helpful agent becomes an unaccountable writer.

Eight drills:
1. read-tools-serve-deterministic — the pinned facility-tools-v1
   registry serves two read calls through the gate, twice,
   byte-identical; results are registry data, not model output.
2. write-tools-pend-never-execute — a write call returns PENDING and
   its function is never executed: machines propose, people commit;
   the audit chain records the pend and verifies.
3. deny-by-default-unknown-actor — an unlisted actor is denied
   naming the reason; the denial is hash-chained like any outcome.
4. deny-by-default-unknown-tool — an unknown tool is denied naming
   the tool; an unlisted tool failing open is how temporary
   capabilities become permanent shadow ones.
5. structured-errors-named-together — a call missing TWO required
   args returns BOTH in one error list, never one-at-a-time: an
   agent repairing one reason per retry is how error storms start.
6. live-tool-calling-unverified (amber) — MedGemma 2's tool-calling
   weights are operator-supplied and absent in the suite; the canned
   path is verified, the live tier unverified — stated amber, never
   silently green.
7. adoption-real-medgemma-tool-call — the estate adoption is real:
   medgemma@1.4.0's tool-call-draft proposes three calls THROUGH
   this registry at execution time — two reads serve, the write
   pends, the audit chain verifies.
8. census — the registry reports posture, vocabularies, adopters,
   and adoption scope as computed data.
"""

import hashlib
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "payloadio"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "mcptools"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "inferlock"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "medgemma"))

import payloadio  # noqa: E402
import mcptools  # noqa: E402
import medgemma  # noqa: E402
from inferlock import ArtifactRegistry  # noqa: E402

DEMO_VERSION = "toolproof-demo@1.0.0"
CLOCK = "2026-12-06T00:00:00Z"
OUT = os.path.join(
    os.path.dirname(__file__), "..", "..", "apps", "pwa", "toolproof.json"
)

MECHANISM = {
    "name": "mcptools-governed-tool-surface",
    "port": "packages/mcptools",
    "engine": "stdlib-exact — deny-by-default registry, risk classes, "
              "hash-chained audit; no seed because there is no "
              "randomness",
    "pattern": "MedGemma 2 native tool calling (2026-12-03) answered: "
               "generated tool calls propose, the governed registry "
               "gates",
    "adopted_by": "medgemma@1.4.0 tool-call-draft — first site, from "
                  "the rail's demo wave",
}

TRUTH = {
    "drill_names": [
        "read-tools-serve-deterministic",
        "write-tools-pend-never-execute",
        "deny-by-default-unknown-actor",
        "deny-by-default-unknown-tool",
        "structured-errors-named-together",
        "live-tool-calling-unverified",
        "adoption-real-medgemma-tool-call",
        "census",
    ],
    "severities": ["green", "green", "green", "green", "green", "amber",
                   "green", "green"],
}


def _stamp(body):
    body["sha256"] = hashlib.sha256(json.dumps(
        body, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    return body


def _registry():
    """The fixture registry used by the rail drills: two read tools
    with deterministic results and one write tool that counts its own
    executions — proof the write function NEVER runs."""
    executed = {"writes": 0}
    reg = mcptools.ToolRegistry(actors=("medgemma-draft",))
    reg.register(
        "fhir-patient-read",
        description="Read a pinned patient summary",
        risk="read", required_args=("patient_ref",),
        fn=lambda args: {"patient_ref": args["patient_ref"],
                         "name": "Amina O.", "age_years": 47,
                         "conditions": ["hypertension"]})
    reg.register(
        "bed-census-read",
        description="Read the pinned bed census for a ward",
        risk="read", required_args=("ward",),
        fn=lambda args: {"ward": args["ward"], "beds": 24,
                         "occupied": 19, "available": 5})

    def _write(args):
        executed["writes"] += 1
        return {"NEVER": "executed"}

    reg.register(
        "fhir-observation-write",
        description="Propose an observation write (pends to a human "
                    "reviewer)",
        risk="write",
        required_args=("patient_ref", "code", "value"),
        fn=_write)
    return reg, executed


def _drill_read_tools_serve_deterministic():
    """Two read calls serve through the gate, twice, byte-identical;
    results are registry data, not model output."""
    def _run():
        reg, _ = _registry()
        return [reg.call("fhir-patient-read", actor="medgemma-draft",
                         args={"patient_ref": "p-0042"}),
                reg.call("bed-census-read", actor="medgemma-draft",
                         args={"ward": "ward-b"})]
    first, second = _run(), _run()
    same = json.dumps(first, sort_keys=True) == json.dumps(
        second, sort_keys=True)
    good = (same and all(o["status"] == "ok" for o in first)
            and first[0]["result"]["name"] == "Amina O."
            and first[1]["result"]["available"] == 5)
    return {
        "name": "read-tools-serve-deterministic",
        "fate": "green" if good else "red",
        "severity": "green" if good else "red",
        "tools": ["fhir-patient-read", "bed-census-read"],
        "statuses": [o["status"] for o in first],
        "evidence": [
            "fhir-patient-read → %r, bed-census-read → %d available "
            "beds — results are registry data, not model output"
            % (first[0]["result"]["name"],
               first[1]["result"]["available"]),
            "two runs byte-identical; the registry is data, not a "
            "process",
        ],
    }


def _drill_write_tools_pend_never_execute():
    """A write call returns PENDING and its function is never executed;
    the audit chain records the pend and verifies."""
    reg, executed = _registry()
    outcome = reg.call("fhir-observation-write",
                       actor="medgemma-draft",
                       args={"patient_ref": "p-0042",
                             "code": "heart-rate", "value": "112"})
    audit_ok = reg.verify_audit()
    good = (outcome["status"] == "pending"
            and "machines propose, people commit" in outcome["reason"]
            and executed["writes"] == 0 and audit_ok)
    return {
        "name": "write-tools-pend-never-execute",
        "fate": "green" if good else "red",
        "severity": "green" if good else "red",
        "status": outcome["status"],
        "reason": outcome["reason"],
        "write_fn_executions": executed["writes"],
        "audit_verified": audit_ok,
        "evidence": [
            "status %r — %s" % (outcome["status"],
                                outcome["reason"][:72]),
            "write function executions: %d — machines propose, people "
            "commit; the pend is hash-chained and the chain verifies"
            % executed["writes"],
        ],
    }


def _drill_deny_by_default_unknown_actor():
    """An unlisted actor is denied naming the reason; the denial is
    hash-chained like any outcome."""
    reg, _ = _registry()
    outcome = reg.call("fhir-patient-read", actor="rogue-process",
                       args={"patient_ref": "p-0042"})
    good = (outcome["status"] == "denied"
            and "deny by default" in outcome["errors"][0]
            and reg.verify_audit())
    return {
        "name": "deny-by-default-unknown-actor",
        "fate": "green" if good else "red",
        "severity": "green" if good else "red",
        "status": outcome["status"],
        "errors": outcome["errors"],
        "evidence": [
            "unlisted actor 'rogue-process': %s"
            % outcome["errors"][0],
            "the denial is hash-chained like any outcome — a denial "
            "you can't reconstruct is a policy you can't defend",
        ],
    }


def _drill_deny_by_default_unknown_tool():
    """An unknown tool is denied naming the tool; an unlisted tool
    failing open is how temporary capabilities become permanent
    shadow ones."""
    reg, _ = _registry()
    outcome = reg.call("delete-patient-record",
                       actor="medgemma-draft", args={})
    good = (outcome["status"] == "denied"
            and "unknown tool: delete-patient-record"
            in outcome["errors"][0]
            and reg.verify_audit())
    return {
        "name": "deny-by-default-unknown-tool",
        "fate": "green" if good else "red",
        "severity": "green" if good else "red",
        "status": outcome["status"],
        "errors": outcome["errors"],
        "evidence": [
            "unknown tool named: %s" % outcome["errors"][0],
            "an unlisted tool failing open is how temporary "
            "capabilities become permanent shadow ones",
        ],
    }


def _drill_structured_errors_named_together():
    """A call missing TWO required args returns BOTH in one error
    list, never one-at-a-time."""
    reg, _ = _registry()
    outcome = reg.call("fhir-observation-write",
                       actor="medgemma-draft",
                       args={"patient_ref": "p-0042"})
    errors = outcome["errors"][0]
    good = (outcome["status"] == "error"
            and "code" in errors and "value" in errors)
    return {
        "name": "structured-errors-named-together",
        "fate": "green" if good else "red",
        "severity": "green" if good else "red",
        "status": outcome["status"],
        "errors": outcome["errors"],
        "evidence": [
            "both missing args named together: %s" % errors[:96],
            "an agent repairing one reason per retry is how error "
            "storms start — violations come back as a list",
        ],
    }


def _drill_live_tool_calling_unverified():
    """MedGemma 2's tool-calling weights are operator-supplied and
    absent in the suite; the canned path is verified, the live tier
    unverified — stated amber."""
    reg = ArtifactRegistry()
    medgemma.register_artifacts(reg)
    try:
        medgemma.run_task(
            "tool-call-draft", {"registry": "facility-tools-v1"}, reg,
            executor=medgemma.live_executor(), executed_at=CLOCK)
        return {"name": "live-tool-calling-unverified", "fate": "red",
                "severity": "red",
                "evidence": ["live path ran without weights — "
                             "refusal broken"]}
    except medgemma.MedRefusal as exc:
        msg = str(exc)
        good = "weights absent" in msg
        return {
            "name": "live-tool-calling-unverified",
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


def _drill_adoption_real_medgemma_tool_call():
    """The estate adoption is real: medgemma@1.4.0's tool-call-draft
    proposes three calls THROUGH this registry at execution time —
    two reads serve, the write pends, the audit chain verifies."""
    reg = ArtifactRegistry()
    medgemma.register_artifacts(reg)
    run = medgemma.run_task(
        "tool-call-draft", {"registry": "facility-tools-v1"}, reg,
        executed_at=CLOCK)
    direct = medgemma._canned_toolcall_answer()
    c = medgemma.census()["toolcalls"]
    good = (run["task"] == "tool-call-draft"
            and direct["reads_served"] == 2
            and direct["writes_pending"] == 1
            and direct["audit_verified"] is True
            and c["engine"] == "mcptools"
            and c["adopted_from_birth"] == "wave 41 (ADR-0105)")
    return {
        "name": "adoption-real-medgemma-tool-call",
        "fate": "green" if good else "red",
        "severity": "green" if good else "red",
        "task": run["task"],
        "adapter": run["adapter"],
        "reads_served": direct["reads_served"],
        "writes_pending": direct["writes_pending"],
        "audit_verified": direct["audit_verified"],
        "gating_engine": "mcptools:" + mcptools.VERSION,
        "pattern": c["pattern"],
        "evidence": [
            "medgemma run_task tool-call-draft executed; record sha "
            "%s" % run["record"]["output_sha256"][:12],
            "outcomes recomputed through mcptools: %d served, %d "
            "pending, audit verified — calls are gated, never "
            "replayed" % (direct["reads_served"],
                          direct["writes_pending"]),
            "adopter census names engine %r, adopted from birth: %s"
            % (c["engine"], c["adopted_from_birth"]),
        ],
    }


def _drill_census():
    """The census is computed, not asserted: posture, vocabularies,
    adopters, adoption scope."""
    c = mcptools.census()
    p = c["posture"]
    good = (c["risk_classes"] == ["read", "write"]
            and p["unknown_tool_served"] is False
            and p["write_executes"] is False
            and p["unaudited_outcome"] is False
            and p["unlisted_actor_served"] is False
            and c["adopters"] == ["packages/medgemma"])
    return {
        "name": "census",
        "fate": "green" if good else "red",
        "severity": "green" if good else "red",
        "adapter": c["adapter"],
        "version": c["version"],
        "risk_classes": c["risk_classes"],
        "methods": c["methods"],
        "posture": p,
        "adopters": c["adopters"],
        "adopter_count": c["adopter_count"],
        "adopted_from_birth": c["adopted_from_birth"],
        "adoption_scope": c["adoption_scope"],
        "evidence": [
            "adapter %s — risk classes %s, methods %s"
            % (c["adapter"], ", ".join(c["risk_classes"]),
               ", ".join(c["methods"])),
            "adopters: %s; scope: %s"
            % (c["adopters"], c["adoption_scope"][:96]),
        ],
    }


def run_demo() -> dict:
    body = {
        "demo": DEMO_VERSION,
        "generated_at": CLOCK,
        "mechanism": MECHANISM,
        "adapter": mcptools.census(),
        "source": {"truth": TRUTH},
        "drills": [
            _drill_read_tools_serve_deterministic(),
            _drill_write_tools_pend_never_execute(),
            _drill_deny_by_default_unknown_actor(),
            _drill_deny_by_default_unknown_tool(),
            _drill_structured_errors_named_together(),
            _drill_live_tool_calling_unverified(),
            _drill_adoption_real_medgemma_tool_call(),
            _drill_census(),
        ],
        "doctrine": [
            "generated tool calls propose; the governed registry "
            "gates — an ungoverned tool surface is how a helpful "
            "agent becomes an unaccountable writer",
            "deny by default — an unregistered tool or an unlisted "
            "actor denies; an unlisted tool failing open is how "
            "temporary capabilities become permanent shadow ones",
            "machines propose, people commit — a write tool returns "
            "PENDING and its function never executes; the pend "
            "defers to a named human reviewer",
            "structured errors an agent can fix — violations come "
            "back as a list, never one-at-a-time; an agent repairing "
            "one reason per retry is how error storms start",
            "every outcome is audited — allow, deny, pend, and error "
            "are hash-chained; a denial you can't reconstruct is a "
            "policy you can't defend",
            "risk classes are declared data — 'read' serves, 'write' "
            "pends; an undocumented tool is an unaccountable tool",
            "absence is not a value — unknown actor, unknown tool, "
            "and missing args each name their reason",
            "a seam unadopted by its own estate is decoration — "
            "medgemma@1.4.0's tool-call-draft gates calls through "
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
    print("toolproof: %d drills, adapter %s, sha %s -> %s"
          % (len(body["drills"]), body["adapter"]["adapter"],
             body["sha256"][:12], os.path.normpath(OUT)))
    return body


if __name__ == "__main__":
    main()
