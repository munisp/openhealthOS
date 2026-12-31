# ADR-0133: Intake accounting is a closed, four-eyes, reconciled ledger

**Status:** accepted · **Wave:** 69 · **Rail:** intakegate@1.0.0

A pipeline can lose entire groups of patients without anyone
noticing a change in the final count. intakegate makes every
source item accounted data: five four-eyes dispositions
(accepted, duplicate, corrupt, identity-hold, quarantined);
a duplicate links to its original evidence and never earns a
second vote; an identity hold waits for a named human and
never auto-merges; the report reconciles counts against the
manifest and names every exception by source id — a
discrepancy refuses, it is never smoothed over.

Posture (all False): loses_source_items, silently_drops_items,
counts_duplicates_twice, unexplained_discrepancies,
auto_merges_identity_holds, processes_corrupt_files,
overridden_reporting. Adopted from birth by docintel
intake-accounting-report.
