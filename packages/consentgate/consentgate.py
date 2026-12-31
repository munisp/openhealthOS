"""consentgate — patient-consent directive rail (ADR-0132).

A consent reference with no directive behind it is a signature
with no hand. Purposes are four-eyes closed data; a grant is
PROPOSED as DRAFT data (it never applies); two named humans —
a grantor and a distinct witness — ratify it; verification
never infers consent (absence, wrong purpose, and expiry are
all NAMED); revocation is a recorded four-eyes act, never a
silent deletion. Live registry sync is stated unverified.
"""

__version__ = "1.0.0"
VERSION = "consentgate@" + __version__

ADAPTER_CANNED = "stdlib-canned"
ADAPTER_LIVE = "consent-registry-live"

PURPOSES = {
    "treatment": {
        "name": "Care and treatment",
        "ratified_by": ("con-amina", "con-tunde"),
    },
    "referral-sharing": {
        "name": "Sharing the record with a referred facility",
        "ratified_by": ("con-sade", "con-funke"),
    },
    "teleconsultation": {
        "name": "Teleconsultation audio/video session",
        "ratified_by": ("con-amina", "con-funke"),
    },
    "research-cohort": {
        "name": "De-identified cohort research (k-floor applies)",
        "ratified_by": ("con-sade", "con-tunde"),
    },
    "ai-training": {
        "name": "Model training on de-identified derivatives",
        "ratified_by": ("con-amina", "con-sade"),
    },
}

POSTURE = {
    "infers_consent": False,
    "grants_without_witness": False,
    "backdates_grants": False,
    "revokes_without_record": False,
    "expires_silently": False,
    "mixes_patient_and_purpose_provenance": False,
    "sells_consent": False,
}

ADOPTERS = ("packages/appmarket",)
ADOPTED_FROM_BIRTH = "wave 68 (ADR-0132)"
ADOPTION_SCOPE = "appmarket consent-gate-report — first site, from the rail's demo wave"


class ConsentError(Exception):
    """Every refusal is a reason, never a bare crash."""


def _refuse(msg: str) -> None:
    raise ConsentError("consentgate refuses: " + msg)


def get_purpose(code, registry=PURPOSES) -> dict:
    if isinstance(code, bool) or not isinstance(code, str) \
            or not code.strip():
        _refuse("a purpose code is a string, not a bool/prose")
    if code not in registry:
        _refuse("unknown purpose %r — absence is not a value; "
                "candidates: %s" % (code, sorted(registry)))
    entry = registry[code]
    if len(entry["ratified_by"]) < 2:
        _refuse("purpose %r is unratified — four eyes, not two"
                % (code,))
    return {"code": code, **entry}


def propose_grant(patient_key, purpose, *, granted_day,
                  expires_day) -> dict:
    """A grant is PROPOSED as DRAFT data — it never applies.
    patient_key is a declared pseudonymous key (never a name);
    days are declared integers; expires_day must be strictly
    after granted_day — the rail never backdates."""
    if isinstance(patient_key, bool) \
            or not isinstance(patient_key, str) \
            or not patient_key.strip():
        _refuse("a patient key is a declared pseudonymous string "
                "— absence is not a value")
    get_purpose(purpose)
    for d in (granted_day, expires_day):
        if isinstance(d, bool) or not isinstance(d, int):
            _refuse("days are declared integers — absence is not "
                    "a value")
    if expires_day <= granted_day:
        _refuse("expires_day %d is not AFTER granted_day %d — "
                "backdates_grants is False"
                % (expires_day, granted_day))
    return {"patient_key": patient_key, "purpose": purpose,
            "granted_day": granted_day, "expires_day": expires_day,
            "status": "DRAFT", "applied": False,
            "note": "a grant proposes — it never applies"}


def ratify_grant(proposal, *, grantor, witness) -> dict:
    """Two NAMED humans ratify a DRAFT grant: a grantor and a
    DISTINCT witness. Self-witnessing refuses — four eyes, not
    two. Empty names refuse."""
    if not isinstance(proposal, dict) \
            or proposal.get("status") != "DRAFT":
        _refuse("only a DRAFT grant can be ratified — absence "
                "is not a value")
    for who in (grantor, witness):
        if not isinstance(who, str) or not who.strip():
            _refuse("ratification without named humans is gossip")
    if grantor == witness:
        _refuse("grantor and witness are the SAME person — "
                "four eyes, not two")
    return {**proposal, "status": "ACTIVE", "grantor": grantor,
            "witness": witness, "applied": True}


def revoke_directive(directive, *, by, witness) -> dict:
    """Revocation is a recorded four-eyes act. Revoking an
    already-revoked directive refuses — never a silent double
    act. Revoking a DRAFT refuses: there is nothing to revoke."""
    if not isinstance(directive, dict) \
            or directive.get("status") not in ("ACTIVE", "REVOKED"):
        _refuse("only a ratified directive can be revoked — "
                "absence is not a value")
    if directive["status"] == "REVOKED":
        _refuse("directive for purpose %r is ALREADY revoked — "
                "revokes_without_record is False; the record "
                "stands" % (directive["purpose"],))
    for who in (by, witness):
        if not isinstance(who, str) or not who.strip():
            _refuse("revocation without named humans is gossip")
    if by == witness:
        _refuse("revoker and witness are the SAME person — "
                "four eyes, not two")
    return {**directive, "status": "REVOKED",
            "revoked_by": by, "revocation_witness": witness}


def verify_consent(directive, *, purpose, day) -> dict:
    """Verify a directive for a purpose at a day. Consent is
    never inferred: a wrong purpose is NAMED not consented, an
    expired directive names days_over, a revoked directive names
    its revocation. A DRAFT is not consent — absence is not
    consent."""
    if isinstance(directive, bool) or not isinstance(directive, dict) \
            or not directive:
        _refuse("a directive is declared data — absence is not "
                "consent")
    get_purpose(purpose)
    if isinstance(day, bool) or not isinstance(day, int):
        _refuse("day is a declared integer — absence is not a "
                "value")
    if directive.get("status") == "DRAFT":
        return {"purpose": purpose, "day": day,
                "consented": False,
                "reason": "draft grant — absence is not consent"}
    if directive.get("status") == "REVOKED":
        return {"purpose": purpose, "day": day,
                "consented": False,
                "reason": "revoked by %s — a revocation stands"
                          % directive.get("revoked_by")}
    if directive.get("purpose") != purpose:
        return {"purpose": purpose, "day": day,
                "consented": False,
                "reason": "directive covers %r, not %r — consent "
                          "is never inferred across purposes"
                          % (directive.get("purpose"), purpose)}
    if day < directive["granted_day"]:
        _refuse("verification day %d is BEFORE the grant day %d "
                "— the clock never runs backwards"
                % (day, directive["granted_day"]))
    if day > directive["expires_day"]:
        return {"purpose": purpose, "day": day,
                "consented": False,
                "reason": "expired %d days ago — expires_silently "
                          "is False" % (day - directive["expires_day"])}
    return {"purpose": purpose, "day": day, "consented": True,
            "directive_patient": directive["patient_key"],
            "grantor": directive["grantor"],
            "witness": directive["witness"],
            "note": "consent is a verified record, never an "
                    "assumption"}


def verify_directive_set(directives, *, reporter, auditor) -> dict:
    """Four-eyes verification of a declared directive set.
    Self-audit refuses; overridden is always False."""
    for who in (reporter, auditor):
        if not isinstance(who, str) or not who.strip():
            _refuse("verification without named parties is gossip")
    if reporter == auditor:
        _refuse("self-audit refused — four eyes, not two")
    if isinstance(directives, bool) \
            or not isinstance(directives, list):
        _refuse("a directive set is a declared list — absence "
                "is not a value")
    active = [d for d in directives
              if isinstance(d, dict) and d.get("status") == "ACTIVE"]
    revoked = [d for d in directives
               if isinstance(d, dict) and d.get("status") == "REVOKED"]
    return {"active": len(active), "revoked": len(revoked),
            "reporter": reporter, "auditor": auditor,
            "overridden": False}


def census() -> dict:
    return {
        "package": "consentgate",
        "version": __version__,
        "purposes": sorted(PURPOSES),
        "purpose_count": len(PURPOSES),
        "posture": dict(POSTURE),
        "adopters": list(ADOPTERS),
        "adopter_count": len(ADOPTERS),
        "adopted_from_birth": ADOPTED_FROM_BIRTH,
        "scope": ADOPTION_SCOPE,
    }


__all__ = ["ConsentError", "VERSION", "PURPOSES", "POSTURE",
           "ADOPTERS", "ADOPTED_FROM_BIRTH", "ADAPTER_CANNED",
           "ADAPTER_LIVE", "get_purpose", "propose_grant",
           "ratify_grant", "revoke_directive", "verify_consent",
           "verify_directive_set", "census"]
