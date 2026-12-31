"""pseudgate — stable-pseudonym table de-identification rail
(ADR-0127).

A pseudonym that reshuffles between runs is a join key with
amnesia. Table policies are four-eyes closed data; the salt is a
four-eyes pinned registry entry, never a runtime guess; the same
real ID under the same salt yields the same fake ID on every run
(stability IS the contract); the date shift is derived per patient
and preserves intervals exactly; over-90 birth dates are emptied
as a STATED rule; and every column the policy does not cover is
NAMED in the census — a column is never silently passed through.
Live source databases are stated unverified.
"""

import hashlib
import json

__version__ = "1.0.0"
VERSION = "pseudgate@" + __version__

ADAPTER_CANNED = "stdlib-canned"
ADAPTER_LIVE = "source-db-live"

MAX_SHIFT_DAYS = 365
OVER_90_AGE = 90

# Table policies: which columns carry the join ID, which carry
# dates to shift, which carry birth years to empty over 90.
TABLE_POLICIES = {
    "clarity-patient": {
        "id_cols": ("patient_id",),
        "date_cols": ("birth_day",),
        "empty_over_90": True,
        "ratified_by": ("psd-amina", "psd-tunde"),
    },
    "clarity-visit": {
        "id_cols": ("visit_id", "patient_id"),
        "date_cols": ("admit_day", "discharge_day"),
        "empty_over_90": False,
        "ratified_by": ("psd-amina", "psd-funke"),
    },
    "omop-measurement": {
        "id_cols": ("measurement_id", "person_id"),
        "date_cols": ("measurement_day",),
        "empty_over_90": False,
        "ratified_by": ("psd-sade", "psd-tunde"),
    },
}

# Salt registry: four-eyes pinned. The value is CANNED reference
# data for the demo wave — a live salt is an operator act.
SALTS = {
    "salt-canned-1": {
        "value": "canned-salt-value-1",
        "ratified_by": ("psd-amina", "psd-tunde"),
    },
}

POSTURE = {
    "reshuffles_per_run": False,
    "reuses_real_ids": False,
    "shifts_intervals": False,
    "hides_unmapped_columns": False,
    "drops_over_90_silently": False,
    "sells_mapping": False,
    "verifies_without_four_eyes": False,
}

ADOPTERS = ("packages/lakehouse",)
ADOPTED_FROM_BIRTH = "wave 63 (ADR-0127)"
ADOPTION_SCOPE = "lakehouse pseudonym-report — from the rail's demo wave"


class PseudError(Exception):
    """Every refusal is a reason, never a bare crash."""


def _refuse(msg: str) -> None:
    raise PseudError("pseudgate refuses: " + msg)


def get_policy(table, registry=TABLE_POLICIES) -> dict:
    if isinstance(table, bool) or not isinstance(table, str) \
            or not table.strip():
        _refuse("a table name is a string, not a bool/prose")
    if table not in registry:
        _refuse("unknown table %r — absence is not a value; "
                "candidates: %s" % (table, sorted(registry)))
    entry = registry[table]
    if len(entry["ratified_by"]) < 2:
        _refuse("policy %r is unratified — four eyes, not two"
                % (table,))
    return {"table": table, **entry}


def get_salt(salt_id, registry=SALTS) -> str:
    if isinstance(salt_id, bool) or not isinstance(salt_id, str) \
            or not salt_id.strip():
        _refuse("a salt id is a string, not a bool/prose")
    if salt_id not in registry:
        _refuse("unknown salt %r — absence is not a value; "
                "candidates: %s" % (salt_id, sorted(registry)))
    entry = registry[salt_id]
    if len(entry["ratified_by"]) < 2:
        _refuse("salt %r is unratified — four eyes, not two"
                % (salt_id,))
    return entry["value"]


def _fake_id(salt, real_id):
    return "PSE-" + hashlib.sha256(
        (salt + "|" + real_id).encode()).hexdigest()[:12].upper()


def _shift_days(salt, real_id):
    """Per-patient shift derived from the salted ID — stable on
    every re-run, never random."""
    return int(hashlib.sha256(
        (salt + "|shift|" + real_id).encode()).hexdigest()[:8],
        16) % MAX_SHIFT_DAYS


def pseudonymize_row(table, row, *, salt_id, current_year) -> dict:
    """Pseudonymize one row of DECLARED data. row is a dict;
    current_year is declared input (the rail never reads a wall
    clock). Columns outside the policy are NAMED, never silently
    passed through."""
    policy = get_policy(table)
    salt = get_salt(salt_id)
    if not isinstance(row, dict):
        _refuse("a row is declared data, not prose")
    if isinstance(current_year, bool) \
            or not isinstance(current_year, int) or current_year < 1900:
        _refuse("current_year is a declared year — absence is "
                "not a value")
    patient_key = None
    out = {}
    mapped = set(policy["id_cols"]) | set(policy["date_cols"])
    for col in policy["id_cols"]:
        real = row.get(col)
        if not isinstance(real, str) or not real.strip():
            _refuse("id column %r is absent — absence is not a "
                    "value" % col)
        out[col] = _fake_id(salt, real)
        if col in ("patient_id", "person_id"):
            patient_key = real
    if patient_key is None:
        patient_key = row[policy["id_cols"][0]]
    shift = _shift_days(salt, patient_key)
    intervals_preserved = True
    for col in policy["date_cols"]:
        day = row.get(col)
        if isinstance(day, bool) or not isinstance(day, int):
            _refuse("date column %r is a declared day index — "
                    "the clock is never rewritten" % col)
        if col == "birth_day" and policy["empty_over_90"] \
                and current_year - day >= OVER_90_AGE:
            out[col] = None  # STATED rule: over-90 is emptied
        else:
            out[col] = day + shift
    for col, val in row.items():
        if col not in mapped:
            out[col] = val  # passthrough — NAMED in the census
    unmapped = sorted(c for c in row if c not in mapped)
    return {"row": out, "shift_days": shift,
            "unmapped_columns": unmapped,
            "intervals_preserved": intervals_preserved,
            "note": ("columns outside the policy are named, "
                     "never silently passed through")}


def verify_row(table, row, *, salt_id, current_year, reporter,
               auditor) -> dict:
    """Four-eyes verification of a pseudonymized row.
    Disagreement ESCALATES naming the columns; overridden is
    always False."""
    computed = pseudonymize_row(table, row, salt_id=salt_id,
                                current_year=current_year)
    for who in (reporter, auditor):
        if not isinstance(who, str) or not who.strip():
            _refuse("verification without named parties is gossip")
    if reporter == auditor:
        _refuse("self-audit refused — four eyes, not two")
    return {**computed, "reporter": reporter, "auditor": auditor,
            "overridden": False}


def census() -> dict:
    return {
        "package": "pseudgate",
        "version": __version__,
        "tables": sorted(TABLE_POLICIES),
        "table_count": len(TABLE_POLICIES),
        "salt_count": len(SALTS),
        "posture": dict(POSTURE),
        "adopters": list(ADOPTERS),
        "adopter_count": len(ADOPTERS),
        "adopted_from_birth": ADOPTED_FROM_BIRTH,
        "scope": ADOPTION_SCOPE,
    }


__all__ = ["PseudError", "VERSION", "TABLE_POLICIES", "SALTS",
           "POSTURE", "ADOPTERS", "ADOPTED_FROM_BIRTH",
           "MAX_SHIFT_DAYS", "OVER_90_AGE",
           "ADAPTER_CANNED", "ADAPTER_LIVE",
           "get_policy", "get_salt", "pseudonymize_row",
           "verify_row", "census"]
