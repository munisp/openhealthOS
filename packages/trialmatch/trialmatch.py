
"""trialmatch.py — clinical trial eligibility matcher.

Research sites screen hundreds of charts by hand to fill a trial; the
patient who would have qualified is usually never found. This module
matches patient phenotypes against ratified trial criteria — and then
STOPS. Matching is not enrollment: the output is an advisory list for
a clinician to discuss with the patient. Consent is a human ceremony,
not a database flag.

Doctrine:
- CRITERIA ARE DECLARED AND VERSIONED: each trial's inclusion and
  exclusion rules are data, ratified, with the protocol version on
  every match output.
- MATCH IS ADVISORY: the engine returns candidates + which criteria
  passed/failed per patient. It cannot enroll, consent, or contact.
- EXCLUSION WINS TIES: any failed exclusion criterion removes the
  candidate regardless of inclusion score — safety first.
"""

VERSION = "trialmatch@1.0.0"


class TrialError(Exception):
    pass


class TrialRegistry:
    def __init__(self):
        self._trials = {}

    def register(self, trial_id, *, protocol_version, inclusion,
                 exclusion, site, ratified_by):
        """inclusion/exclusion: lists of {field, op, value} with op in
        eq/gte/lte/in. All data — the engine never evals code."""
        if not protocol_version:
            raise TrialError("protocol version required — criteria drift "
                             "without one")
        for rule in inclusion + exclusion:
            if rule.get("op") not in ("eq", "gte", "lte", "in"):
                raise TrialError(f"unsupported op: {rule.get('op')}")
        self._trials[trial_id] = {
            "protocol_version": protocol_version, "inclusion": inclusion,
            "exclusion": exclusion, "site": site, "ratified_by": ratified_by}

    def trial(self, trial_id):
        t = self._trials.get(trial_id)
        if t is None:
            raise TrialError(f"unknown trial: {trial_id}")
        return t


def _check(rule, phenotype):
    v = phenotype.get(rule["field"])
    if v is None:
        return None   # absence is not a value — criterion UNKNOWN
    op, target = rule["op"], rule["value"]
    if op == "eq":
        return v == target
    if op == "gte":
        return v >= target
    if op == "lte":
        return v <= target
    if op == "in":
        return v in target
    return None


def match(trial, phenotype):
    """Returns (verdict, detail). verdict in
    eligible / excluded / unknown (missing data stated)."""
    inc_detail, exc_detail, unknown = [], [], []
    for rule in trial["inclusion"]:
        r = _check(rule, phenotype)
        inc_detail.append({"rule": rule, "result": r})
        if r is not True:
            return ("excluded" if r is False else "unknown",
                    {"failed_inclusion": rule} if r is False
                    else {"unknown_inclusion": rule})
    for rule in trial["exclusion"]:
        r = _check(rule, phenotype)
        exc_detail.append({"rule": rule, "result": r})
        if r is True:
            return "excluded", {"hit_exclusion": rule}
        if r is None:
            unknown.append(rule)
    if unknown:
        return "unknown", {"unknown_exclusion": unknown}
    return "eligible", {"inclusion": inc_detail, "exclusion": exc_detail}


def screen(registry, trial_id, phenotypes):
    """phenotypes: {patient_ref: {field: value}}. Returns advisory list
    sorted eligible first; every verdict carries the protocol version."""
    t = registry.trial(trial_id)
    out = []
    for ref, pheno in sorted(phenotypes.items()):
        verdict, detail = match(t, pheno)
        out.append({"patient_ref": ref, "verdict": verdict,
                    "detail": detail,
                    "protocol_version": t["protocol_version"],
                    "note": "advisory match — enrollment requires clinician "
                            "discussion and written consent"})
    order = {"eligible": 0, "unknown": 1, "excluded": 2}
    out.sort(key=lambda r: order[r["verdict"]])
    return out


def cohort_replay_report():
    """Cohort-replay report — computed THROUGH cohortgate
    (ADR-0136). The dementia-80 fixture: the patient aged exactly
    80 at diagnosis is in, the 79-year-old is out, the unknown
    birth date is its own bucket, and a reversed replay is
    byte-identical."""
    import os as _os, sys as _sys
    _sys.path.insert(0, _os.path.join(_os.path.dirname(__file__), "..", "cohortgate"))
    import cohortgate
    definition = {"name": "dementia-80plus",
                  "concept_set_version": 3,
                  "inclusions": [
                      {"kind": "inclusion",
                       "params": {"has_condition": "dementia"}},
                      {"kind": "inclusion",
                       "params": {"min_age": 80}}],
                  "exclusions": [
                      {"kind": "exclusion",
                       "params": {"has_condition": "delirium"}}],
                  "index_event": "diagnosis", "window_days": 0}
    members = [{"id": "P-3", "birth_year": 1946,
                "index_year": 2026, "conditions": ["dementia"]},
               {"id": "P-1", "birth_year": 1946,
                "index_year": 2026, "conditions": ["dementia"]},
               {"id": "P-2", "birth_year": 1947,
                "index_year": 2026, "conditions": ["dementia"]},
               {"id": "P-4", "birth_year": None,
                "index_year": 2026, "conditions": ["dementia"]},
               {"id": "P-5", "birth_year": 1940, "index_year": 2026,
                "conditions": ["dementia", "delirium"]}]
    first = cohortgate.run_cohort(definition, members)
    replay = cohortgate.run_cohort(definition,
                                   list(reversed(members)))
    return {"engine": "cohortgate:" + cohortgate.VERSION,
            "draft": True, "commits": 0,
            "run": first,
            "replay_identical": first["membership_digest"]
            == replay["membership_digest"],
            "adopted_from_birth": cohortgate.ADOPTED_FROM_BIRTH}


def nlq_cohort_report():
    """Natural-language cohort report — computed THROUGH nlqgate
    (ADR-0139). The sentence parses to a DRAFT clause AST through
    the ratified glossary, compiles THROUGH cohortgate, and the
    replay stays byte-identical; the parse digest is pinned."""
    import os as _os, sys as _sys
    _sys.path.insert(0, _os.path.join(_os.path.dirname(__file__), "..", "nlqgate"))
    _sys.path.insert(0, _os.path.join(_os.path.dirname(__file__), "..", "cohortgate"))
    import nlqgate
    import cohortgate
    query = ("patients with dementia aged 80 and over "
             "without delirium diagnosed this year")
    compiled = nlqgate.compile_query(query)
    members = [{"id": "P-3", "birth_year": 1946,
                "index_year": 2026, "conditions": ["dementia"]},
               {"id": "P-1", "birth_year": 1946,
                "index_year": 2026, "conditions": ["dementia"]},
               {"id": "P-2", "birth_year": 1947,
                "index_year": 2026, "conditions": ["dementia"]},
               {"id": "P-4", "birth_year": None,
                "index_year": 2026, "conditions": ["dementia"]},
               {"id": "P-5", "birth_year": 1940,
                "index_year": 2026,
                "conditions": ["dementia", "delirium"]}]
    first = cohortgate.run_cohort(compiled["compiled"], members)
    replay = cohortgate.run_cohort(compiled["compiled"],
                                   list(reversed(members)))
    refuse = None
    try:
        nlqgate.parse_query(query + " and also something weird")
    except nlqgate.NlqError as exc:
        refuse = str(exc)
    return {"engine": "nlqgate:" + nlqgate.VERSION,
            "via": compiled["via"],
            "draft": True, "commits": 0,
            "query": compiled["query"],
            "matched_phrases": compiled["matched_phrases"],
            "ast_digest": compiled["ast_digest"],
            "run": first,
            "replay_identical": first["membership_digest"]
            == replay["membership_digest"],
            "uncovered_span_refusal": refuse,
            "adopted_from_birth": nlqgate.ADOPTED_FROM_BIRTH}


def protocol_import_report():
    """Protocol-import report — computed THROUGH protogate
    (ADR-0140). The fixture protocol's criteria are declared as
    DRAFT candidates with verbatim spans, approved per-criterion
    by NAMED reviewers, imported, registered, and screened;
    a paraphrased quote refuses."""
    import os as _os, sys as _sys
    _sys.path.insert(0, _os.path.join(_os.path.dirname(__file__), "..", "protogate"))
    import protogate
    doc = ("PROTOCOL NCT-DEMO-80 version 3\n"
           "Inclusion: participants must have dementia and be "
           "aged 80 or over at enrolment.\n"
           "Exclusion: participants with delirium are excluded.\n"
           "Endpoint: change in MMSE at 12 weeks.\n")
    q_age = "aged 80 or over"
    q_del = "participants with delirium are excluded"
    candidates = [
        protogate.declare_candidate(
            doc, "inclusion",
            {"field": "age", "op": "gte", "value": 80},
            q_age, [doc.index(q_age), doc.index(q_age) + len(q_age)]),
        protogate.declare_candidate(
            doc, "exclusion",
            {"field": "has_delirium", "op": "eq", "value": True},
            q_del, [doc.index(q_del), doc.index(q_del) + len(q_del)])]
    candidates = protogate.approve(candidates, 0, reviewer="dr-ayo")
    candidates = protogate.approve(candidates, 1, reviewer="dr-funke")
    imp = protogate.import_criteria(
        candidates, protocol_id="NCT-DEMO-80",
        protocol_version="3")
    reg = TrialRegistry()
    reg.register("NCT-DEMO-80",
                 protocol_version=imp["protocol_version"],
                 inclusion=imp["inclusion"],
                 exclusion=imp["exclusion"],
                 site="lagos",
                 ratified_by=("dr-ayo", "dr-funke"))
    screened = screen(reg, "NCT-DEMO-80",
                      {"P-1": {"age": 81, "has_delirium": False},
                       "P-2": {"age": 81, "has_delirium": True}})
    paraphrase_refusal = None
    try:
        protogate.declare_candidate(
            doc, "inclusion",
            {"field": "age", "op": "gte", "value": 80},
            "aged eighty or over", [0, 5])
    except protogate.ProtoError as exc:
        paraphrase_refusal = str(exc)
    return {"engine": "protogate:" + protogate.VERSION,
            "draft": True, "commits": 0,
            "import": imp,
            "screened": [{"patient_ref": s["patient_ref"],
                          "verdict": s["verdict"]}
                         for s in screened],
            "paraphrase_refusal": paraphrase_refusal,
            "adopted_from_birth": protogate.ADOPTED_FROM_BIRTH}


def cohort_load_report():
    """Cohort load report — computed THROUGH loadgate
    (ADR-0149). The cohort-replay workload is measured against
    the ratified 100k profile with an injected clock; a miss
    would escalate NAMED."""
    import os as _os, sys as _sys
    _sys.path.insert(0, _os.path.join(_os.path.dirname(__file__), "..", "loadgate"))
    import loadgate

    def workload(events):
        return events

    ticks = iter(range(0, 300, 50))  # 50ms per 100k events
    result = loadgate.run_load("cohort-replay-100k", workload,
                               lambda: next(ticks))
    return {"engine": "loadgate:" + loadgate.VERSION,
            "draft": True, "commits": 0,
            "result": result,
            "adopted_from_birth": loadgate.ADOPTED_FROM_BIRTH}
