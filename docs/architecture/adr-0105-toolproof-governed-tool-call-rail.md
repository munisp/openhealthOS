# ADR-0105: ToolProof — generated tool calls propose; the governed registry gates

- Status: accepted
- Date: 2026-12-06
- Wave: 41 (README row 246)

## Context

Waves 38–40 (ADR-0102, ADR-0103, ADR-0104) answered three of MedGemma
2's headline capabilities — grounded QA, MedCalc-style score code, and
multimodal imaging — with verification, computation, and evidence
rails. The remaining headline from the 2026-12-03 release is **native
tool calling**: both the on-device E4B and the hub-tier 26B MoE ship
function calling, which is the capability that turns a drafting model
into an agent that acts on the facility's systems. That capability
raises the governance question every agent surface raises: **who
decides what the model may DO?** A generated tool call is an action
proposal — and an ungoverned tool surface in a clinical platform is
how a helpful agent becomes an unaccountable writer.

The estate already owns the answer: the mcptools governed tool surface
(ADR-0060) — deny by default, read/write risk classes, write tools
pending to a human, hash-chained audit. But mcptools predates the
demo-surface doctrine: no stamped payload, no board, no proofindex
registration, no census. **A seam unadopted by its own estate is
decoration** — and an unobserved rail is a rail nobody can verify.

## Decision

1. **Generated tool calls PROPOSE; the governed registry GATES.** The
   estate adopts MedGemma 2's native tool calling as a DRAFT task
   whose calls are validated and executed (or pended, or denied)
   through the mcptools registry at execution time — never executed
   by the model's own runtime. UNKNOWN_TOOL_SERVED=False,
   WRITE_EXECUTES=False, UNAUDITED_OUTCOME=False,
   UNLISTED_ACTOR_SERVED=False are pinned as census data.
2. **Deny by default.** An unregistered tool or an unlisted actor
   denies, naming the reason. An unlisted tool failing open is how
   temporary capabilities become permanent shadow ones.
3. **Machines propose, people commit.** A write tool returns PENDING
   and its function never executes; the pend defers to a named human
   reviewer through writegate (ADR-0062's law, in miniature).
4. **Structured errors an agent can fix.** Violations come back as a
   list, never one-at-a-time — an agent repairing one reason per
   retry is how error storms start.
5. **Every outcome is audited.** Allow, deny, pend, and error are
   hash-chained; a denial you can't reconstruct is a policy you can't
   defend.
6. **Adopted from the demo wave.** medgemma@1.4.0's tool-call-draft
   task (min_tier mobile-4b, draft-only) is the registry's FIRST LLM
   adopter: the canned executor builds the pinned facility-tools-v1
   registry (two read tools with deterministic canned results, one
   write tool), proposes the fixture's three calls as the
   "medgemma-draft" actor, and returns gated outcomes at execution
   time — two reads serve, the write pends, the audit chain
   verifies. The adoption scope is stated: medgemma is the estate's
   only LLM task emitting tool calls; agentwrite and writegate route
   through the registry directly.

## Alternatives refused

- **A new MCP client library** — refused for dependency purity, not
  licence (ADR-0005): the governance is the product; the stdio
  JSON-RPC transport is thin on purpose. Stdlib newline-delimited
  JSON-RPC 2.0 (tools/list, tools/call) is the whole seam — any
  MCP-style client can attach.
- **Executing write tool calls directly** — refused: a write that
  executes without a human is agentgate's RequireApproval law broken;
  writes pend, always.
- **One-error-at-a-time responses** — refused: structured error LISTS
  are the difference between an agent that repairs and an error
  storm.

## Consequences

- packages/mcptools gains census() (adapter, version, risk classes,
  methods, posture, adopters, adoption scope as data) — behaviour of
  the registry itself is unchanged.
- toolproof-demo@1.0.0 ships eight deterministic drills (severities
  green ×5, amber live-tool-calling-unverified, green ×2) →
  apps/pwa/toolproof.json → apps/pwa/toolproof.html, registered in the
  proof index (51 payloads: compact ×43, spaced-utf8 ×8), the refresh
  rail (44 recipes: 39 file-kind), and the meta gate (44 exporters).
- medgemma@1.4.0 gains the tool-call-draft task, the TOOLCALLS block,
  the canned fixture (three calls: two reads + one write), and the
  census toolcalls block; medproof-demo@1.4.0.
- Suite: 4,022 → 4,037 passed; the six freshness reds pre-commit are
  the wave-internal disk-vs-HEAD semantics (twenty-first
  confirmation); post-commit green.
