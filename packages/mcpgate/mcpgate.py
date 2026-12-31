"""mcpgate — PJI tool descriptor rail (ADR-0145).

A tool the model can call that no human ratified is a backdoor
with a schema. PJI tool descriptors are closed four-eyes data:
name, input keys, and the read-only posture — every tool is
read-only; anything else refuses. Registration happens THROUGH
mcptools, so a write stays PENDING until a human commits.
Drift between descriptor and registration refuses NAMED.
"""

__version__ = "1.0.0"
VERSION = "mcpgate@" + __version__

TOOLS = {
    "pji-cohort-run": {
        "description": "Replay a pinned cohort definition",
        "input_keys": ("definition", "members"),
        "writes": False,
        "ratified_by": ("mcp-yetunde", "mcp-musa")},
    "pji-mention-classify": {
        "description": "Classify a clinical mention's context",
        "input_keys": ("text", "span"),
        "writes": False,
        "ratified_by": ("mcp-nneka", "mcp-sola")},
    "pji-lineage-verify": {
        "description": "Verify a fact's resolvable citations",
        "input_keys": ("fact_id",),
        "writes": False,
        "ratified_by": ("mcp-yetunde", "mcp-nneka")},
}

POSTURE = {
    "unratified_tools": False,
    "write_by_default": False,
    "schema_drift": False,
    "auto_commits": False,
    "non_deterministic_listing": False,
    "hidden_tools": False,
    "overridden_counts": False,
}

ADOPTERS = ("packages/mcptools",)
ADOPTED_FROM_BIRTH = "wave 72 (ADR-0145)"
ADOPTION_SCOPE = "mcptools pji-tool-report — first site, from the rail's demo wave"


class McpGateError(Exception):
    """Every refusal is a reason, never a bare crash."""


def _refuse(msg: str) -> None:
    raise McpGateError("mcpgate refuses: " + msg)


def get_tool(name, registry=TOOLS) -> dict:
    if isinstance(name, bool) or not isinstance(name, str) \
            or not name.strip():
        _refuse("a tool name is a string, not a bool/prose")
    if name not in registry:
        _refuse("unknown tool %r — absence is not a value; "
                "candidates: %s" % (name, sorted(registry)))
    entry = registry[name]
    if len(entry["ratified_by"]) < 2:
        _refuse("tool %r is unratified — four eyes, not two"
                % (name,))
    if entry["writes"]:
        _refuse("tool %r declares writes — PJI tools are "
                "read-only; writes stay PENDING in mcptools"
                % (name,))
    return {"name": name, **entry}


def descriptors(registry=TOOLS) -> dict:
    """Deterministic listing of every ratified descriptor."""
    out = [get_tool(name, registry) for name in sorted(registry)]
    import hashlib as _hl, json as _js
    digest = _hl.sha256(_js.dumps(
        out, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    return {"engine": VERSION, "tools": out,
            "tool_count": len(out),
            "all_read_only": all(not t["writes"] for t in out),
            "registry_digest": digest}


def verify_descriptor(name, observed, registry=TOOLS) -> dict:
    """Compare the ratified descriptor with what a host actually
    registered — drift refuses NAMED."""
    want = get_tool(name, registry)
    if not isinstance(observed, dict):
        _refuse("an observed registration is a dict — absence "
                "is not a value")
    drift = []
    for key in ("input_keys", "writes"):
        if observed.get(key) != want[key]:
            drift.append(key)
    if drift:
        _refuse("descriptor drift %r for tool %r — the "
                "registration is not the ratified data"
                % (sorted(drift), name))
    return {"engine": VERSION, "name": name,
            "drift": [], "status": "VERIFIED"}


def census() -> dict:
    return {"package": "mcpgate",
            "version": __version__,
            "tools": sorted(TOOLS),
            "tool_count": len(TOOLS),
            "posture": dict(POSTURE),
            "adopters": list(ADOPTERS),
            "adopter_count": len(ADOPTERS),
            "adopted_from_birth": ADOPTED_FROM_BIRTH,
            "scope": ADOPTION_SCOPE}
