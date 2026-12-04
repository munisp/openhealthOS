# ADR-0097: PPTXPort — the presentation bridge adopted from birth

- Status: accepted
- Date: 2026-12-05
- Wave: 33 (README row 238)
- Refuses: a wheel where the stdlib suffices (dependency purity, ADR-0005); a guessed slide or table (both are declared operator acts — declaration is never inference); silent prose (shape paragraphs are counted and stated, never coerced into rows); silently flattened merges (gridSpan/rowSpan/hMerge/vMerge refuse naming kind and cell — layout is not data); silent unwrapping (OLE2 .ppt is operator-converts-upstream); silent macro tolerance (vbaProject.bin is operator-strips-macros-upstream); silent absence (an empty cell is named twice, never filled); a bridge born unadopted (a seam unadopted by its own estate is decoration)
- References: ADR-0092 (CSVPath clean-room validation port), ADR-0093 (CSVPath adoption), ADR-0094 (XLSXPort workbook bridge), ADR-0095 (DOCXPort document bridge), ADR-0096 (PDFPort form bridge), ADR-0005 (stdlib-only packages), ADR-0071 (deterministic inference contracts / inferlock), ADR-0080 (proof index), ADR-0081 (refresh rail), ADR-0088 (atomic payload write)

## Context

Ministries and facilities hand the estate slide decks — quarterly
indicator reviews, programme dashboards, board summaries — not just
CSV, workbooks, Word documents, and PDF forms. python-pptx (MIT)
would satisfy the licence doctrine but not ADR-0005's dependency
purity: a wheel would demand another amendment, and a pinned OOXML
subset — ZIP container, ppt/presentation.xml, ppt/slides/slideN.xml in
declared authoring order, DrawingML a:tbl tables with a:tr/a:tc — is
the whole reader. The bridge therefore arrives as a clean-room port
from the first byte, and — like the wave-30, wave-31 and wave-32
bridges — it is born adopted: its table rows validate through
csvpath's pinned rulesets from birth. The adoption census gains its
eighth site without ever recording a remainder for it.

The doctrines this wave sharpens are declaration and layout. A deck
can carry many slides and a slide can carry many tables; the bridge
never guesses which one is data — a multi-slide deck refuses without
a declared slide and names the inventory, a multi-table slide refuses
without a declared table. And a slide table is a grid, not a
spreadsheet: merged cells are layout, and layout is never data —
gridSpan, rowSpan, hMerge and vMerge all refuse naming the kind and
the cell rather than silently duplicating values across spans.

## Decisions

1. **python-pptx is refused for dependency purity, not licence.** The
   licence is clean; the dependency is not. ADR-0005 pins the estate
   to stdlib-only packages, and a PPTX deck is a ZIP of XML — the
   stdlib zipfile and ElementTree readers need no wheel. The refusal
   is pinned as data (`REFUSED_DEPENDENCY`) so the reason travels
   with the census, never implied by code. The pinned subset itself
   is data (`SUBSET`): anything beyond it refuses naming the feature.

2. **The slide and the table are declared, never guessed.** Slide
   parts are enumerated in declared authoring order (slideN numbers);
   a multi-slide deck refuses without a declared slide and names the
   inventory, a single slide is stated implicitly. A multi-table
   slide refuses without a declared table. A declared slide or table
   absent from the deck refuses — absence is not a value, and the
   inventory is stated.

3. **Prose is never data.** `EXTRACTS_TEXT_RUNS = False` is data.
   Shape paragraphs (p:sp/a:p) are counted and stated in the report's
   source block, never coerced into rows — only declared a:tbl tables
   become rows. The proof: the row judgement of a prose-heavy deck
   digests identically to the clean deck, and the only source
   difference is the stated paragraph count. A slide with zero tables
   refuses naming its prose count and the doctrine — a validator is
   not a slide renderer.

4. **Absence is not a value.** An empty cell is named in
   `absent_cells` (row and column) and its empty string fails the
   pinned not_empty rule — absence is stated in the source block AND
   in the violations, never silently filled. An empty header cell
   refuses: the operator declares headers upstream. A table with zero
   rows refuses: a table without rows is not data.

5. **Merges are never flattened.** `FLATTENS_MERGES = False` is data.
   gridSpan and rowSpan values beyond 1, and hMerge/vMerge flags,
   refuse naming the kind and the cell (slide, row, cell) — layout is
   not data; the operator unmerges upstream. The bridge never
   silently duplicates a spanned value across cells.

6. **Refusals name the doctrine.** OLE2 .ppt signatures refuse naming
   operator-converts-upstream; macro-enabled decks (vbaProject.bin)
   refuse naming operator-strips-macros-upstream — the bridge never
   touches macro code (`LEGACY_FORMATS` pins this as data). Non-ZIP
   bytes refuse fail-closed; a ZIP without ppt/presentation.xml
   refuses; malformed slide XML refuses fail-closed, never crashes;
   string input refuses (text goes to csvpath directly).

7. **Deterministic serialization into the pinned contract, adopted
   from birth.** Table rows serialize through `csv.writer`
   (QUOTE_MINIMAL, `\n` line terminator) into `csvpath.validate`
   under the new pinned `slide-indicators-v1` ruleset (indicator_name:
   present, not_empty, unique, regex; indicator_value: present,
   not_empty) — the same sha256-pinned registry judges slide rows
   exactly as it judges CSV, workbook, document, and form rows. Any
   ruleset edit moves the pin in inferlock and fails loudly. The
   csvpath adoption census gains its eighth site adopted from birth,
   remainder stated as zero. The report is csvpath's report extended
   with a source block: format, adapter, subset, slide and table
   declaration, tables on slide, rows, absent_cells, prose posture,
   merge posture, slide order.

## Consequences

- `packages/pptxport` — pptxport@1.0.0: `read_table`, `validate`,
  `census`; `PptxRefusal` names every refusal reason; deterministic
  fixture decks built in stdlib zipfile (fixed entry dates, sorted
  part names) prove the bytes are a generated artifact.
- csvpath@1.5.0 — RULESETS gains `slide-indicators-v1` (8 rulesets);
  the adoption census records its eighth site, adopted from birth;
  csvproof-demo@1.5.0 pins the 8/8 census; xlsxproof, docxproof and
  pdfproof's adoption drills are renamed
  `adoption-census-eight-sites` and pin the 8/8 census.
- slidesproof-demo@1.0.0 exports `apps/pwa/slidesproof.json` (compact
  stamp contract) with the pinned clock 2026-12-05T00:00:00Z; the
  `apps/pwa/slidesproof.html` board renders the live census.
- README row 238 records the wave; `sw-vhc.js` advances to
  `vhc-shell-v32` and caches the new board and payload; the proof
  index registers the payload (43 payloads: compact ×35, spaced-utf8
  ×8), the refresh rail carries it (36 recipes: 31 file-kind), and
  the meta gate re-runs its exporter (36 exporters).
