# ADR-0128: dshiftgate DICOM header date-shift contract rail

Status: accepted (wave 64)
Date: 2026-12-31

## Context

PJI 2.6.0 shifts DICOM header dates by a consistent per-study amount
so intervals survive, and offers three burned-in text detection
modes with stated trade-offs. A date shift that changes between runs
is a privacy tool with amnesia.

## Decisions

1. **Modalities are four-eyes closed data** (xr, ct, us) with their
   shiftable date fields; unratified modalities refuse; unknown
   modalities refuse naming candidates.
2. **The shift is DECLARED or derived — never random.** derive_shift
   computes a deterministic per-study-key shift in [1,365]; no
   declared shift and no study key refuses; a bool/prose shift
   refuses (randomizes_shifts=False).
3. **Intervals are preserved with a computed proof.** Every declared
   date moves by the same shift; the output carries interval_check
   comparing input and output intervals (rewrites_intervals=False).
4. **Detection modes state their trade-offs as data** (standard,
   fast, flagged); flagged mode states that text missed by the
   first check is NOT masked — a limitation said out loud, never a
   footnote (masks_without_declared_mode=False,
   claims_ocr_accuracy=False).
5. **Verification is four-eyes**; self-audit refuses; overridden is
   always False. Live scanner feeds stated unverified.
6. **Adopted from birth.** dicomport's dateshift_report computes
   THROUGH dshiftgate at call time.

## Refused alternatives

- **Random per-run shifts** — refused: longitudinal imaging dies
  when intervals wobble.
- **A silent default detection mode** — refused: a default nobody
  chose is a risk nobody accepted.
- **Zero-shift allowances** — refused: a zero shift is no
  de-identification at all.

## Consequences

- dshiftgate@1.0.0 ships the rail; dicomport adopts it
  (dateshift_report, DRAFT, commits=0).
- dshiftproof demo (8 drills, amber = live-scanner-feed-unverified);
  board dshiftproof.html; README row 269.
