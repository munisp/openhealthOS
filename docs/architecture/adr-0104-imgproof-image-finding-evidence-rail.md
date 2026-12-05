# ADR-0104: ImgProof — the image is the evidence, the finding is a proposal

- Status: accepted
- Date: 2026-12-06
- Wave: 40 (README row 245)

## Context

Waves 38 and 39 (ADR-0102, ADR-0103) answered two of MedGemma 2's
headline capabilities — grounded QA with citations, and MedCalc-style
code generation for clinical scores — with verification and computation
rails. The remaining headline is **multimodal image interpretation**:
MedGemma 2 reads chest X-rays, fundus photographs, dermatoscopy, and
pathology slides and emits findings. That capability raises the
question every imaging AI raises: **what IS a model's image finding?**
A generated caption like "right-sided consolidation" is a string — it
carries no binding to evidence, no vocabulary, no laterality contract,
and often a confidence score nobody can audit. "87% confident" is a
number the model invents about itself; "left vs right" silently
defaulted is the classic imaging wrong-side error.

The estate's answer: an image finding is a **draft coded observation
bound byte-exactly to its source image**. The image is the evidence;
the finding is a proposal. A finding unbound to evidence is not a
finding. This rail is the imaging counterpart of GroundCite (citations
are proof obligations) and DeriveProof (generated code proposes, the
registry computes): the model proposes; the rail binds.

## Decision

1. **The finding is a proof obligation.** Every finding pins
   `source_sha256` — the digest of the operator-supplied source image
   bytes. verify_binding recomputes the digest over the supplied
   bytes; a fabricated binding REFUSES and names the image reference.
   The checksum is the contract (UNBOUND_FINDING=False).
2. **Draft is not a diagnosis.** A proposed finding never leaves the
   estate: export_findings refuses any finding that has not been
   ratified, naming its code (DRAFT_IS_DIAGNOSIS=False). Four-eyes is
   enforced — the hand that proposes never ratifies.
3. **Confidence is never minted.** The rail emits no probability about
   itself; confidence_score() is a stated refusal
   (CONFIDENCE_SCORED=False). The clinician's evidence is the pinned
   image, not a score the rail invents.
4. **Code and laterality are declared, never guessed.** Findings use a
   closed FINDING_CODES vocabulary bound to declared modalities; an
   unknown code refuses naming candidates, and a code/modality
   mismatch refuses naming both — a fundus code on a chest X-ray is
   refused, not re-interpreted. Laterality is declared explicitly;
   None refuses (LATERALITY_GUESSED=False).
5. **Supplied, never fetched.** Source bytes are declared data; the
   rail never browses a PACS and never retrieves ad hoc.
   fetch_image() is a stated refusal (FETCHES_IMAGES=False).
6. **Absence is not a value.** An empty source image refuses (absence
   is not evidence); an empty findings list exports as a stated empty.
7. **Adopted from birth.** medgemma@1.3.0's image-finding-draft task
   (min_tier mobile-4b, draft-only) is the rail's FIRST adopter in the
   same wave: the canned executor proposes the pinned fixture's two
   findings, ratifies four-eyes (dr-amina proposes, dr-bello
   ratifies), verifies each binding against the pinned bytes, and
   returns the findings with status and source digest at execution
   time. The adoption scope is stated — dicomport binds imaging
   metadata and mjepa encodes embeddings; neither emits findings.

## Alternatives refused

- **pydicom / imaging libraries as the rail** — refused for dependency
  purity, not licence (ADR-0005): binding a finding to evidence is a
  sha256 over supplied bytes and a closed-vocabulary check; no imaging
  library is needed to BIND, only to mint. dicomport already owns the
  metadata-reading subset; this rail owns the evidence-binding
  contract. Pixels are evidence; the model interprets them; the rail
  never decodes them.
- **Confidence-scored findings** — refused: a probability the model
  mints about itself is not evidence; the estate's trust primitive is
  the pinned image and the named reviewer, not a score.
- **Freeform finding strings** — refused: a string nobody can audit is
  a caption, not an observation; the closed vocabulary is the
  contract.

## Consequences

- packages/imgfinding@1.0.0 (stdlib-only) ships: source images
  (declared modality, pinned bytes), propose/ratify four-eyes,
  verify_binding, export_findings (ratified only), stated refusals
  (confidence_score, fetch_image), and census (posture, vocabularies,
  adopters, adoption scope as data).
- imgproof-demo@1.0.0 ships eight deterministic drills
  (severities green ×5, amber live-multimodal-unverified, green ×2) →
  apps/pwa/imgproof.json → apps/pwa/imgproof.html, registered in the
  proof index (50 payloads: compact ×42, spaced-utf8 ×8), the refresh
  rail (43 recipes: 38 file-kind), and the meta gate (43 exporters).
- medgemma@1.3.0 gains the image-finding-draft task, the IMGEVIDENCE
  block, the canned fixture (one CXR, two right-sided findings), and
  the census imaging block; medproof-demo@1.3.0.
- Suite: 3,994 → 4,022 passed; the six freshness reds pre-commit are
  the wave-internal disk-vs-HEAD semantics (twentieth confirmation);
  post-commit green.
