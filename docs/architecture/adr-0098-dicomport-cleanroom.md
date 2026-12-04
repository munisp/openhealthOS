# ADR-0098: DICOMPort — the imaging bridge adopted from birth

- Status: accepted
- Date: 2026-12-05
- Wave: 34 (README row 239)
- Refuses: a wheel where the stdlib suffices (dependency purity, ADR-0005); a sniffed transfer syntax (it is declared in the file-meta group — implicit VR little endian, explicit VR big endian and deflated refuse naming the UID, operator-converts-upstream; encapsulated/compressed syntaxes refuse operator-transcodes-upstream); silent pixels ((7FE0,0010) is counted in bytes and frames, never decoded — pixel data is never data); silently flattened sequences (SQ refuses naming the tag — nesting is layout, not data); silent registry guesses (unknown public tags and private tags refuse naming the tag — the registry is closed data); silent binary VRs (US/UL/SS/SL/FL/FD refuse naming the VR — operator-converts-upstream); silent absence (a required tag absent from the data set is named twice, never filled); a bridge born unadopted (a seam unadopted by its own estate is decoration)
- References: ADR-0092 (CSVPath clean-room validation port), ADR-0093 (CSVPath adoption), ADR-0094 (XLSXPort workbook bridge), ADR-0095 (DOCXPort document bridge), ADR-0096 (PDFPort form bridge), ADR-0097 (PPTXPort presentation bridge), ADR-0005 (stdlib-only packages), ADR-0071 (deterministic inference contracts / inferlock), ADR-0080 (proof index), ADR-0081 (refresh rail), ADR-0088 (atomic payload write)

## Context

Ministries and facilities hand the estate imaging studies — CT,
mammography, ultrasound, plain film — not just CSV, workbooks, Word
documents, PDF forms, and slide decks. The metadata those studies
carry (patient identity, study and series identifiers, modality) is
reporting data the estate needs; the pixels are not. pydicom (MIT)
would satisfy the licence doctrine but not ADR-0005's dependency
purity: a wheel would demand another amendment, and a pinned DICOM
subset — the PS 3.10 Part-10 file (128-byte preamble, DICM prefix,
file-meta group, one data set in Explicit VR Little Endian) — is the
whole reader. The bridge therefore arrives as a clean-room port from
the first byte, and — like the wave-30 through wave-33 bridges — it
is born adopted: its tag rows validate through csvpath's pinned
rulesets from birth. The adoption census gains its ninth site
without ever recording a remainder for it.

The doctrines this wave sharpens are declaration and rendering. A
DICOM file declares its transfer syntax in the file-meta group; the
bridge reads exactly one and refuses every other by name rather than
sniffing bytes. And an imaging file is metadata plus pixels; pixels
are rendering, and rendering is never data — (7FE0,0010) is counted
in bytes and frames and stated, never decoded, and a file with zero
declared tag rows refuses rather than mistaking a payload of pixels
for a payload of values.

## Decisions

1. **pydicom is refused for dependency purity, not licence.** The
   licence is clean; the dependency is not. ADR-0005 pins the estate
   to stdlib-only packages, and a Part-10 file is a preamble, a DICM
   prefix and tagged elements — the stdlib struct reader needs no
   wheel. The refusal is pinned as data (`REFUSED_DEPENDENCY`) so the
   reason travels with the census, never implied by code. The pinned
   subset itself is data (`SUBSET`): anything beyond it refuses
   naming the feature.

2. **The transfer syntax is declared, never sniffed.** The file-meta
   group is parsed as Explicit VR Little Endian (declared by the
   standard); (0002,0010) names the data set's syntax. Only Explicit
   VR Little Endian (1.2.840.10008.1.2.1) is read; Implicit VR Little
   Endian (1.2.840.10008.1.2), Explicit VR Big Endian
   (1.2.840.10008.1.2.2) and deflated (1.2.840.10008.1.2.1.99) refuse
   naming the UID (operator-converts-upstream); every other UID is an
   encapsulated/compressed syntax and refuses
   operator-transcodes-upstream. A missing (0002,0010) refuses
   fail-closed.

3. **Pixel data is never data.** `EXTRACTS_PIXELS = False` is data.
   (7FE0,0010) is counted in bytes and frames (frames from the
   declared NumberOfFrames, a single frame stated when the tag is
   absent — stated, never inferred) in the report's source block,
   never decoded. Encapsulated pixel data (undefined length) refuses
   naming operator-transcodes-upstream. The proof: the row judgement
   of a pixel-carrying file digests identically to the clean tag-only
   file, and the only source difference is the stated pixel count. A
   file with zero declared tag rows refuses naming its pixel count
   and the doctrine — a validator is not an imaging renderer.

4. **Absence is not a value.** A required (type 1) tag absent from
   the data set is named in `absent_tags` and its empty row fails the
   pinned not_empty rule — absence is stated in the source block AND
   in the violations, never silently filled. A present-but-empty
   value is named in `empty_tags` and fails the same rule. Absent
   required rows are appended in registry order — the ordering is
   declared, never sorted.

5. **Sequences are never flattened.** `FLATTENS_SEQUENCES = False` is
   data. An SQ element refuses naming the tag — nesting is layout,
   not data; the operator expands upstream. Binary VRs
   (US/UL/SS/SL/FL/FD) refuse naming the VR — the subset reads text
   VRs only and the operator converts upstream. Private tags (odd
   group) and unknown public tags refuse naming (group,element) — the
   tag registry is closed data, never guessed. A VR mismatch refuses
   naming tag, declared VR, and found VR.

6. **Refusals name the doctrine.** Bytes without a DICM prefix after
   the 128-byte preamble refuse fail-closed — this is not a Part-10
   file and the format is never sniffed. Truncated headers or values
   refuse fail-closed, never crash. String input refuses (text goes
   to csvpath directly).

7. **Deterministic serialization into the pinned contract, adopted
   from birth.** Tag rows serialize through `csv.writer`
   (QUOTE_MINIMAL, `\n` line terminator) into `csvpath.validate`
   under the new pinned `dicom-tags-v1` ruleset (tag_name: present,
   not_empty, unique, regex; tag_value: present, not_empty) — the
   same sha256-pinned registry judges imaging tag rows exactly as it
   judges CSV, workbook, document, form, and slide rows. Any ruleset
   edit moves the pin in inferlock and fails loudly. The csvpath
   adoption census gains its ninth site adopted from birth, remainder
   stated as zero. The report is csvpath's report extended with a
   source block: format, adapter, subset, declared transfer syntax,
   tag count, absent_tags, empty_tags, pixel posture, sequence
   posture, element order.

## Consequences

- `packages/dicomport` — dicomport@1.0.0: `read_dataset`, `validate`,
  `census`; `DicomRefusal` names every refusal reason; deterministic
  fixture files built in stdlib struct (fixed preamble, declared meta
  group, declared element order) prove the bytes are a generated
  artifact.
- csvpath@1.6.0 — RULESETS gains `dicom-tags-v1` (9 rulesets); the
  adoption census records its ninth site, adopted from birth;
  csvproof-demo@1.6.0 pins the 9/9 census; xlsxproof, docxproof,
  pdfproof and slidesproof's adoption drills are renamed
  `adoption-census-nine-sites` and pin the 9/9 census.
- dicomproof-demo@1.0.0 exports `apps/pwa/dicomproof.json` (compact
  stamp contract) with the pinned clock 2026-12-05T00:00:00Z; the
  `apps/pwa/dicomproof.html` board renders the live census.
- README row 239 records the wave; `sw-vhc.js` advances to
  `vhc-shell-v33` and caches the new board and payload; the proof
  index registers the payload (44 payloads: compact ×36, spaced-utf8
  ×8), the refresh rail carries it (37 recipes: 32 file-kind), and
  the meta gate re-runs its exporter (37 exporters).
