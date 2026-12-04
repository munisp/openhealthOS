# ADR-0093: CSVPath adoption — the estate enforces its own pinned contracts

- Status: accepted
- Date: 2026-12-05
- Wave: 29 (README row 234)
- Refuses: an ingest seam that skips its own validator (decoration); a writer that ships bytes it has not proven against the pinned contract; an int() crash where a named shape violation belongs; a hidden remainder (adoption is census data, never a claim)
- References: ADR-0092 (CSVPath clean-room validation port), ADR-0005 (stdlib-only packages), ADR-0071 (deterministic inference contracts / inferlock), ADR-0080 (proof index), ADR-0081 (refresh rail), ADR-0088 (atomic payload write)

## Context

Wave 28 (ADR-0092) landed the clean-room CSV validator with its adoption
census recorded as data: four existing CSV ingest sites — the graphspike
lakefeed bridge writer, the synthdata golden-dataset writer, the bridge
IO test surface, and the travelpass PSP settlement parser — named with
`adopted=False`, a stated remainder, and a self-retiring amber drill.
The doctrine is explicit: a seam unadopted by its own estate is
decoration. Wave 29 closes the remainder. Adoption here means each site
enforces through the pinned rulesets, not that the sites were edited to
look compliant: the writers prove their own output, and the parser
validates before parsing.

## Decisions

1. **Estate-owned contracts enter the registry as data.** Three new
   rulesets — `graph-nodes@1.0.0`, `graph-edges@1.0.0`, and
   `psp-settlement-csv-v1@1.0.0` — are registered in `csvpath.RULESETS`
   like every other entry: digests derived from the data, artifacts
   registered with inferlock as fmt `ruleset`, licence class
   `compose-only`. Any edit moves the pin and fails loudly. The graph
   rulesets allow extra columns (per-label and per-type properties vary —
   stated); the settlement ruleset does not (a reference contract is
   exact — stated).

2. **Writers prove their own output before bytes reach disk.**
   `lakefeed_bridge.write_csvs` renders each node/edge CSV to a buffer
   and validates it against the pinned `graph-nodes` / `graph-edges`
   rulesets before writing; a non-empty CSV that fails its own contract
   raises `BridgeError` naming the first violation (row, column, rule,
   reason). An empty graph still writes header-only CSVs unvalidated —
   absence is stated, not checked. `synthdata.to_csvs` validates the
   golden dataset's CSVs before returning; a golden dataset that fails
   its own contract refuses loudly via `SynthError`.

3. **The settlement parser validates shape before parsing.**
   `vhpsp._parse_csv_v1` (vhpsp@1.2.0) validates raw settlement bytes
   against the pinned `psp-settlement-csv-v1` ruleset before
   `DictReader` runs. A coerced file — a non-integer `amount_minor`, a
   shifted row, an extra column — refuses with row, column, rule, and
   reason named; never an `int()` crash. Semantic refusals (unknown
   currency, negative amounts, missing keys) stay in vhpsp: the ruleset
   checks shape, the adapter checks semantics — layered refusal.

4. **The test surface pins the writer↔validator contract.**
   `test_bridge_fallback.py` re-reads written CSVs through csvpath and
   demands a pass verdict, and proves a tampered CSV fails with a named
   violation — adoption is enforced where regressions would be caught,
   not only in production code.

5. **The census flips green and stays self-retiring.** `csvpath.ADOPTION`
   records all four sites `adopted=True` with the seam each adopted
   through (`via`), `adopted_count` 4, and a remainder that states zero
   remain — new CSV ingest sites enter the census by name. The
   `adoption-census-complete` demo drill computes its severity from the
   census: any site regressing to `adopted=False` turns it amber again.

6. **csvproof-demo@1.1.0 adds the adopters drill.**
   `adopters-enforce-contract` proves the adoption end-to-end: vhpsp
   refuses a coerced settlement file naming the violation; the synthdata
   golden CSVs pass the pinned graph rulesets; the bridge's written CSVs
   re-read clean. Eight drills, all green — the wave-28 amber is retired
   by adoption, exactly as stated.

## Consequences

- csvpath@1.1.0; vhpsp@1.2.0.
- Ruleset count 3 → 6 (digests and inferlock artifacts derive
  automatically; pins updated same wave).
- The adoption census is complete for the four sites named in wave 28;
  any new CSV ingest site enters the census by name with its adoption
  status, keeping the remainder stated rather than hidden.
- `csvproof-demo@1.1.0`: 8 drills, severities all green.
- README row 234; service worker vhc-shell-v28.
