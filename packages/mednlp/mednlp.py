

def mention_context_report():
    """Mention-context census — computed THROUGH mentiongate
    (ADR-0134). Four fixtures: an affirmed confirmed patient
    hypertension counts; a negated diabetes, a mother's breast
    cancer and a suspected historical TB all stay held out."""
    import os as _os, sys as _sys
    _sys.path.insert(0, _os.path.join(_os.path.dirname(__file__), "..", "mentiongate"))
    import mentiongate
    def _m(**kw):
        base = {"concept": "hypertension", "experiencer": "patient",
                "assertion": "affirmed", "certainty": "confirmed",
                "source_span": [10, 22]}
        base.update(kw)
        return base
    fixtures = [_m(),
                _m(concept="diabetes", assertion="negated",
                   source_span=[40, 48]),
                _m(concept="breast cancer",
                   experiencer="family-member", source_span=[60, 73]),
                _m(concept="tuberculosis", assertion="suspected",
                   certainty="probable", source_span=[90, 102])]
    rep = mentiongate.verify_mentions(fixtures, reporter="mex-ngozi",
                                      auditor="mex-emeka")
    return {"engine": "mentiongate:" + mentiongate.VERSION,
            "draft": True, "commits": 0,
            "total": rep["total"],
            "patient_facts": rep["patient_facts"],
            "held_out": rep["held_out"],
            "adopted_from_birth": mentiongate.ADOPTED_FROM_BIRTH}
