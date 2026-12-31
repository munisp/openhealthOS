# ADR-0130: Schema-scan to approved-map — a scan proposes, a human approves

**Status:** Accepted — 2026-12-31 · **Wave:** 66 · **Ledger row:** 271

## Context

Agentic data tooling (the PJI 2.6.0 direction) increasingly scans source schemas and
auto-generates field mappings into canonical models. Useful — and dangerous: a
generated mapping that no human approved silently decides what your data means. An
unmapped column dropped without a word is data loss dressed as automation.

The platform already refuses unapproved writes (writegate), unreviewed AI output
(reviewgate/fieldreview), and unmapped de-id columns (pseudgate passes them through
NAMED). The same doctrine was missing at the schema-mapping seam.

## Decision

Ship `schemagate@1.0.0` as a stdlib-only rail (ADR-0005) with these invariants:

- **Field sources are four-eyes closed data.** Three ratified sources —
  `clarity-extract`, `fhir-ips`, `csv-admit` — each with declared target fields.
  Unknown sources refuse naming candidates; unratified sources refuse ("four eyes,
  not two").
- **A scan PROPOSES, never applies.** Observed columns are DECLARED data; each is
  matched to a ratified target field by exact name or NAMED as unmapped. The
  proposal is DRAFT — `applied` is always False.
- **Approval is per column by a named human.** Approving a column the scan never
  observed refuses naming it; unapproved columns are NAMED in the approved map.
- **A map carrying any unapproved column REFUSES to apply** and names every one.
- **Applying touches only approved fields.** Every row column outside the map
  passes through NAMED — `drops_columns_silently` is False. An approved field
  ABSENT from the row refuses.
- **POSTURE 7 × False:** maps_unapproved_fields, invents_columns,
  drops_columns_silently, rewrites_values, crawls_live_schemas_without_operator,
  auto_graduates_maps, sells_schemas.
- Live schema crawls are stated unverified (amber), never a silent fallback.

## Adoption

`datasetforge.schema_map_report()` computes THROUGH schemagate from the rail's
demo wave — a seam unadopted by its own estate is decoration.

## Consequences

- `SchemaProof` demo: 8 drills [g×5, amber(live-schema-crawl-unverified), g×2],
  sha256-stamped payload at `apps/pwa/schemaproof.json`, screenshot-verified board.
- The agentic-schema seam now matches the estate's write/review/de-id doctrine:
  agents propose, named humans approve, absence is named.
