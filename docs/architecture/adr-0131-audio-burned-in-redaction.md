# ADR-0131: Audio & burned-in-text redaction — detections propose, a human ratifies

**Status:** Accepted — 2026-12-31 · **Wave:** 67 · **Ledger row:** 272

## Context

The PJI 2.6.0 program (waves 61–66) closed the text, review, pseudonym, date-shift,
journey, and schema seams. One channel remained open: PHI that arrives as **audio**
(clinic voice notes on the WhatsApp lane, recorded consultations) and as **burned-in
text** (scanned referral letters whose headers are pixels, not data). Text rails
cannot see either; imaging rails stop at diagnosis. Automated redaction here is
tempting and dangerous: a detector that mutes what no human ratified is an editor
with a finger on the button and no name on the record — and a "clean" claim from a
detector is a privacy incident waiting for its audit.

The platform already refuses unapproved mappings (schemagate), unreviewed output
(reviewgate), and silent de-id (phiguard/pseudgate). The same doctrine was missing
at the audio/burned-in redaction seam.

## Decision

Ship `audiogate@1.0.0` as a stdlib-only rail (ADR-0005) with these invariants:

- **Media profiles are four-eyes closed data.** Three ratified profiles —
  `clinic-voice-note` (42s audio), `consultation-recording` (900s audio),
  `scan-referral-letter` (burned-in rect media) — each with declared bounds.
  Unknown profiles refuse naming candidates; unratified profiles refuse ("four
  eyes, not two").
- **Span classes are closed data.** person-name, phone-number, facility-name,
  date-of-birth, location. An unknown class refuses naming candidates.
- **Detections PROPOSE, never apply.** Candidate spans are DECLARED detector
  output, validated against the closed classes and the media's declared bounds —
  an out-of-bounds span refuses naming the bounds (the rail never invents or
  stretches a span). A rect span on an audio profile (or vice versa) refuses:
  `mixes_audio_and_burned_in_provenance` is False.
- **Ratification is per span by a named human.** Ratifying an index the proposal
  never observed refuses naming it; unapproved spans are NAMED in the ratified
  set.
- **A redaction carrying any unapproved span REFUSES** and names every index.
- **Redacting touches only ratified spans.** Audio mutes declared time spans;
  burned-in blocks declared rects; the media itself is never rewritten. The
  residual is STATED — absence of detections is not absence of PHI;
  `claims_media_clean` is False.
- **POSTURE 7 × False:** auto_applies_detections, redacts_without_named_human,
  invents_spans, rewrites_media_content, claims_media_clean,
  mixes_audio_and_burned_in_provenance, sells_audio.
- Live ASR/OCR is stated unverified (amber), never a silent fallback.

## Adoption

`docclean.audio_redaction_report()` computes THROUGH audiogate from the rail's
demo wave — a seam unadopted by its own estate is decoration.

## Consequences

- `AudioProof` demo: 8 drills [g×5, amber(live-asr-ocr-unverified), g×2],
  sha256-stamped payload at `apps/pwa/audioproof.json`, screenshot-verified board.
- The last open PJI 2.6.0-adjacent channel (audio / burned-in text) now matches
  the estate's propose-ratify-redact doctrine: agents propose, named humans
  ratify, absence is named, and nothing is ever claimed clean.
