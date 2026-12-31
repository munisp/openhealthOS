"""McpProof demo (ADR-0145): mcpgate's PJI tool-descriptor
rail. Every ratified PJI tool is read-only — a descriptor
declaring writes refuses. Descriptor listings are
deterministic; drift between the ratified descriptor and a
host's actual registration refuses NAMED. Live MCP-host
registration fidelity is stated unverified.

Eight drills:
1. tools-are-closed-four-eyes-data
2. pji-tools-are-read-only
3. descriptors-are-deterministic
4. drift-refuses-named
5. verified-descriptor-round-trips
6. live-mcp-host-registration-unverified (amber)
7. adoption-real-mcptools-pji-tool-report
8. census
"""

import hashlib
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "payloadio"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "mcpgate"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "mcptools"))

import payloadio  # noqa: E402
import mcpgate  # noqa: E402
import mcptools  # noqa: E402

DEMO_VERSION = "mcpproof-demo@1.0.0"
CLOCK = "2026-12-31T00:00:00Z"
OUT = os.path.join(os.path.dirname(__file__), "..", "..", "apps",
                   "pwa", "mcpproof.json")

MECHANISM = {
    "name": "mcpgate-read-only-descriptors",
    "port": "packages/mcpgate",
    "engine": "stdlib-exact — closed read-only registry; drift "
              "refuses named",
    "pattern": "declare, list, verify — a tool you cannot "
               "describe is a rumor",
    "adopted_by": "mcptools pji-tool-report — first site, "
                  "from the rail's demo wave",
}

TRUTH = {
    "drill_names": [
        "tools-are-closed-four-eyes-data",
        "pji-tools-are-read-only",
        "descriptors-are-deterministic",
        "drift-refuses-named",
        "verified-descriptor-round-trips",
        "live-mcp-host-registration-unverified",
        "adoption-real-mcptools-pji-tool-report",
        "census",
    ],
    "severities": ["green", "green", "green", "green", "green",
                   "amber", "green", "green"],
}


def _stamp(body):
    packed = json.dumps(body, sort_keys=True,
                        separators=(",", ":")).encode()
    body["sha256"] = hashlib.sha256(packed).hexdigest()
    return body


def _drill_tools_closed():
    t = mcpgate.get_tool("pji-cohort-run")
    refusal = None
    try:
        mcpgate.get_tool("pji-delete-everything")
    except mcpgate.McpGateError as exc:
        refusal = str(exc)
    good = (len(t["ratified_by"]) >= 2 and refusal is not None
            and "pji-delete-everything" in refusal)
    return {"name": "tools-are-closed-four-eyes-data",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "refusal": refusal,
            "evidence": [
                "the tool registry is closed four-eyes data — "
                "an unknown tool refuses NAMING candidates"]}


def _drill_read_only():
    listed = mcpgate.descriptors()
    rogue = {"rogue-tool": {"writes": True,
                            "input_keys": ("x",),
                            "ratified_by": ("mcp-a", "mcp-b")}}
    refusal = None
    try:
        mcpgate.get_tool("rogue-tool", registry=rogue)
    except mcpgate.McpGateError as exc:
        refusal = str(exc)
    good = (listed["all_read_only"] is True
            and refusal is not None and "read-only" in refusal)
    return {"name": "pji-tools-are-read-only",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "refusal": refusal,
            "evidence": [
                "every ratified PJI tool is read-only — a "
                "descriptor declaring writes refuses; writes "
                "stay PENDING in mcptools"]}


def _drill_descriptors_deterministic():
    a = mcpgate.descriptors()
    b = mcpgate.descriptors()
    good = (a["registry_digest"] == b["registry_digest"]
            and a["tool_count"] == 3)
    return {"name": "descriptors-are-deterministic",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "registry_digest": a["registry_digest"],
            "evidence": [
                "the listing digest is stable across calls — "
                "the checksum is the contract"]}


def _drill_drift_refuses():
    refusal = None
    try:
        mcpgate.verify_descriptor(
            "pji-cohort-run",
            {"input_keys": ("definition",), "writes": False})
    except mcpgate.McpGateError as exc:
        refusal = str(exc)
    good = refusal is not None and "input_keys" in refusal
    return {"name": "drift-refuses-named",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "refusal": refusal,
            "evidence": [
                "a tampered registration refuses NAMING the "
                "drifted keys — the registration is not the "
                "ratified data"]}


def _drill_verified_round_trip():
    tool = mcpgate.get_tool("pji-mention-classify")
    v = mcpgate.verify_descriptor(
        "pji-mention-classify",
        {"input_keys": tool["input_keys"],
         "writes": tool["writes"]})
    good = v["status"] == "VERIFIED" and v["drift"] == []
    return {"name": "verified-descriptor-round-trips",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "verification": v,
            "evidence": [
                "a faithful registration verifies clean — the "
                "gate distinguishes drift from fidelity"]}


def _drill_live_host_unverified():
    return {"name": "live-mcp-host-registration-unverified",
            "fate": "amber",
            "severity": "amber",
            "evidence": [
                "fidelity against a live MCP host's actual "
                "registrations is not independently verified "
                "here — stated, never claimed"]}


def _drill_adoption_real():
    rep = mcptools.pji_tool_report()
    good = (rep["engine"] == "mcpgate:" + mcpgate.VERSION
            and rep["listing"]["tool_count"] == 3
            and rep["listing"]["all_read_only"] is True
            and all(v["status"] == "VERIFIED"
                    for v in rep["verifications"])
            and "input_keys" in rep["drift_refusal"])
    return {"name": "adoption-real-mcptools-pji-tool-report",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "report": rep,
            "evidence": [
                "mcptools lists and verifies every descriptor "
                "THROUGH mcpgate — adopted from birth"]}


def _drill_census():
    c = mcpgate.census()
    good = (c["tool_count"] == 3
            and not any(c["posture"].values()))
    return {"name": "census",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "census": c}


DRILLS = [
    _drill_tools_closed,
    _drill_read_only,
    _drill_descriptors_deterministic,
    _drill_drift_refuses,
    _drill_verified_round_trip,
    _drill_live_host_unverified,
    _drill_adoption_real,
    _drill_census,
]

DOCTRINE = [
    "PJI tools are read-only",
    "a tool you cannot describe is a rumor",
    "drift refuses named — never absorbed",
    "the registry digest is the contract",
    "descriptors are closed four-eyes data",
    "absence is not a value",
]


def run_demo():
    body = {"demo": DEMO_VERSION,
            "generated_at": CLOCK,
            "mechanism": MECHANISM,
            "adapter": mcpgate.census(),
            "source": {"truth": TRUTH},
            "drills": [d() for d in DRILLS],
            "doctrine": DOCTRINE,
            "self_integrity": {"contract": "compact"}}
    return _stamp(body)


def main():
    payload = run_demo()
    payloadio.write_text(OUT, json.dumps(payload, indent=2,
                                         sort_keys=True) + "\n")
    return payload


if __name__ == "__main__":
    main()
