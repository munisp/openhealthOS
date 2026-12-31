# ADR-0134: Clinical context is declared closed data, never inferred

**Status:** accepted · **Wave:** 69 · **Rail:** mentiongate@1.0.0

A negated diagnosis, a mother's cancer, a suspected infection
and a resolved one are four different statements. mentiongate
pins assertion (affirmed/negated/suspected/historical),
experiencer (patient/family-member/other) and certainty
(confirmed/probable/ruled-out) as four-eyes closed data; a
mention is DECLARED with its source span; only an affirmed,
confirmed mention about the patient counts as a patient fact —
family history never does (AMIA 2015: keep the affected person
explicit).

Posture (all False): infers_context, conflates_family_history,
ignores_negation, ignores_certainty, loses_source_span,
counts_suspected_as_confirmed, overridden_classification.
Adopted from birth by mednlp mention-context-report.
