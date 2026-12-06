# ADR-0107: ChartProof — the draft-evaluation rail

- Status: accepted
- Date: 2026-12-06
- Wave: 43 (README row 248)

## Context

Waves 38–42 answered MedGemma 2's (2026-12-03, HAI-DEF) capability
headlines — retrieval/grounding (GroundCite), MedCalc (DeriveProof),
multimodal imaging (ImgProof), native tool calling (ToolProof), and 26B
MoE multi-step reasoning (CDSProof). The remaining headline class is the
**benchmark claim itself**: the release materials carry leaderboard
numbers, and ADR-0045 has always ruled that any clinical-LLM feature
ships with a Synthetic Hospital score in its PR — run BEFORE shipping,
not after an incident. Until now the estate's five MedGemma draft tasks
(grounded-guideline-qa, clinical-score-draft, image-finding-draft,
tool-call-draft, cds-suggestion-draft) existed without a scored,
adopted evaluation surface. A claim you can't recompute is a benchmark
rumour.

## Decision

1. **charteval publishes its census.** The v1m-era scoring harness
   (ADR-0045's scoring half) reports as computed data: adapter
   stdlib-exact, four metrics (severity_weighted_f1, finding_f1,
   precision_at_k, ndcg_at_k), patient-level splits, posture all
   False — score_without_denominator, patient_leakage,
   chart_unseen_penalised, floor_hardcoded, unweighted_severity —
   ADOPTERS packages/medgemma, adopted from birth wave 43 (this ADR),
   scope stated (every other quality surface reports directly).
2. **medgemma@1.6.0 is adopted from the demo wave.** A new public
   `eval_report()` scores all five draft tasks THROUGH charteval at
   call time — three pinned synthetic-hospital instances per task,
   per-instance scores, mean/min/max with n, and a floor verdict per
   task. The report is computed, never replayed.
3. **The floor is an argument, and this wave lets it bite.** The
   cds-suggestion-draft physician floor is declared at 0.80; the
   fixture scores it 0.7524 — **below the physician mean**, and the
   report NAMES it ("conversation, not launch"). A floor that never
   bites is decoration; this matches the AgentClinic evidence that
   multi-step reasoning is the weakest surface.
4. **chartproof-demo@1.0.0, eight drills, severities pinned**
   [green ×5, amber (live-benchmark-unverified), green ×2]: MedGemma's
   published numbers are vendor-computed; recomputing them live needs
   operator-supplied weights, absent in the suite — stated amber,
   never a faked green.
5. **Doctrine, in one line:** denominators or it didn't happen; below
   the physician mean is a conversation, not a launch; a seam
   unadopted by its own estate is decoration.

## Alternatives considered

- **Import an evaluation framework (lm-eval-harness, HELM)** — refused
  for dependency purity (ADR-0005), not licence: the harness is
  arithmetic over declared weights; the estate's 138-line clean-room
  scorer is the whole product.
- **Vendor the vendor's numbers** — refused: a score you cannot
  recompute is marketing, and repeating it inside the platform would
  be laundering it.
- **Set every floor below every measured score** — refused: a floor
  that never bites is decoration; the multi-step task's 0.80 floor is
  declared and honestly missed.
- **Auto-block shipping on below-floor verdicts** — refused: ADR-0045
  says the verdict is a conversation, not a gate; the harness states,
  humans decide.

## Consequences

- Suite 4,052 → 4,067 passed; six expected pre-commit freshness reds,
  green post-commit (23rd confirmation).
- Proof index 53 payloads (compact ×45, spaced-utf8 ×8); refresh rail
  46 recipes (41 file-kind); meta gate 46 exporters; adrchain 107;
  ledgergate 248 rows (245 parent); payloadio 54 scans / 47 writers;
  node 148/148; vhc-shell-v42 caches chartproof.json/.html.
- medproof-demo bumps to @1.6.0 (mechanism + evaluation line).
