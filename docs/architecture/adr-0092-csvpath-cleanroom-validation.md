# ADR-0092: CSVPath as a clean-room, stdlib-only validation port

- Status: accepted
- Date: 2026-12-05
- Wave: 28 (README row 233)
- Refuses: embedding, wrapping, or linking the LGPL CSVPath library; silent coercion of any kind (thousands separators, slash dates, decimals-as-integers, header normalisation); encoding guessing; unknown rule kinds; unknown rulesets; header-contract mismatches passed silently
- References: ADR-0005 (stdlib-only packages), ADR-0071 (deterministic inference contracts / inferlock), ADR-0080 (proof index), ADR-0081 (refresh rail), ADR-0088 (atomic payload write)

## Context

Bulk CSV ingest is the dirtiest border on the estate: facility imports,
claims batches, and CHW rosters arrive from ministries and facilities as
hand-maintained spreadsheets with thousands separators, locale dates,
shifted rows, stray encodings, and extra columns. The reference CSVPath
implementation (a declarative validation language) ships under the LGPL,
which the licence policy (ADR-0005) excludes from embedding: no
LGPL-licensed code is vendored, wrapped, or linked by this repository.
The estate needed the capability without the licence, in the same posture
as every other port: the checksum is the contract, refusals are stated,
and absence is not a value.

## Decisions

1. **The LGPL CSVPath library is refused with a stated reason.** It is
   never embedded, never wrapped, never linked. `csvpath.REFUSED_LIBRARY`
   pins this as data. The clean-room re-implementation
   (`packages/csvpath`, stdlib-only, the `csv` module is the whole
   engine) is the ONLY adapter — `stdlib-cleanroom` — not a degraded
   fallback of anything.
2. **The rule vocabulary is closed data.** `KINDS` enumerates the ten
   rule kinds (present, not_empty, integer, decimal, date, datetime,
   enum, regex, range, unique). A ruleset carrying any other kind refuses
   fail-closed and names the kind. A third variant is a defect.
3. **Rulesets are registry data, sha256-pinned in inferlock.** Three
   seed rulesets (facility-import, claims-batch, chw-roster) are
   versioned entries; enum values (36 states + FCT, scheme set) are
   deployment data inside the entry, never code branches. Each ruleset
   registers with inferlock as a `ruleset`-format artifact
   (licence_class compose-only); any edit moves the pin and fails loudly.
4. **No silent coercion, ever.** "1,450" is not an integer
   (thousands-separator coercion refused), "14/03/2026" is not a date
   (format-guessing refused), "45.0" is not an integer (truncation
   refused), " Name" is not the name column (header normalisation
   refused). Encoding is declared on the ruleset: the utf-8 BOM is
   accepted and stated, utf-16 refuses naming the
   operator-converts-upstream doctrine, decode failures refuse at the
   byte offset. Encoding is never sniffed.
5. **The header contract is fail-closed.** Missing required columns fail
   the file and name the columns at row 0. Extra columns refuse when
   allow_extra is false; where allowed (chw-roster), that is stated data
   on the ruleset. Duplicate header names refuse. A row whose width
   differs from the header is a width violation naming both widths — a
   shifted row is a different row; cell checks skip it, repair width
   first. Violations show truncated previews, never whole cells.
6. **Adoption is census data, never a claim.** The estate's four
   existing CSV ingest sites (graphspike lakefeed_bridge, synthdata,
   test_bridge_fallback; travelpass vhpsp) are named in `ADOPTION` with
   adopted=False — a stated remainder and the adoption roadmap. A seam
   unadopted by its own estate is decoration; this one states it.

## Consequences

Validation reports are deterministic pure functions of file + ruleset —
two runs, one digest. The csvproof demo (7 drills, one designed amber for
the adoption census) is registered in the proof index, the refresh rail,
the meta gate, and the vhc shell. Unknown encodings and unknown kinds can
never slip through silently. When the four ingest sites adopt the seam,
`ADOPTION` moves and the amber retires; the census names that drift
loudly.
