"""a11ygate — accessibility governance rail (ADR-0153).

A platform that cannot prove it is usable by everyone is not
world-class — it is exclusive with good marketing. WCAG
criteria are closed four-eyes data; surface coverage is
COMPUTED — a missing criterion REFUSES NAMED, never waived.
Contrast is a computed ratio against a pinned floor, never
a designer's adjective. Live assistive-technology behavior
is stated unverified.
"""

__version__ = "1.0.0"
VERSION = "a11ygate@" + __version__

CRITERIA = {
    "contrast-minimum": {
        "wcag": "1.4.3", "level": "AA",
        "ratified_by": ("ux-amara", "ux-tobi")},
    "focus-visible": {
        "wcag": "2.4.7", "level": "AA",
        "ratified_by": ("ux-amara", "ux-tobi")},
    "target-size": {
        "wcag": "2.5.8", "level": "AA",
        "ratified_by": ("ux-amara", "ux-chidi")},
    "name-role-value": {
        "wcag": "4.1.2", "level": "A",
        "ratified_by": ("ux-tobi", "ux-chidi")},
    "status-messages": {
        "wcag": "4.1.3", "level": "AA",
        "ratified_by": ("ux-amara", "ux-chidi")},
    "reduced-motion": {
        "wcag": "2.3.4", "level": "AA",
        "ratified_by": ("ux-tobi", "ux-chidi")},
}

AA_NORMAL_TEXT_FLOOR = 4.5

POSTURE = {
    "asserts_accessibility": False,
    "unratified_criteria": False,
    "waived_criteria": False,
    "declared_contrast": False,
    "non_deterministic_audit": False,
    "silent_gaps": False,
    "overridden_counts": False,
}

ADOPTERS = ("packages/shipgate",)
ADOPTED_FROM_BIRTH = "wave 74 (ADR-0153)"
ADOPTION_SCOPE = ("shipgate a11y-report — first site, "
                  "from the rail's demo wave")


class A11yError(Exception):
    """Every refusal is a reason, never a bare crash."""


def _refuse(msg: str) -> None:
    raise A11yError("a11ygate refuses: " + msg)


def get_criterion(code, registry=CRITERIA) -> dict:
    if isinstance(code, bool) or not isinstance(code, str) \
            or not code.strip():
        _refuse("a criterion is a string, not a bool/prose")
    if code not in registry:
        _refuse("unknown criterion %r — absence is not a value; "
                "candidates: %s" % (code, sorted(registry)))
    entry = registry[code]
    if len(entry["ratified_by"]) < 2:
        _refuse("criterion %r is unratified — four eyes, not two"
                % (code,))
    return {"code": code, **entry}


def audit_surface(surface, evidence, registry=CRITERIA) -> dict:
    """evidence: {criterion: locator}. Coverage is COMPUTED —
    a criterion without evidence REFUSES NAMED."""
    if isinstance(surface, bool) or not isinstance(surface, str) \
            or not surface.strip():
        _refuse("a surface is a string, not a bool/prose")
    for c in registry:
        get_criterion(c, registry)
    if not isinstance(evidence, dict):
        _refuse("evidence is declared data, not prose")
    unknown = sorted(set(evidence) - set(registry))
    if unknown:
        _refuse("undeclared criteria %r — prose is never "
                "absorbed" % (unknown,))
    missing = sorted(c for c in registry
                     if not isinstance(evidence.get(c), str)
                     or not evidence.get(c, "").strip())
    if missing:
        _refuse("surface %r is missing criterion evidence %r — "
                "coverage is computed, never asserted"
                % (surface, missing))
    return {"engine": VERSION, "surface": surface,
            "covered": sorted(registry),
            "counts": {"criteria": len(registry)},
            "status": "COVERED"}


def _luminance(hex_color: str) -> float:
    if not isinstance(hex_color, str) or len(hex_color) != 7 \
            or not hex_color.startswith("#"):
        _refuse("a color is #rrggbb, not %r" % (hex_color,))
    try:
        rgb = [int(hex_color[i:i + 2], 16) / 255.0
               for i in (1, 3, 5)]
    except ValueError:
        _refuse("a color is #rrggbb, not %r" % (hex_color,))

    def chan(c):
        return c / 12.92 if c <= 0.03928 \
            else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (chan(c) for c in rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(fg, bg) -> dict:
    """WCAG contrast ratio, COMPUTED — never declared."""
    lf = _luminance(fg)
    lb = _luminance(bg)
    hi, lo = max(lf, lb), min(lf, lb)
    ratio = round((hi + 0.05) / (lo + 0.05), 2)
    return {"engine": VERSION, "fg": fg, "bg": bg,
            "ratio": ratio, "floor": AA_NORMAL_TEXT_FLOOR,
            "aa_normal": ratio >= AA_NORMAL_TEXT_FLOOR}


def contrast_gate(fg, bg) -> dict:
    """A failing pair REFUSES NAMED — ratio and floor in the
    refusal, never a silent ship."""
    res = contrast(fg, bg)
    if not res["aa_normal"]:
        _refuse("contrast %s on %s is %.2f — below the %.2f "
                "AA floor; the pair is NAMED, not shipped"
                % (fg, bg, res["ratio"], res["floor"]))
    return res


def census() -> dict:
    return {"version": VERSION,
            "criterion_count": len(CRITERIA),
            "criteria": sorted(CRITERIA),
            "contrast_floor": AA_NORMAL_TEXT_FLOOR,
            "posture": dict(POSTURE),
            "adopters": list(ADOPTERS),
            "adopter_count": len(ADOPTERS),
            "adopted_from_birth": ADOPTED_FROM_BIRTH,
            "scope": "6 WCAG criteria as four-eyes data; "
                     "coverage computed; contrast a computed "
                     "ratio against a pinned floor"}
