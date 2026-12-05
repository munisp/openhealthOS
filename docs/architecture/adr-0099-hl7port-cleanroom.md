# ADR-0099: HL7v2Port — the messaging bridge adopted from birth

- Status: accepted
- Date: 2026-12-05
- Wave: 35 (README row 240)
- Refuses: a wheel where the stdlib suffices (dependency purity, ADR-0005); a sniffed message type (it is declared in MSH-9 — unknown types refuse naming the type and the registry candidates); silent framing unwraps (MLLP 0x0B…0x1C0D envelopes refuse operator-unwraps-upstream); silent batch splits (FHS/BHS/BTS/FTS envelopes refuse operator-splits-upstream — the bridge reads one message, never a batch); silently normalised endings (bare-LF segment endings refuse operator-normalises-upstream — v2.x segments are carriage-return separated); silent format conversion (v2.xml refuses operator-converts-upstream; a field separator other than "|" refuses naming the declared separator); exploded components (^, ~, & pass through verbatim — one field, one row; a validator is not a terminology service); silently sorted or deduplicated repetitions (repeated segments become repeated rows in wire order — repetitions are legal data); silent registry guesses (unknown segments, Z-segments included, refuse naming the segment — the registries are closed data); silent absence (a required field absent or empty is named twice, never filled; a required segment absent refuses fail-closed — structural absence is a refusal, never an empty stub); a bridge born unadopted (a seam unadopted by its own estate is decoration)
- References: ADR-0092 (CSVPath clean-room validation port), ADR-0093 (CSVPath adoption), ADR-0094 (XLSXPort workbook bridge), ADR-0095 (DOCXPort document bridge), ADR-0096 (PDFPort form bridge), ADR-0097 (PPTXPort presentation bridge), ADR-0098 (DICOMPort imaging bridge), ADR-0005 (stdlib-only packages), ADR-0071 (deterministic inference contracts / inferlock), ADR-0080 (proof index), ADR-0081 (refresh rail), ADR-0088 (atomic payload write)

## Context

Ministries, facilities and laboratories hand the estate clinical
messages — admissions, discharges, transfers, observation results —
not just CSV, workbooks, Word documents, PDF forms, slide decks and
imaging metadata. HL7 v2.x is the wire those messages arrive on:
pipe-delimited segments between carriage returns, with the separator
declared by MSH-1, the encoding characters declared by MSH-2, and the
message type declared in MSH-9. The `hl7` package (BSD) would satisfy
the licence doctrine but not ADR-0005's dependency purity: a wheel
would demand another amendment, and a pinned v2.x pipe-delimited
subset is the whole reader — str.split is the whole engine. The
bridge therefore arrives as a clean-room port from the first byte,
and — like the wave-30 through wave-34 bridges — it is born adopted:
its field rows validate through csvpath's pinned rulesets from birth.
The adoption census gains its tenth site without ever recording a
remainder for it.

The doctrines this wave sharpens are framing and structure. A v2.x
message on the wire is usually wrapped — MLLP framing, batch
envelopes, XML encodings — and every wrapper is transport, not data:
the bridge refuses each by name and the operator unwraps, splits,
normalises or converts upstream. And a field is not a tree: component
separators carry meaning to a terminology service, not to a
validator; components pass through verbatim and repetitions flow as
repeated rows in wire order, because the shape of the wire is the
data.

## Decisions

1. **hl7 is refused for dependency purity, not licence.** The licence
   is clean; the dependency is not. ADR-0005 pins the estate to
   stdlib-only packages, and a v2.x pipe-delimited message is
   MSH-1-separated fields between carriage returns — the stdlib needs
   no wheel. The refusal is pinned as data (`REFUSED_DEPENDENCY`) so
   the reason travels with the census, never implied by code. The
   pinned subset itself is data (`SUBSET`): anything beyond it
   refuses naming the feature.

2. **The message type is declared, never sniffed.** MSH-9 names the
   type; only the closed MESSAGE_REGISTRY (ADT^A01, ADT^A03, ADT^A08,
   ORU^R01 — each with declared required segments) is read. An unknown
   type refuses naming the type and the registry candidates; an absent
   or empty MSH-9 refuses fail-closed — the message type is declared,
   never sniffed. Segments outside the closed SEGMENT_REGISTRY refuse
   naming the segment — Z-segments included; the operator registers
   the segment upstream. Fields outside the closed FIELD_REGISTRY
   within a known segment are counted as undeclared_fields and stated,
   never silently rowed.

3. **Framing is transport, not data.** `MLLP_UNWRAPPED = False` and
   `BATCHES_SPLIT = False` are data. MLLP framing (0x0B … 0x1C 0x0D)
   refuses operator-unwraps-upstream; batch envelopes (FHS/BHS/BTS/
   FTS) refuse operator-splits-upstream — the bridge reads one
   message, never silently splits a batch; bare-LF endings refuse
   operator-normalises-upstream; v2.xml refuses
   operator-converts-upstream; a field separator other than "|"
   refuses naming the declared separator; encoding characters other
   than "^~\&" refuse naming them. Non-text payloads refuse
   fail-closed; undecodable bytes refuse operator-transcodes-upstream.

4. **Components are never exploded.** `COMPONENTS_EXPLODED = False`
   is data. Component (^), repetition (~) and subcomponent (&)
   separators pass through verbatim — PID-3 "OH-0042917^^^OH^MR" is
   one field, one row. The bridge is a validator, not a terminology
   service; exploding components is an operator act, upstream.

5. **Repetitions are legal data.** Repeated segments (three OBX
   results in one ORU^R01) become repeated rows in wire order — never
   sorted, never deduplicated — and the repetition count is stated in
   the source block. The pinned `hl7-fields-v1` ruleset carries no
   unique rule and says so in its description: duplicates are the
   shape of the wire, not a defect.

6. **Absence is not a value — and structural absence refuses.** A
   required (type 1) field absent from the message is named in
   `absent_fields` and its empty row fails the pinned not_empty rule —
   stated twice, never silently filled; a present-but-empty field is
   named in `empty_fields` and fails the same rule. Absent required
   rows are appended in registry order — the ordering is declared,
   never sorted. A required segment absent from a registered message
   type refuses fail-closed naming the segment and the type:
   structural absence is a refusal, never an empty stub.

7. **Deterministic serialization into the pinned contract, adopted
   from birth.** Field rows serialize through `csv.writer`
   (QUOTE_MINIMAL, `\n` line terminator) into `csvpath.validate`
   under the new pinned `hl7-fields-v1` ruleset (field_name: present,
   not_empty, regex; field_value: present, not_empty — no unique
   rule, repetitions are legal) — the same sha256-pinned registry
   judges messaging field rows exactly as it judges CSV, workbook,
   document, form, slide, and imaging tag rows. Any ruleset edit
   moves the pin in inferlock and fails loudly. The csvpath adoption
   census gains its tenth site adopted from birth, remainder stated
   as zero. The report is csvpath's report extended with a source
   block: format, adapter, subset, declared message type, version,
   control id, segment and field counts, undeclared_fields,
   absent_fields, empty_fields, repetitions, component and framing
   postures, field order.

## Consequences

- `packages/hl7port` — hl7port@1.0.0: `read_message`, `validate`,
  `census`; `Hl7Refusal` names every refusal reason; deterministic
  fixture messages built in stdlib (declared MSH head, declared
  segment order, declared terminator) prove the bytes are a generated
  artifact.
- csvpath@1.7.0 — RULESETS gains `hl7-fields-v1` (10 rulesets); the
  adoption census records its tenth site, adopted from birth;
  csvproof-demo@1.7.0 pins the 10/10 census; xlsxproof, docxproof,
  pdfproof, slidesproof and dicomproof's adoption drills are renamed
  `adoption-census-ten-sites` and pin the 10/10 census.
- hl7proof-demo@1.0.0 exports `apps/pwa/hl7proof.json` (compact stamp
  contract) with the pinned clock 2026-12-05T00:00:00Z; the
  `apps/pwa/hl7proof.html` board renders the live census.
- README row 240 records the wave; `sw-vhc.js` advances to
  `vhc-shell-v34` and caches the new board and payload; the proof
  index registers the payload (45 payloads: compact ×37, spaced-utf8
  ×8), the refresh rail carries it (38 recipes: 33 file-kind), and
  the meta gate re-runs its exporter (38 exporters).
