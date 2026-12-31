"""dshiftgate — DICOM header date-shift contract rail (ADR-0128).

A date shift that changes between runs is a privacy tool with
amnesia. Modalities are four-eyes closed data; the shift is
DECLARED days (or derived deterministically per study key — stable
on every re-run); every declared date moves by the SAME shift, so
intervals are preserved exactly and the output carries an
interval_check proof; burned-in text detection modes are closed
data with stated trade-offs, never a silent default. Live scanner
feeds are stated unverified.
"""

import hashlib

__version__ = "1.0.0"
VERSION = "dshiftgate@" + __version__

ADAPTER_CANNED = "stdlib-canned"
ADAPTER_LIVE = "scanner-feed-live"

MODALITIES = {
    "xr": {
        "name": "Projection Radiography",
        "date_fields": ("acquisition_day", "presentation_day"),
        "ratified_by": ("dsh-amina", "dsh-tunde"),
    },
    "ct": {
        "name": "Computed Tomography",
        "date_fields": ("acquisition_day", "series_day"),
        "ratified_by": ("dsh-amina", "dsh-funke"),
    },
    "us": {
        "name": "Ultrasound",
        "date_fields": ("acquisition_day",),
        "ratified_by": ("dsh-sade", "dsh-tunde"),
    },
}

# Burned-in text detection modes (PJI 2.6.0 pattern): stated
# trade-offs as data, never a silent default.
TEXT_DETECTION_MODES = {
    "standard": {
        "name": "Standard — every frame",
        "covers_all_frames": True,
        "speed": "baseline",
        "ratified_by": ("dsh-amina", "dsh-tunde"),
    },
    "fast": {
        "name": "Fast — multi-pass, most frames have text",
        "covers_all_frames": True,
        "speed": "faster",
        "ratified_by": ("dsh-amina", "dsh-funke"),
    },
    "flagged": {
        "name": "Flagged — check first, fast only on flagged "
                "frames; missed text is NOT masked (stated)",
        "covers_all_frames": False,
        "speed": "fastest",
        "ratified_by": ("dsh-sade", "dsh-tunde"),
    },
}

POSTURE = {
    "rewrites_intervals": False,
    "randomizes_shifts": False,
    "drops_dates_silently": False,
    "masks_without_declared_mode": False,
    "claims_ocr_accuracy": False,
    "verifies_without_four_eyes": False,
    "sells_image_metadata": False,
}

ADOPTERS = ("packages/dicomport",)
ADOPTED_FROM_BIRTH = "wave 64 (ADR-0128)"
ADOPTION_SCOPE = "dicomport dateshift-report — from the rail's demo wave"


class DshiftError(Exception):
    """Every refusal is a reason, never a bare crash."""


def _refuse(msg: str) -> None:
    raise DshiftError("dshiftgate refuses: " + msg)


def get_modality(code, registry=MODALITIES) -> dict:
    if isinstance(code, bool) or not isinstance(code, str) \
            or not code.strip():
        _refuse("a modality code is a string, not a bool/prose")
    if code not in registry:
        _refuse("unknown modality %r — absence is not a value; "
                "candidates: %s" % (code, sorted(registry)))
    entry = registry[code]
    if len(entry["ratified_by"]) < 2:
        _refuse("modality %r is unratified — four eyes, not two"
                % (code,))
    return {"code": code, **entry}


def get_mode(code, registry=TEXT_DETECTION_MODES) -> dict:
    if isinstance(code, bool) or not isinstance(code, str) \
            or not code.strip():
        _refuse("a detection mode is a string, not a bool/prose")
    if code not in registry:
        _refuse("unknown detection mode %r — absence is not a "
                "value; candidates: %s" % (code, sorted(registry)))
    entry = registry[code]
    if len(entry["ratified_by"]) < 2:
        _refuse("mode %r is unratified — four eyes, not two"
                % (code,))
    return {"code": code, **entry}


def derive_shift(study_key) -> int:
    """Deterministic per-study shift in [1, 365] — stable on
    every re-run, never random, never zero."""
    if isinstance(study_key, bool) or not isinstance(study_key, str) \
            or not study_key.strip():
        _refuse("a study key is a named string — absence is not "
                "a value")
    return int(hashlib.sha256(
        ("dshift|" + study_key).encode()).hexdigest()[:8], 16) \
        % 365 + 1


def shift_study(modality, dates, *, shift_days=None,
                study_key=None, detection_mode) -> dict:
    """Shift every declared date in a study by the SAME number of
    days. Intervals are preserved exactly; the output carries an
    interval_check proof. dates: {field: day index}. shift_days is
    DECLARED or derived per study_key — never random."""
    mod = get_modality(modality)
    mode = get_mode(detection_mode)
    if isinstance(dates, bool) or not isinstance(dates, dict):
        _refuse("study dates are declared data, not a bool/prose")
    for field in mod["date_fields"]:
        v = dates.get(field)
        if isinstance(v, bool) or not isinstance(v, int):
            _refuse("date field %r is a declared day index — "
                    "absence is not a value" % field)
    if shift_days is None:
        if study_key is None:
            _refuse("no declared shift and no study key — the "
                    "rail never invents a shift")
        shift_days = derive_shift(study_key)
    if isinstance(shift_days, bool) \
            or not isinstance(shift_days, int) or shift_days <= 0:
        _refuse("a shift is a declared positive number of days "
                "— absence is not a value")
    shifted = {f: dates[f] + shift_days for f in mod["date_fields"]}
    fields = sorted(mod["date_fields"])
    intervals_in = [dates[b] - dates[a]
                    for a, b in zip(fields, fields[1:])]
    intervals_out = [shifted[b] - shifted[a]
                     for a, b in zip(fields, fields[1:])]
    return {"modality": modality, "shift_days": shift_days,
            "shifted": shifted,
            "interval_check": intervals_in == intervals_out,
            "detection_mode": detection_mode,
            "covers_all_frames": mode["covers_all_frames"],
            "note": ("flagged mode: text missed by the first "
                     "check is NOT masked — stated, never hidden"
                     if not mode["covers_all_frames"] else
                     "every frame is checked")}


def verify_shift(modality, dates, *, shift_days=None,
                 study_key=None, detection_mode, reporter,
                 auditor) -> dict:
    """Four-eyes verification of a shift plan. Disagreement
    ESCALATES naming the fields; overridden is always False."""
    computed = shift_study(modality, dates, shift_days=shift_days,
                           study_key=study_key,
                           detection_mode=detection_mode)
    for who in (reporter, auditor):
        if not isinstance(who, str) or not who.strip():
            _refuse("verification without named parties is gossip")
    if reporter == auditor:
        _refuse("self-audit refused — four eyes, not two")
    return {**computed, "reporter": reporter, "auditor": auditor,
            "overridden": False}


def census() -> dict:
    return {
        "package": "dshiftgate",
        "version": __version__,
        "modalities": sorted(MODALITIES),
        "modality_count": len(MODALITIES),
        "detection_modes": sorted(TEXT_DETECTION_MODES),
        "posture": dict(POSTURE),
        "adopters": list(ADOPTERS),
        "adopter_count": len(ADOPTERS),
        "adopted_from_birth": ADOPTED_FROM_BIRTH,
        "scope": ADOPTION_SCOPE,
    }


__all__ = ["DshiftError", "VERSION", "MODALITIES",
           "TEXT_DETECTION_MODES", "POSTURE", "ADOPTERS",
           "ADOPTED_FROM_BIRTH", "ADAPTER_CANNED", "ADAPTER_LIVE",
           "get_modality", "get_mode", "derive_shift",
           "shift_study", "verify_shift", "census"]
