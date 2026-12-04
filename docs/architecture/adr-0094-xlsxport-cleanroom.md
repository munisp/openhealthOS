# ADR-0094: XLSXPort — the workbook bridge adopted from birth

- Status: accepted
- Date: 2026-12-05
- Wave: 30 (README row 235)
- Refuses: a wheel where the stdlib suffices (dependency purity, ADR-0005); a guessed sheet (multi-sheet workbooks refuse and name their candidates); formula evaluation (a validator is not a spreadsheet engine — cached values are used and stated, uncached formulas are absence named); legacy format sniffing (.xls OLE2 and .xlsb are operator-converts-upstream); silent date coercion (Excel serials pass through and fail ISO rules named, never converted); a bridge born unadopted (a seam unadopted by its own estate is decoration)
- References: ADR-0092 (CSVPath clean-room validation port), ADR-0093 (CSVPath adoption), ADR-0005 (stdlib-only packages), ADR-0071 (deterministic inference contracts / inferlock), ADR-0080 (proof index), ADR-0081 (refresh rail), ADR-0088 (atomic payload write)

## Context

Ministries and facilities hand the estate Excel workbooks, not just CSV.
Wave 28 (ADR-0092) refused the LGPL csvpath library and re-implemented
CSV validation in the stdlib; wave 29 (ADR-0093) closed the adoption
census across the four existing CSV ingest sites. openpyxl (MIT) would
satisfy the licence doctrine but not ADR-0005's dependency purity: a
wheel would demand another amendment, and XLSX is a ZIP of XML — the
stdlib (zipfile + xml.etree) is the whole reader. The bridge therefore
arrives as a clean-room port from the first byte, and — unlike the
wave-28 sites — it is born adopted: its rows validate through csvpath's
pinned rulesets from birth. The adoption census gains its fifth site
without ever recording a remainder for it.

## Decisions

1. **openpyxl is refused for dependency purity, not licence.** The MIT
   licence is clean; the dependency is not. ADR-0005 pins the estate to
   stdlib-only packages, and a ZIP of XML needs no wheel. The refusal is
   pinned as data (`REFUSED_DEPENDENCY`) so the reason travels with the
   census, never implied by code.

2. **The sheet is declared, never guessed.** `validate(data, ruleset,
   sheet=None)` refuses a multi-sheet workbook without a declared sheet
   and names the candidates; a declared-but-absent sheet refuses naming
   the inventory; a single-sheet workbook resolves implicitly with the
   selection stated in the report (`sheet_selection`). The sheet
   inventory is read from `workbook.xml` plus its relationships — read,
   never inferred.

3. **Formulas are never evaluated.** `EVALUATES_FORMULAS = False` is
   data. A formula cell's cached value is read and stated; a formula
   cell with no cached value resolves to absence — and absence is not a
   value, so the `not_empty` rule names it by row and column. A
   validator is not a spreadsheet engine; evaluation belongs to the
   producing application, never to the ingest rail.

4. **Legacy formats refuse with the doctrine named.** OLE2 bytes
   (`.xls`, `.xlsb`) refuse naming the operator-converts-upstream
   doctrine; non-ZIP bytes refuse fail-closed; corrupt ZIPs refuse,
   never crash; text input refuses (CSV goes to csvpath directly — the
   format is declared, never sniffed).

5. **Date coercion is refused.** Excel serial dates are numbers; they
   pass through as-is and fail ISO date rules named (`not ISO
   YYYY-MM-DD`), never silently converted. A named failure is a repair
   instruction; a silent conversion is a lie.

6. **Rows serialize deterministically into the pinned contract.** Cells
   resolve by type (shared strings via `xl/sharedStrings.xml`, inline
   strings via `is/t`, everything else as the raw cached value text);
   missing cells pad to row width; rows render through `csv.writer`
   (QUOTE_MINIMAL, `\n` line endings) into `csvpath.validate`. The
   report is csvpath's report extended with the workbook source —
   format, adapter, resolved sheet, sheet inventory, formula count, and
   the stated formula posture. Two encodings (inline vs shared strings)
   of the same workbook digest identically: container encoding never
   leaks into the contract.

7. **The bridge is adopted from birth.** `csvpath.ADOPTION` gains its
   fifth site (`packages/xlsxport/xlsxport.py`, `adopted=True`,
   `via` named) with `adopted_count` 5 and the remainder stated — zero
   remain. The `xlsxproof-demo@1.0.0` runs seven drills, all green,
   including the self-retiring `adoption-census-five-sites`: any site
   regressing to `adopted=False` turns it amber again.

## Consequences

- csvpath@1.2.0 (adoption census 4 → 5 sites); xlsxport@1.0.0.
- The demo builds its fixture workbooks in stdlib zipfile with fixed
  entry dates and sorted part names — deterministic bytes, a generated
  artifact, never hand-edited; the checksum is the contract.
- README row 235; service worker vhc-shell-v29; the proof index gains
  the xlsxproof payload (compact contract) and its exporter.
