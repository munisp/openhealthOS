# ADR-0096: PDFPort — the form bridge adopted from birth

- Status: accepted
- Date: 2026-12-05
- Wave: 32 (README row 237)
- Refuses: a wheel where the stdlib suffices (dependency purity, ADR-0005); a guessed form (only the catalog's declared AcroForm /Fields become rows — prose is never data); silent OCR (scanned pages are operator-OCRs-upstream); silent unwrapping (encrypted PDFs are operator-decrypts-upstream); silent unpacking (xref streams and compressed object streams are operator-converts-upstream); silent absence (a field without /V is named twice, never filled); a bridge born unadopted (a seam unadopted by its own estate is decoration)
- References: ADR-0092 (CSVPath clean-room validation port), ADR-0093 (CSVPath adoption), ADR-0094 (XLSXPort workbook bridge), ADR-0095 (DOCXPort document bridge), ADR-0005 (stdlib-only packages), ADR-0071 (deterministic inference contracts / inferlock), ADR-0080 (proof index), ADR-0081 (refresh rail), ADR-0088 (atomic payload write)

## Context

Ministries and facilities hand the estate PDF forms — intake sheets,
consent forms, signed circulars — not just CSV, workbooks, and Word
documents. pypdf (BSD) and pdfplumber would satisfy the licence
doctrine but not ADR-0005's dependency purity: a wheel would demand
another amendment, and a pinned PDF 1.4 subset — xref tables (never
streams), non-compressed objects, literal and hex strings, AcroForm
/Fields with /T /V — is the whole reader. The bridge therefore arrives
as a clean-room port from the first byte, and — like the wave-30 and
wave-31 bridges — it is born adopted: its field rows validate through
csvpath's pinned rulesets from birth. The adoption census gains its
seventh site without ever recording a remainder for it.

The new doctrine this wave sharpens is the form: a PDF carries text,
images, and forms, and only the declared form is data. Page text runs
are counted and stated, never coerced into rows; a scanned page (no
text layer, no AcroForm) refuses and names operator-OCRs-upstream. And
absence is pushed one level deeper: a field without /V is named in
absent_fields AND its empty row fails the pinned not_empty rule —
stated twice, never silently filled.

## Decisions

1. **pypdf and pdfplumber are refused for dependency purity, not
   licence.** Both licences are clean; the dependencies are not.
   ADR-0005 pins the estate to stdlib-only packages, and the pinned
   subset needs no wheel. The refusal is pinned as data
   (`REFUSED_DEPENDENCY`) so the reason travels with the census, never
   implied by code. The pinned subset itself is data (`SUBSET`):
   anything beyond it refuses naming the feature.

2. **The form is declared, never sniffed.** Only the catalog's AcroForm
   /Fields become rows. Field order follows the declared /Fields array,
   never sorted. A document without an AcroForm refuses naming its
   page and text-run counts — prose is never data; a document whose
   pages carry no text runs at all refuses naming scanned-PDF and
   operator-OCRs-upstream. A nested field tree (/Kids) refuses naming
   the field — nesting is layout, not data; the operator flattens
   upstream.

3. **Prose is never data.** `EXTRACTS_TEXT_RUNS = False` is data. Page
   content streams are read only to count text-showing operators
   (`text_runs`), carried in the report's source block, never coerced
   into rows. The proof: the row judgement of a text-heavy form
   digests identically to the clean form, and the only source
   difference is the stated text-run count — counted honestly, never
   dropped silently. `OCR_FALLBACK = False` is data: OCR is never a
   silent fallback.

4. **Absence is not a value.** A field without /V is named in
   `absent_fields` and its empty row fails the pinned not_empty rule —
   absence is stated in the source block AND in the violations, never
   silently filled. A field without /T refuses: an unnamed field is
   absent by definition.

5. **Refusals name the doctrine.** `/Encrypt` in the trailer refuses
   naming operator-decrypts-upstream (`LEGACY_FORMATS` pins this as
   data); xref streams refuse naming operator-converts-upstream;
   compressed object streams (/ObjStm) refuse the same way — the bridge
   never silently unwraps or unpacks. Content filters beyond
   FlateDecode refuse naming the filter — never silently skipped.
   Corrupt trailers, corrupt xref offsets, and non-PDF bytes refuse
   fail-closed, never crash; string input refuses (text goes to
   csvpath directly).

6. **Deterministic serialization into the pinned contract.** Field rows
   serialize through `csv.writer` (QUOTE_MINIMAL, `\n` line terminator)
   into `csvpath.validate` under the new pinned `acroform-fields-v1`
   ruleset (field_name: present, not_empty, unique, regex; field_value:
   present, not_empty) — the same sha256-pinned registry judges form
   rows exactly as it judges CSV, workbook, and document rows. Any
   ruleset edit moves the pin in inferlock and fails loudly. The report
   is csvpath's report extended with a source block: format, adapter,
   PDF version, subset, pages, fields, absent_fields, text-run posture,
   OCR posture.

7. **Adopted from birth.** The bridge validates through the pinned
   rulesets from its first byte — the csvpath adoption census gains its
   seventh site adopted from birth, remainder stated as zero. A seam
   unadopted by its own estate is decoration; adoption is census data,
   never a claim. The adoption drill is self-retiring: any site
   regressing turns it amber.

## Consequences

- `packages/pdfport` — pdfport@1.0.0: `read_document`, `validate`,
  `census`; `PdfRefusal` names every refusal reason; deterministic
  fixture documents built in stdlib (computed xref offsets, fixed
  trailer) prove the bytes are a generated artifact.
- csvpath@1.4.0 — RULESETS gains `acroform-fields-v1` (7 rulesets);
  the adoption census records its seventh site, adopted from birth;
  csvproof-demo@1.4.0 pins the 7/7 census; xlsxproof and docxproof's
  adoption drills are renamed `adoption-census-seven-sites` and pin the
  7/7 census.
- pdfproof-demo@1.0.0 exports `apps/pwa/pdfproof.json` (compact stamp
  contract) with the pinned clock 2026-12-05T00:00:00Z; the
  `apps/pwa/pdfproof.html` board renders the live census.
- README row 237 records the wave; `sw-vhc.js` advances to
  `vhc-shell-v31` and caches the new board and payload; the proof index
  registers the payload (42 payloads: compact ×34, spaced-utf8 ×8), the
  refresh rail carries it (35 recipes: 30 file-kind), and the meta gate
  re-runs its exporter (35 exporters).
