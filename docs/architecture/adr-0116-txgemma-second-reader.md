# ADR-0116: TxGemma ClinTox second-reader rail + suppression seam

Status: accepted (wave 52)
Date: 2026-12-10

## Context

The estate's drug stack (drugkb, cdshooks, cpoe, emar) checks
interactions, allergies, and renal dosing — but has NO toxicity
screen. TxGemma (Google DeepMind, HAI-DEF) brought
therapeutics-flavoured checkpoints whose ClinTox task screens a
compound for clinical-trial toxicity. Two disciplines were missing
alongside the screen: (1) a draft toxicity verdict either outranked
the clinician or silently disappeared — there was no second-reader
contract; (2) repeated alerts for abnormalities a documented
condition already explains (expected tachycardia on salbutamol,
post-vaccine low-grade fever) had no suppression seam — alert fatigue
is a safety defect, but a silent suppression is a deleted alert.

## Decisions

1. **The weights are an external artifact, never vendored.** The
   operator pins the weights sha256; weights-absent is a stated
   refusal, never a silent fallback (mirrors medgemma/mjepa posture).
   The PyTorch/transformers stack is refused for dependency purity
   (ADR-0005), pinned in REFUSED_DEPENDENCIES — the refusal is for
   purity, not licence.
2. **A screen is a second reader, never a prescriber.** The clinician
   reads first; second_reader_review computes the gate's label and
   records agreement; disagreement ESCALATES to a human panel; the
   gate never overrules — overruled is always False. Prescribe,
   dispense, and confidence-emission are stated refusal entry points.
3. **The threshold is data with a contract.** TOX_THRESHOLD 0.5:
   zero never bites, one never passes, booleans and prose refuse, the
   exact floor approves.
4. **DRAFT-only, deterministic.** commit=True refuses; the canned
   adapter replays byte-identically (seed 20261210, temperature 0.0);
   the live adapter states live-adapter-unverified until an endpoint
   is verified four-eyes against the estate.
5. **Suppression is a clinical act, never silent.** cdshooks@1.1.0:
   suppression rules are four-eyes-ratified data; a card suppresses
   ONLY through a matching ratified rule; the suppressed card remains
   stated with the rule id in a suppressed bucket and the hash-chained
   audit records it — nothing is deleted. Without a ratified rule the
   same card is kept untouched; self-ratification refuses; a rule for
   a ghost service refuses.
6. **Identity is four-eyes.** A second-reader review without
   clinician/reviewer ids refuses; the first reader never reviews
   their own draft. The SMILES travels hashed, never in clear.
7. **Adopted from birth.** medgemma@2.3.0's second_reader_report
   computes THROUGH toxgate at call time — a seam unadopted by its own
   estate is decoration.

## Refused alternatives

- **Vendor the checkpoints** — refused: an artifact the operator
  never pinned is a screen nobody verified (mirrors ADR-0091).
- **Score = prescription** — refused: the screen informs a human
  decision; it never writes an order.
- **Silent suppression as an "alert filter"** — refused: an unstated
  suppression is a deleted alert wearing a workflow; suppressed cards
  stay stated in the audit.
- **Suppress by free-text match** — refused: rules match ONLY the
  context flag and service they name; prose matching is a guess.
- **Confidence score on the screen** — refused: similarity is not
  certainty; the estate emits labels with a threshold, never
  confidence.

## Consequences

- toxgate@1.0.0 ships the screen + second-reader contract; cdshooks
  @1.1.0 ships the suppression seam; medgemma@2.3.0 adopts.
- toxproof demo (8 drills, amber = live-predictor-unverified) is the
  demo surface; board toxproof.html; README row 257.
- A future live TxGemma endpoint lands only through a PCCP wave-bound
  change (ADR-0114) with four-eyes verification.
