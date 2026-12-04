# ADR-0095: DOCXPort — the document bridge adopted from birth

- Status: accepted
- Date: 2026-12-05
- Wave: 31 (README row 236)
- Refuses: a wheel where the stdlib suffices (dependency purity, ADR-0005); a guessed table (multi-table documents refuse and name their candidates); prose-as-data (paragraphs are counted and stated, never silently coerced into rows — only w:tbl rows become rows); merge/nesting flattening (gridSpan, vMerge and nested tables are layout, not data — the operator unmerges upstream); legacy format sniffing (.doc OLE2 and .rtf are operator-converts-upstream); a bridge born unadopted (a seam unadopted by its own estate is decoration)
- References: ADR-0092 (CSVPath clean-room validation port), ADR-0093 (CSVPath adoption), ADR-0094 (XLSXPort workbook bridge), ADR-0005 (stdlib-only packages), ADR-0071 (deterministic inference contracts / inferlock), ADR-0080 (proof index), ADR-0081 (refresh rail), ADR-0088 (atomic payload write)

## Context

Ministries and facilities hand the estate Word documents with tables —
circulars, facility lists, roster annexes — not just CSV and workbooks.
python-docx (MIT) would satisfy the licence doctrine but not ADR-0005's
dependency purity: a wheel would demand another amendment, and DOCX is
a ZIP of XML — the stdlib (zipfile + xml.etree) is the whole reader. The
bridge therefore arrives as a clean-room port from the first byte, and
— like the wave-30 workbook bridge — it is born adopted: its table rows
validate through csvpath's pinned rulesets from birth. The adoption
census gains its sixth site without ever recording a remainder for it.

The new doctrine this wave adds is prose: a Word document is mostly
paragraphs, and a reader that silently coerced prose into rows would be
guessing. Prose is counted and stated, never read as data.

## Decisions

1. **python-docx is refused for dependency purity, not licence.** The
   MIT licence is clean; the dependency is not. ADR-0005 pins the estate
   to stdlib-only packages, and a ZIP of XML needs no wheel. The refusal
   is pinned as data (`REFUSED_DEPENDENCY`) so the reason travels with
   the census, never implied by code.

2. **The table is declared, never guessed.** `validate(data, ruleset,
   table=None)` refuses a multi-table document without a declared table
   index and names the candidates with their shapes; a declared-but-
   absent index refuses naming the inventory; a non-integer declaration
   refuses as a guess; a single-table document resolves implicitly with
   the selection stated in the report (`table_selection`). A document
   with zero tables refuses and names the stated prose count — prose is
   never data.

3. **Prose is never data.** `EXTRACTS_PARAGRAPHS = False` is data.
   Body-level paragraphs outside tables are counted and carried in the
   report's source block (`prose_paragraphs`), never coerced into rows.
   The proof: the row judgement of a document with two prose paragraphs
   digests identically to the clean table-only document, and the only
   source difference is the stated prose count — counted honestly,
   never dropped silently. A prose-only document refuses naming the
   doctrine.

4. **Merges and nesting refuse fail-closed.** `FLATTENS_MERGES = False`
   is data. A `gridSpan` or `vMerge` cell refuses naming the merge kind,
   the table, and the row — layout is not data; the operator unmerges
   upstream. A nested table inside a cell refuses the same way. The
   bridge never flattens silently.

5. **Legacy formats refuse with the doctrine named.** `.doc` OLE2 bytes
   (the compound-file signature) and `.rtf` are refused as
   operator-converts-upstream, pinned as data (`LEGACY_FORMATS`); the
   format is never sniffed. Non-ZIP bytes refuse fail-closed; corrupt
   ZIP containers refuse, never crash; a ZIP without
   `word/document.xml` refuses — the format is declared, never guessed.
   String input refuses: text goes to csvpath directly.

6. **Deterministic serialization into the pinned contract.** Table rows
   serialize through `csv.writer` (QUOTE_MINIMAL, `\n` line terminator)
   into `csvpath.validate` — the same pinned rulesets (ADR-0092/0093)
   judge document rows exactly as they judge CSV and workbook rows. Any
   ruleset edit moves the sha256 pin in inferlock and fails loudly. The
   report is csvpath's report extended with a source block: format,
   adapter, resolved table, inventory, prose posture, merge posture.

7. **Adopted from birth.** The bridge validates through the pinned
   rulesets from its first byte — the csvpath adoption census gains its
   sixth site adopted from birth, remainder stated as zero. A seam
   unadopted by its own estate is decoration; adoption is census data,
   never a claim. The adoption drill is self-retiring: any site
   regressing turns it amber.

## Consequences

- `packages/docxport` — docxport@1.0.0: `read_document`, `validate`,
  `census`; `DocxRefusal` names every refusal reason; deterministic
  fixture documents built in stdlib zipfile (sorted entries, fixed
  dates) prove the bytes are a generated artifact.
- csvpath@1.3.0 — the adoption census records its sixth site, adopted
  from birth; csvproof-demo@1.3.0 and xlsxproof's adoption drill both
  pin the 6/6 census.
- docxproof-demo@1.0.0 exports `apps/pwa/docxproof.json` (compact stamp
  contract) with the pinned clock 2026-12-05T00:00:00Z; the
  `apps/pwa/docxproof.html` board renders the live census.
- README row 236 records the wave; `sw-vhc.js` advances to
  `vhc-shell-v30` and caches the new board and payload; the proof index
  registers the payload (41 payloads: compact ×33, spaced-utf8 ×8), the
  refresh rail carries it (34 recipes: 29 file-kind), and the meta gate
  re-runs its exporter (34 exporters).
