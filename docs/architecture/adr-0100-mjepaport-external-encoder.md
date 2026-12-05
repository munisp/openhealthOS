# ADR-0100: MJEPAPort — the external frozen-encoder artifact

- Status: accepted
- Date: 2026-12-06
- Wave: 36 (README row 241)
- Refuses: an embedded PyTorch training stack (dependency purity, not licence — MIT permits vendoring; ADR-0005 does not); vendored or fabricated weights (Meta publishes training code, NOT pretrained checkpoints — the operator trains or pins the frozen encoder by sha256); generation (MJEPA is a joint-embedding predictive architecture — it predicts in embedding space and reconstructs neither pixels nor waveforms; GENERATES=False); pre-training (AS2M/VM2M-scale data and a SLURM cluster are never this estate's job; TRAINS_MODELS=False); fine-tuning (the protocol is frozen-only — a frozen encoder plus an operator-trained probe is the contract; FINE_TUNES=False); sampling (encoders do not sample — a temperature>0 contract is a stated refusal, never an amber verdict); sniffed modalities (the input modality is declared; DICOM pixels refuse operator-renders-upstream per ADR-0098; unknown modalities refuse naming the closed candidates; a declared-but-mismatched modality refuses — cross-modal prediction is a training objective, never an input contract); committed outputs (embeddings are DRAFT features, never verdicts — writegate and a named human reviewer gate every commit, ADR-0062); raw-media egress (audio and video are biometric PHI — raw media never leaves the facility tier; only embeddings and sha256 digests travel, k-floor per ADR-0083); a silent fallback to canned replay in a production run (weights absent is a stated refusal)
- References: ADR-0091 (MedGemma external-inference port — the rail this wave reuses), ADR-0098 (DICOMPort — pixels are never data, so DICOM input refuses upstream), ADR-0083 (k-floor for embedding stores), ADR-0005 (stdlib-only packages), ADR-0062 (writegate / drafts never commit), ADR-0071 (deterministic inference contracts / inferlock), ADR-0080 (proof index), ADR-0081 (refresh rail), ADR-0088 (atomic payload write)

## Context

The estate already carries one external inference artifact (MedGemma,
ADR-0091): generative and classifier drafts behind inferlock, with a
custom licence (HAI-DEF) forcing an operator-download posture. MJEPA
(Meta FAIR's Multimodal Joint-Embedding Predictive Architecture,
arXiv:2606.25225) is the complementary artifact: not a generator but a
frozen audio-visual encoder — one shared encoder for audio, video, and
paired audio-video, trained with a single L1 joint-embedding prediction
objective, whose frozen representations beat prior frozen baselines and
rival fully fine-tuned models on audio, video, and audio-video
benchmarks.

For this platform the value is concrete. The estate serves ministries
and facilities where labelled clinical audio and video barely exist
and GPU-heavy fine-tuning is not deployable: a frozen encoder plus a
small operator-trained probe is exactly the shape that fits. Cough and
auscultation audio screening at the facility tier (the TB screen
queue), voice-triage embeddings complementing the howUdeyChat lexicons
in pidgin and the four other supported languages, CHW procedure and
wound-care clip embeddings for similarity and quality review, and
national-scale cross-modal retrieval of training and campaign media at
the hub tier — one embedding space where audio retrieves video and
video retrieves audio, which is what MJEPA's cross-modal objectives
exist to produce.

The licence posture is novel and worth pinning. MJEPA's code is MIT —
permissive, vendoring allowed by licence. The port still vendors
nothing: the refusal is dependency purity (ADR-0005 pins stdlib-only
packages; a PyTorch training stack would demand another amendment),
and the refusal is pinned as data so the reason travels with the
census. And unlike MedGemma there is no custom licence but also no
published checkpoint: the frozen encoder is an external artifact the
operator trains (AS2M/VM2M-scale data, SLURM cluster) or pins by
sha256 in the artifact registry. Absence is stated, never silently
papered over with canned replay.

The doctrines this wave sharpens are sampling and estate coherence.
An encoder is not a sampler: where MedGemma's drill treated a
temperature>0 match as amber luck, MJEPA refuses a temperature>0
contract outright — encoders do not sample, and the refusal says so.
And MJEPA reads rendered media, never DICOM pixels: DICOMPort
(ADR-0098) never decodes pixels, so a DICOM input refuses
operator-renders-upstream, naming the ADR — the ports compose by
refusal, not by silent adaptation.

## Decisions

1. **MIT code, refused by dependency purity, not licence.** The MIT
   licence permits vendoring; ADR-0005 does not. The port carries no
   MJEPA code: adapter code is Apache-2.0-clean stdlib Python. The
   refusal is pinned as data (`LICENCE["vendored_refusal"] =
   "dependency-purity, not licence"`) so the reason is never implied
   by code. `weights_released = False` is data: Meta publishes
   training code, not checkpoints; `weights_acceptance =
   "operator-trains-or-pins"`.

2. **Frozen-only is the contract.** `GENERATES = False`,
   `TRAINS_MODELS = False`, `FINE_TUNES = False` are data, each with a
   refusal that names its reason: generation refused (joint-embedding
   prediction reconstructs neither pixels nor waveforms); pre-training
   refused (AS2M/VM2M-scale data and a SLURM cluster are upstream);
   fine-tuning refused (a frozen encoder plus an operator-trained
   probe is the protocol). The operation gate runs before inference:
   anything that is not `embed` refuses.

3. **Encoders do not sample.** A contract with temperature>0 is a
   stated refusal naming the architecture — never an amber verdict.
   Deterministic replay is the suite mode (pinned canned fixture
   registered with inferlock as a `ruleset`-format artifact, digest
   computed from the data); drift in a moved contract is named by
   layer (config red), exactly as ADR-0071 pins.

4. **The modality is declared, never sniffed.** The closed modality
   registry is audio, video, audio-video — the three modes the single
   shared encoder serves, pinned as data on every tier. DICOM pixel
   input refuses operator-renders-upstream, naming ADR-0098; an
   unknown modality refuses naming the closed candidates; a
   declared-but-mismatched modality refuses — cross-modal prediction
   is a training objective, never an input contract.

5. **Embeddings are DRAFT features, never verdicts.** Every registry
   entry is `draft_only`; every output carries the draft flag and a
   `features_not_verdicts` marker; a commit attempt refuses naming
   writegate and ADR-0062. Classifier probes are operator-trained and
   say so in the canned fixture (`probe_status:
   operator-trained-probe-required`).

6. **Privacy as data.** Audio and video are biometric PHI.
   `PRIVACY["raw_media_egress"] = False`: raw media never leaves the
   facility tier; only embeddings and sha256 digests travel, and
   k-floor rules apply to embedding stores (ADR-0083).

7. **Tier policy is data.** `vitl-300m` (facility tier, single GPU,
   AS20K audio-video 42.90 mAP) and `vitg-1b` (hub tier, AS20K
   audio-video 45.44 mAP) are ranked data; tier refusals name the
   evidence. National-scale cross-modal retrieval is hub-only — the
   refusal names both the tier and the numbers.

8. **Live path refuses loudly.** The production executor has two
   stated refusals, never a silent fallback: weights absent (the
   operator trains or pins; no silent fallback to canned replay) and
   runtime absent (an injected external runtime adapter — this port
   never embeds one, ADR-0005). A digest mismatch refuses: the
   checksum is the contract.

## Consequences

- `packages/mjepa` — mjepa@1.0.0: `run_task`, `rerun_and_verify`,
  `census`; `JepaRefusal` names every refusal reason; the closed task
  registry carries five draft-only entries (cough-audio-screening,
  auscultation-embedding, voice-triage-embedding, chw-video-embedding,
  ministry-av-retrieval) across three kinds (classifier-probe,
  embedding, retrieval).
- mjepaproof-demo@1.0.0 exports `apps/pwa/mjepaproof.json` (compact
  stamp contract) with the pinned clock 2026-12-06T00:00:00Z; the
  `apps/pwa/mjepaproof.html` board renders the live census. Eight
  deterministic drills: canned-replay-deterministic,
  features-never-verdicts, closed-modality-registry,
  non-generative-non-training, weights-absent-stated (amber),
  artifact-registry-pinning, encoders-never-sample, census.
- README row 241 records the wave; `sw-vhc.js` advances to
  `vhc-shell-v35` and caches the new board and payload; the proof
  index registers the payload (46 payloads: compact ×38, spaced-utf8
  ×8), the refresh rail carries it (39 recipes: 34 file-kind), and the
  meta gate re-runs its exporter (39 exporters).
- csvpath is untouched: this port emits embeddings, not rows — the
  adoption census stays at ten sites and states its scope.
