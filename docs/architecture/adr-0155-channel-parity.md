# ADR-0155: channel-parity governance (ChanProof)

## Status
Accepted — wave 74.

## Context
The UI/UX estate grew to 200+ pages without governance rails for
accessibility, design tokens, channel parity, shell bundles,
navigation, and worst-case states.

## Decision
4 channels (pwa/whatsapp/ussd/voice) × 5 capabilities as closed four-eyes data; parity COMPUTED; gaps NAMED by channel and capability, never averaged; a channel claiming an undeclared capability REFUSES; live gateway behavior stated unverified; adopted from birth by travelpass vhchannel channel-parity-report.

## Posture (all False)
- `asserts_parity`: False
- `averaged_scores`: False
- `silent_gaps`: False
- `unratified_channels`: False
- `undeclared_capabilities`: False
- `non_deterministic_parity`: False
- `overridden_counts`: False

## Consequences
A world-class claim is now evidence: every surface carries computed
coverage, and every gap is NAMED rather than averaged.
