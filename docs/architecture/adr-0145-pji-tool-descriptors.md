# ADR-0145: PJI MCP tool descriptors as closed read-only data — drift refuses named

## Status

Accepted — wave 72 (PJI T23 closure).

## Context

The Patient Journey Intelligence spec asks for MCP tool
exposure (T23): cohort-run, mention-classify, and
lineage-verify tools described to hosts. The failure modes are
the usual ones: a tool acquires writes silently, a host's
actual registration drifts from the ratified descriptor, or
the listing is non-deterministic. A tool you cannot describe
is a rumor.

## Decision

`mcpgate@1.0.0` — the PJI tool-descriptor rail:

- **Tools are closed four-eyes data** (pji-cohort-run,
  pji-mention-classify, pji-lineage-verify). Unknown and
  unratified tools refuse, naming candidates.
- **PJI tools are read-only.** Any descriptor declaring
  `writes: true` refuses — writes stay PENDING in mcptools.
- **Listings are deterministic.** Descriptors emit in sorted
  order with a stable registry digest — the checksum is the
  contract.
- **Drift refuses NAMED.** Comparing the ratified descriptor
  with a host's observed registration names the drifted keys
  (input_keys, writes) — the registration is not the ratified
  data.
- **Posture, stated:** `unratified_tools`, `write_by_default`,
  `schema_drift`, `auto_commits`, `non_deterministic_listing`,
  `hidden_tools`, `overridden_counts` — all False.
- **Adopted from birth** by mcptools' pji-tool-report.

## Consequences

Every PJI tool registration is verifiable against ratified
data; drift names its keys. Live fidelity against a running
MCP host's actual registrations is stated unverified (amber
drill).
