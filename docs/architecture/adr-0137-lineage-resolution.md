# ADR-0137: Every published fact resolves to its source

**Status:** accepted · **Wave:** 69 · **Rail:** lineagegate@1.0.0

"Any data generated at one point in time needs to be traced
back to its own source." lineagegate requires every published
fact to carry an immutable locator — source version, field
path or page coordinates, processing run, rule or model
version, reviewer action. One orphan blocks the whole
publication and is NAMED; provenance is declared, never
inferred; a fact carries a reference, never embedded source
text. The 100%-resolvable-citations bar is a gate, not a
target.

Posture (all False): publishes_orphans, silent_drop,
mutable_locator, loses_revision_link, infers_provenance,
embeds_source_text, overridden_publication. Adopted from
birth by datasetforge lineage-resolution-report.
